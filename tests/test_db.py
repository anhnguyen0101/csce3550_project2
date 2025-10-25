# tests/test_db.py
import time
import sqlite3

def test_db_seed_has_expired_and_valid(server_env):
    db = server_env["db"]
    now = int(time.time())

    conn = sqlite3.connect(db.DB_PATH)
    cur = conn.cursor()

    # Table exists
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='keys'")
    assert cur.fetchone() is not None

    # At least one expired and one valid key
    cur.execute("SELECT COUNT(*) FROM keys WHERE exp <= ?", (now,))
    expired_count = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM keys WHERE exp >  ?", (now,))
    valid_count = cur.fetchone()[0]

    conn.close()

    assert expired_count >= 1
    assert valid_count >= 1
