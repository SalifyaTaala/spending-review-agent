import csv
import json
from groq import Groq
import os
from dotenv import load_dotenv
from db import save_review, get_recent_reviews, hash_entries, find_review_by_hash

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
TEXT_MODEL = os.getenv("GROQ_TEXT_MODEL")


def load_expense_log(csv_file="expense_log.csv"):
    with open(csv_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader)


def review_spending(entries):
    content_hash = hash_entries(entries)
    existing = find_review_by_hash(content_hash)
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
PAST REVIEWS (most recent first) — use this only to notice genuine trends 
across time (e.g. a category repeatedly spiking, a flag raised before that 
was never resolved). Do not treat past reviews as facts about the current 
data. Only the EXPENSE LOG below is the current, real data to analyze.

{json.dumps(past_reviews, indent=2)}
"""

    prompt = f"""You are a financial review agent analyzing a small business 
or personal expense log. You are not given specific instructions on what to 
check — decide for yourself what's worth investigating, based on what's 
actually useful for someone managing real money.

Consider things like: duplicate-looking entries, unusually large amounts 
compared to the rest of the log, entries flagged with total_matches_items 
as false or low_confidence as true that were never resolved, spending 
concentrated in one category, or any pattern that seems worth a human's 
attention.

Only flag things genuinely visible in the data below — do not invent 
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


if __name__ == "__main__":
    entries = load_expense_log()
    if not entries:
        print("No entries in the log yet.")
    else:
        result = review_spending(entries)
        print(json.dumps(result, indent=2))