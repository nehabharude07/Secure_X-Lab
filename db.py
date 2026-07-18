"""
Database helper module for SecureX Lab.
Uses Python's built-in sqlite3 module (no external DB driver required).
"""
import sqlite3
import os

_default_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance", "securex.db")
# On serverless platforms with a read-only filesystem (e.g. Vercel), set the
# DB_PATH environment variable to a writable location like /tmp/securex.db.
# NOTE: /tmp on serverless platforms is wiped between cold starts, so data
# (accounts, progress, etc.) will NOT persist reliably there - see README
# section "Deploying this app" for platforms that don't have this problem.
DB_PATH = os.environ.get("DB_PATH", _default_path)
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query(sql, args=(), one=False):
    conn = get_db()
    cur = conn.execute(sql, args)
    rv = cur.fetchall()
    conn.close()
    return (rv[0] if rv else None) if one else rv


def execute(sql, args=()):
    conn = get_db()
    cur = conn.execute(sql, args)
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id