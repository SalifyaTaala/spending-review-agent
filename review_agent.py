import csv
import json
from groq import Groq
import os
from dotenv import load_dotenv
from db import save_review, get_recent_reviews, hash_entries, find_review_by_hash

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
TEXT_MODEL = os.getenv("GROQ_TEXT_MODEL")


def load_expense_log(csv_file="messy_expense_log_test.csv"):
    with open(csv_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)
    
def to_number(value):
    """Needed by check_similar_entries below. Add this if you don't already have it here."""
    if value is None:
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None
# STEP 1: the tool function itself, a new standalone function
def check_similar_entries(entries, vendor=None, amount=None, tolerance=0.1):
    """Real function the agent can call to check for related entries."""
    results = []
    for e in entries:
        vendor_match = vendor and vendor.lower() in (e.get("vendor") or "").lower()
        amount_match = False
        if amount is not None:
            entry_amount = to_number(e.get("total"))
            if entry_amount is not None:
                amount_match = abs(entry_amount - amount) <= (amount * tolerance)
        if vendor_match or amount_match:
            results.append(e)
    return results
# STEP 2: the tool schema, a module-level variable (not inside any function)
tools = [
    {
        "type": "function",
        "function": {
            "name": "check_similar_entries",
            "description": "Check the expense log for other entries from the same vendor, or with a similar amount. "
            "Use this when you notice something that might be a duplicate or pattern, before deciding whether to flag it.",
            "parameters": {
                "type": "object",
                "properties": {
                    "vendor": {"type": "string", "description": "Vendor name to search for"},
                    "amount": {"type": "number", "description": "Amount to check for similar values"}
                }
            }
        }
    }
]


#STEP 3: Review spending entries
def review_spending(entries):
    content_hash = hash_entries(entries)
    print(f"[DEBUG] content_hash: {content_hash}")
    existing = find_review_by_hash(content_hash)
    print(f"[DEBUG] existing found: {existing is not None}")
    if existing:
        existing["duplicate"] = True
        existing["message"] = f"This exact data was already reviewed on {existing['reviewed_at']}. Showing the previous result instead of re-analyzing."
        return existing

    entries_text = json.dumps(entries, indent=2)

    past_reviews = get_recent_reviews(limit=3)
    past_context = ""
    if past_reviews:
        past_context = f"""
PAST REVIEWS (most recent first), use this only to notice genuine trends 
across time (e.g. a category repeatedly spiking, a flag raised before that 
was never resolved). Do not treat past reviews as facts about the current 
data. Only the EXPENSE LOG below is the current, real data to analyze.

{json.dumps(past_reviews, indent=2)}
"""

    prompt = f"""You are a financial review agent analyzing a small business 
or personal expense log. You are not given specific instructions on what to 
check. Decide for yourself what's worth investigating, based on what's 
actually useful for someone managing real money.

Consider things like: duplicate-looking entries, unusually large amounts 
compared to the rest of the log, entries flagged with total_matches_items 
as false or low_confidence as true that were never resolved, spending 
concentrated in one category, or any pattern that seems worth a human's 
attention.

Only flag things genuinely visible in the data below. Do not invent 
patterns, vendors, or amounts not present in the log.


{past_context}
EXPENSE LOG:
{entries_text}

Respond with JSON:
- "summary": a short, plain-language overview of the spending in this log
- "flags": a list of specific things worth reviewing, each with "issue" and "why_it_matters"
- "total_entries_reviewed": the count of entries you analyzed
"""
    response = client.chat.completions.create(
        model=TEXT_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2
    )
    raw = response.choices[0].message.content.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    result = json.loads(raw)
    result["duplicate"] = False

    save_review(result["summary"], result["flags"], result["total_entries_reviewed"], content_hash)

    return result

