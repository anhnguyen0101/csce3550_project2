import os
import time
import sqlite3
from app.keys import generate_rsa_private_key, serialize_private_key_pem

DB_PATH = os.path.join(os.getcwd(), "totally_not_my_privateKeys.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS keys(
                kid INTEGER PRIMARY KEY AUTOINCREMENT,
                key BLOB NOT NULL,
                exp INTEGER NOT NULL
            );
        """)

def ensure_seed_keys():
    """
    Ensure at least:
      - one expired key (exp <= now)
      - one valid key (exp >= now + 3600)
    """
    now = int(time.time())
    with get_conn() as c:
        expired_count = c.execute(
            "SELECT COUNT(*) FROM keys WHERE exp <= ?", (now,)
        ).fetchone()[0]
        valid_count = c.execute(
            "SELECT COUNT(*) FROM keys WHERE exp > ?", (now,)
        ).fetchone()[0]

        if expired_count == 0:
            k = generate_rsa_private_key()
            pem = serialize_private_key_pem(k)
            c.execute(
                "INSERT INTO keys(key, exp) VALUES(?, ?)",
                (sqlite3.Binary(pem), now - 60)
            )

        if valid_count == 0:
            k = generate_rsa_private_key()
            pem = serialize_private_key_pem(k)
            c.execute(
                "INSERT INTO keys(key, exp) VALUES(?, ?)",
                (sqlite3.Binary(pem), now + 3600)
            )

def select_key(expired: bool):
    now = int(time.time())
    sql = (
        "SELECT kid, key, exp FROM keys WHERE exp <= ? ORDER BY exp DESC LIMIT 1"
        if expired else
        "SELECT kid, key, exp FROM keys WHERE exp > ? ORDER BY exp ASC LIMIT 1"
    )
    with get_conn() as c:
        row = c.execute(sql, (now,)).fetchone()
    return row  # sqlite3.Row or None

def get_all_valid_keys():
    now = int(time.time())
    with get_conn() as c:
        rows = c.execute(
            "SELECT kid, key, exp FROM keys WHERE exp > ? ORDER BY exp ASC",
            (now,)
        ).fetchall()
    return rows
