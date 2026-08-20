# Spending Review Agent

An AI agent that reviews an uploaded expense log and decides for itself what's worth a human's attention  not a fixed checklist, a genuine judgment call, grounded strictly in the data it's given, and able to call a real tool mid-reasoning to verify a suspicion before flagging it.

## What it does

1. Accepts an **uploaded CSV** expense log
2. Checks whether this exact data has been reviewed before, by content hash if so, returns the prior result instantly instead of re-analyzing
3. If it's new data, the agent **reasons over the entire log** with no fixed checklist, deciding for itself what's worth investigating
4. When it's uncertain about something,  a possible duplicate, a suspicious pattern  it can **call a real tool** to check the data directly, rather than guessing, before continuing its review
5. Produces a plain-language **summary** and a list of specific **flags**, each with a concrete reason
6. **Saves every review** to a database, so future reviews can reference recent history to notice trends across time without treating that history as fact about the current data

## Why it's built this way

This project was built specifically to demonstrate and test genuine agentic capability: not a single question answered once, but an agent that plans its own investigation, uses tools when it needs more information, and reconciles what it finds into one coherent, thorough final answer.

**Validating the core judgment** meant deliberately planting a known test case: the same receipt uploaded multiple times, specifically to see whether the agent would notice the repetition on its own and flag it as a likely duplicate. It did, unprompted.

**Tool-calling and the agent loop** took three honest rounds of tuning to get right. The first version, with tool-calling wired in but under a thinner prompt, produced worse output than no tool-calling at all, not a tool problem, a prompt problem. The second round fixed that but revealed the agent treating a single verified suspicion as if it completed the whole task, missing everything else in the log. The third round closed that gap, and the resulting agent didn't just match a well-tuned single prompt it caught something the single-pass version missed, by investigating two separate suspicions independently rather than reading the log in one static pass.

**Guardrails were added and then stress-tested against a 20-entry dataset built with a known answer key** : Genuine duplicates, deliberate near-duplicates designed to trigger false positives, a real outlier, missing fields, inconsistent formatting, and a repeat of an earlier documented false-positive pattern. The agent correctly avoided the earlier false-positive trap, caught one genuine near-duplicate misfire (two ordinary recurring fuel purchases flagged as suspicious), and after one targeted fix, correctly distinguished real duplicates from normal recurring spending while also independently catching a data-quality issue in the log's own validation field that wasn't part of the original test design.

**Memory was added carefully, with an explicit boundary**: past reviews are fed back as context for noticing trends, with an instruction that they are the agent's own prior output, not verified fact about the current data.

**Duplicate detection lives at the same layer as memory**, catching exact re-uploads by content hash before any API call runs — protecting both cost and the integrity of what "recent history" actually means to the agent.

## Tech stack

- Python, Flask
- Groq API - text reasoning with native tool-calling support
- PostgreSQL (hosted on Neon) for persistent review storage and memory
- React (CDN, no build step) + Tailwind CSS for the interface
- Model name centralized in `.env` rather than hardcoded  a decision that paid off directly when the underlying model was deprecated mid-project and every project using this pattern needed only a one-line config change, not a code change

## Setup

```bash
git clone https://github.com/YOUR_USERNAME/spending-review-agent.git
cd spending-review-agent
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file:
```
GROQ_API_KEY=your_key_here
GROQ_TEXT_MODEL=openai/gpt-oss-120b  #Changed from Llama 3.3 70B which was decommissioned on August 16, 2026
DATABASE_URL=postgresql://user:password@host/dbname
```

Initialize the database once:
```bash
python db.py
```

Run it:
```bash
python app.py
```
Visit `http://127.0.0.1:5003`

## Project structure

```
spending-review-agent/
├── app.py                  # Flask route handling file upload and review
├── review_agent.py          # core reasoning logic, tool-calling loop, memory context, duplicate check
├── db.py                     # Postgres connection, schema, persistence, hashing
├── templates/
│   └── index.html              # React + Tailwind upload and results interface
├── .env                         # API key, model name, database URL (not committed)
├── .gitignore
└── requirements.txt
```

## Related writing

- [Building an Agent That Decides What to Check, Not Just How to Answer](https://medium.com/@salifyataala/building-an-agent-that-decides-what-to-check-not-just-how-to-answer-e9f63a4fc418) : The agent's core reasoning capability, validated with a planted duplicate-detection test
- [Giving an Agent Memory, Without Letting It Confuse Memory for Fact](https://medium.com/@salifyataala/giving-an-agent-memory-without-letting-it-confuse-memory-for-fact-cd6ceef465de) : Persistence, memory, and duplicate detection
- [Adding a Real Agent Loop: Three Rounds of Finding Out Why It Wasn't Enough](https://medium.com/@salifyataala/adding-a-real-agent-loop-three-rounds-of-finding-out-why-it-wasnt-enough-a314f0a3837c) : Tool-calling, guardrails, and a genuine false-positive finding
- [Testing an Agent Against a Dataset Built to Trick It](https://medium.com/@salifyataala/testing-an-agent-against-a-dataset-built-to-trick-it-7f1e819b6e37) : Validating everything above against a larger, deliberately messy dataset

## Status

Core reasoning, memory, duplicate detection, tool-calling, and a real agent loop are all working and tested — including against a deliberately messy, larger dataset built specifically to expose false positives, not just confirm correct behavior. Guardrails have been tuned through multiple documented rounds of real failure, not assumed correct on the first attempt. Known next step: a proper multi-tenant setup is not yet built this currently analyzes one uploaded file per session rather than serving multiple ongoing clients.

---

Built by Salifyanji Malunga Taala — [LinkedIn](https://www.linkedin.com/in/salifyanji-m-taala-030725226/) · [GitHub](https://github.com/SalifyaTaala) · [Blog](https://medium.com/@salifyataala)