#STEP 3 — the new agent-loop function, added alongside review_spending
def review_spending_with_tools(entries, max_tool_calls=3):
    tool_call_count = 0
    messages = [{"role": "user", "content": f"""You are a financial review agent analyzing 
a small business or personal expense log. You are not given specific instructions on what 
to check. Decide for yourself what's worth investigating, based on what's actually useful 
for someone managing real money.

Consider things like: duplicate-looking entries, unusually large amounts compared to the 
rest of the log, entries flagged with total_matches_items as false or low_confidence as 
true that were never resolved, spending concentrated in one category, or any pattern that 
seems worth a human's attention.

You have access to check_similar_entries — use it whenever you notice something that might 
be a duplicate or pattern, to confirm it against the real data rather than guessing. Using 
this tool answers ONE specific question — it does not complete your review. After using it, 
continue reviewing the rest of the log for any other issues before producing your final answer.

Your final review should be as thorough as if you had never used any tool at all — the tool 
is there to verify a specific suspicion, not to shortcut the rest of your analysis.

Only reference a tool result in your reasoning if you actually called that 
tool and received a result in this conversation. Never state or imply that 
something was "verified" or "checked" unless a real tool call happened.

You have a limited number of tool calls available (max {max_tool_calls}). Use them only for 
genuine suspicions worth verifying — not for routine checks you could reasonably infer from 
the data itself. Prioritize the most important suspicion first.

When you see two entries with the same vendor and similar amount, do not assume this is a 
duplicate. Consider whether the expense type is naturally recurring (fuel, groceries, daily 
meals, transit) — these commonly repeat at similar amounts on different days as ordinary, 
separate transactions, not errors. Only flag as a likely duplicate if the date is IDENTICAL 
(not just close) and the amount is exact, or if something else about the entries (identical 
timestamp, identical item description down to unusual specifics) suggests they're really the 
same transaction recorded twice, not two real, separate purchases of a similar kind.

After using any tool, you MUST still produce a complete set of flags covering everything 
worth attention in the ENTIRE log — not just the item you used a tool to verify. If your 
summary mentions something (e.g. missing currency data, spending concentration), it must 
also appear as its own flag if it's genuinely worth attention. Do not let tool use become 
a reason to shorten your final flag list.

Only flag things genuinely visible in the data — do not invent patterns, vendors, or 
amounts not present in the log. Each flag needs a specific, concrete reason, not a generic 
one like "may indicate fraud or error."

Only reference a tool result in your reasoning if you actually called that 
tool and received a result in this conversation. Never state or imply that 
something was "verified" or "checked" unless a real tool call happened.

After using any tool, you MUST still produce a complete set of flags...

EXPENSE LOG:
{json.dumps(entries, indent=2)}

Once you're confident in your findings, respond with final JSON: 
summary (specific, plain-language), flags (each with "issue" and "why_it_matters" — both 
specific to the actual data, not generic), total_entries_reviewed

    """}]

    for _ in range(5):
        response = client.chat.completions.create(
            model=TEXT_MODEL,
            messages=messages,
            tools=tools,
            temperature=0.2
        )
        msg = response.choices[0].message

        if msg.tool_calls:
            if tool_call_count >= max_tool_calls:
                messages.append(msg)
                messages.append({
                    "role": "tool",
                    "tool_call_id": msg.tool_calls[0].id,
                    "content": "Tool call budget exhausted. Proceed to your final answer using what you already know."
                })
                continue

            print(f"[DEBUG] Agent called {len(msg.tool_calls)} tool(s):")
            messages.append(msg)
            for call in msg.tool_calls:
                tool_call_count += 1
                args = json.loads(call.function.arguments)
                print(f"  - {call.function.name}({call.function.arguments})")
                result = check_similar_entries(entries, **args)
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result)
                })
        else:
            raw = msg.content.strip().replace("```json", "").replace("```", "").strip()
            return json.loads(raw)

    return {"summary": "Agent did not converge in time.", "flags": [], "total_entries_reviewed": 0}

if __name__ == "__main__":
    entries = load_expense_log()
    if not entries:
        print("No entries in the log yet.")
    else:
        print("=== Standard review ===")
        result = review_spending(entries)
        print(json.dumps(result, indent=2))

        print("\n=== Tool-calling review ===")
        result2 = review_spending_with_tools(entries)
        print(json.dumps(result2, indent=2))