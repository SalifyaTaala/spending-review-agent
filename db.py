import psycopg2
import os
import json
import hashlib
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    return psycopg2.connect(os.getenv("DATABASE_URL"))


def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS reviews (
            id SERIAL PRIMARY KEY,
            reviewed_at TIMESTAMP DEFAULT NOW(),
            summary TEXT,
            flags JSONB,
            total_entries_reviewed INTEGER,
            content_hash TEXT UNIQUE
        )
    """)
    conn.commit()
    cur.close()
    conn.close()


def hash_entries(entries):
    """Create a stable hash of the entries content, so identical uploads
    can be detected regardless of filename."""
    content = json.dumps(entries, sort_keys=True)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def find_review_by_hash(content_hash):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT reviewed_at, summary, flags, total_entries_reviewed FROM reviews WHERE content_hash = %s",
        (content_hash,)
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row:
        return {
            "reviewed_at": str(row[0]), "summary": row[1],
            "flags": row[2], "total_entries_reviewed": row[3]
        }
    return None


def get_recent_reviews(limit=3):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT reviewed_at, summary, flags FROM reviews ORDER BY reviewed_at DESC LIMIT %s",
        (limit,)
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {"reviewed_at": str(r[0]), "summary": r[1], "flags": r[2]}
        for r in rows
    ]


def save_review(summary, flags, total_entries_reviewed, content_hash):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO reviews (summary, flags, total_entries_reviewed, content_hash) VALUES (%s, %s, %s, %s)",
            (summary, json.dumps(flags), total_entries_reviewed, content_hash)
        )
        conn.commit()
        cur.close()
        conn.close()
    except Exception as e:
        print(f"[DEBUG] Database save failed: {e}")


if __name__ == "__main__":
    init_db()
    print("Database initialized.")