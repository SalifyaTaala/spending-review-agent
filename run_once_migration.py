# run_once_migration.py
from db import get_connection

conn = get_connection()
cur = conn.cursor()
cur.execute("ALTER TABLE reviews ADD COLUMN IF NOT EXISTS content_hash TEXT UNIQUE")
conn.commit()
cur.close()
conn.close()
print("Migration complete.")