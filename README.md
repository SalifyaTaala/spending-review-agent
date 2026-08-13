# Spending Review Agent

An AI agent that reviews an uploaded expense log and decides for itself what's worth a human's attention, not a fixed checklist, a genuine judgment call, grounded strictly in the data it's given.

## What it does

1. Accepts an **uploaded CSV** expense log
2. Checks whether this exact data has been reviewed before, by content hash, if so, returns the prior result instantly instead of re-analyzing
3. If it's new data, the agent **reasons over the entire log** and decides what's worth flagging,duplicates, unusual amounts, unresolved data-quality issues, spending concentration, or anything else that seems genuinely worth a second look
4. Produces a plain-language **summary** and a list of specific **flags**, each with a reason
5. **Saves every review** to a database, so future reviews can reference recent history to notice trends across time, without treating that history as fact about the current data

## Why it's built this way

Most of the projects earlier in this series follow a single-question, single-answer shape: input in, one grounded response out. This one is different by design, it's meant to demonstrate a genuinely agentic capability, deciding *what* to check rather than just *how* to answer a fixed question.

**Validating that this actually works**, not just that it runs, meant deliberately planting a known test case: the same receipt uploaded multiple times, specifically to see whether the agent would notice the repetition on its own and flag it as a likely duplicate. It did  unprompted, without being told duplicates were the specific thing being tested.

**Memory was added carefully, not just functionally.** Past reviews are fed back into the prompt as context for noticing trends, with an explicit instruction that they are the agent's own prior output, not verified fact about the current data. Without that boundary, there's a real risk of the agent citing a stale or even wrong past conclusion as if it were established truth.

**Duplicate detection lives at the same layer as memory**, and for a related reason: uploading the same file twice wastes a real API call, but it also risks warping the agent's sense of what's a genuine repeated pattern versus a repeated test upload. Catching exact duplicates by content hash, before any analysis runs, keeps both the API usage and the memory layer honest.

## Tech stack

- Python, Flask
- Groq API for the reasoning itself
- PostgreSQL (hosted on Neon) for persistent review storage and memory
- React (CDN, no build step) + Tailwind CSS for the interface
- Model name centralized in `.env`, consistent with the rest of this project series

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
GROQ_TEXT_MODEL=llama-3.3-70b-versatile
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
├── review_agent.py          # core reasoning logic, memory context, duplicate check
├── db.py                     # Postgres connection, schema, persistence, hashing
├── templates/
│   └── index.html              # React + Tailwind upload and results interface
├── .env                         # API key, model name, database URL (not committed)
├── .gitignore
└── requirements.txt
```

## Related writing

- [Building an Agent That Decides What to Check, Not Just How to Answer](https://salifyataala.medium.com/building-an-agent-that-decides-what-to-check-not-just-how-to-answer-e9f63a4fc418?postPublishedType=initial) : the agent's core reasoning capability, validated with a planted duplicate-detection test
- [Giving an Agent Memory, Without Letting It Confuse Memory for Fact](https://salifyataala.medium.com/giving-an-agent-memory-without-letting-it-confuse-memory-for-fact-cd6ceef465de?postPublishedType=initial) : persistence, memory, and duplicate detection

## Status

Core reasoning, memory, and duplicate detection are working and tested, including a deliberately planted test case to validate the agent's judgment rather than just its ability to summarize. Tested so far against a small, mostly hand-built dataset. 
The next real test is a larger, messier, more realistic expense log. Tool-calling and a full agent loop (letting the agent choose to call specific lookup functions rather than reasoning over one static blob of data) are a planned next step, not yet built.

---

Built by Salifyanji Malunga Taala — [LinkedIn](https://www.linkedin.com/in/salifyanji-m-taala-030725226/) · [GitHub](https://github.com/SalifyaTaala) · [Blog](https://medium.com/@salifyataala)
