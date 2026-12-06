"""SQLite memory: last N turns per sender, subscriptions, mock tickets, hand-offs.

Senders are stored by a hash key. The raw WhatsApp address is kept only in `users.address` because
announce.py needs it to send alerts; it is never printed (see privacy.for_log). The DB file is
git-ignored.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager

from . import config

_lock = threading.Lock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    key TEXT PRIMARY KEY,
    address TEXT NOT NULL,
    first_seen REAL NOT NULL,
    subscribed INTEGER NOT NULL DEFAULT 0,
    topics TEXT NOT NULL DEFAULT '[]',
    frustration REAL NOT NULL DEFAULT 0,
    last_user_text TEXT NOT NULL DEFAULT '',
    lang TEXT NOT NULL DEFAULT 'en'
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    ts REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS messages_key ON messages(key, id);
CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY,
    key TEXT NOT NULL,
    challan_id TEXT NOT NULL,
    problem_type TEXT NOT NULL,
    reason TEXT NOT NULL,
    owner TEXT NOT NULL,
    status TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS handoffs (
    handoff_id TEXT PRIMARY KEY,
    key TEXT NOT NULL,
    reason TEXT NOT NULL,
    summary TEXT NOT NULL,
    created REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS alerts_sent (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    alert_text TEXT NOT NULL,
    recipients INTEGER NOT NULL,
    ts REAL NOT NULL
);
"""


@contextmanager
def _conn():
    with _lock:
        con = sqlite3.connect(config.DB_PATH)
        con.row_factory = sqlite3.Row
        try:
            con.executescript(SCHEMA)
            yield con
            con.commit()
        finally:
            con.close()


def ensure_user(key: str, address: str) -> bool:
    """Create the user if new. Returns True if this is the first contact."""
    with _conn() as con:
        row = con.execute("SELECT key FROM users WHERE key=?", (key,)).fetchone()
        if row:
            return False
        con.execute("INSERT INTO users(key, address, first_seen) VALUES (?,?,?)", (key, address, time.time()))
        return True


def get_user(key: str) -> dict:
    with _conn() as con:
        row = con.execute("SELECT * FROM users WHERE key=?", (key,)).fetchone()
        if not row:
            return {}
        d = dict(row)
        d["topics"] = json.loads(d["topics"])
        return d


def update_user(key: str, **fields) -> None:
    if "topics" in fields:
        fields["topics"] = json.dumps(fields["topics"])
    cols = ", ".join(f"{k}=?" for k in fields)
    with _conn() as con:
        con.execute(f"UPDATE users SET {cols} WHERE key=?", (*fields.values(), key))


def add_message(key: str, role: str, content: str) -> None:
    with _conn() as con:
        con.execute("INSERT INTO messages(key, role, content, ts) VALUES (?,?,?,?)", (key, role, content, time.time()))


def history(key: str, turns: int | None = None) -> list[dict]:
    """Last N exchanges as Anthropic messages, oldest first, starting with a user message."""
    limit = (turns or config.HISTORY_TURNS) * 2
    with _conn() as con:
        rows = con.execute(
            "SELECT role, content FROM messages WHERE key=? ORDER BY id DESC LIMIT ?", (key, limit)
        ).fetchall()
    msgs = [{"role": r["role"], "content": r["content"]} for r in reversed(rows)]
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    # Merge accidental same-role neighbours (e.g. a failed reply) so roles alternate.
    merged: list[dict] = []
    for m in msgs:
        if merged and merged[-1]["role"] == m["role"]:
            merged[-1]["content"] += "\n" + m["content"]
        else:
            merged.append(dict(m))
    return merged


def assistant_turns(key: str) -> int:
    with _conn() as con:
        return con.execute("SELECT COUNT(*) FROM messages WHERE key=? AND role='assistant'", (key,)).fetchone()[0]


def reset(key: str) -> None:
    with _conn() as con:
        con.execute("DELETE FROM messages WHERE key=?", (key,))
        con.execute("UPDATE users SET frustration=0, last_user_text='' WHERE key=?", (key,))


def _next_id(con, table: str, col: str, prefix: str, start: int) -> str:
    n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    return f"{prefix}{start + n + 1}"


def create_ticket(key: str, challan_id: str, problem_type: str, reason: str, owner: str) -> str:
    with _conn() as con:
        tid = _next_id(con, "tickets", "ticket_id", "DEMO-TKT-", 6000)
        con.execute(
            "INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?)",
            (tid, key, challan_id, problem_type, reason, owner, "received", time.time()),
        )
        return tid


def find_ticket(key: str, challan_id: str) -> dict | None:
    with _conn() as con:
        row = con.execute(
            "SELECT * FROM tickets WHERE key=? AND challan_id=? ORDER BY created DESC LIMIT 1", (key, challan_id)
        ).fetchone()
        return dict(row) if row else None


def create_handoff(key: str, reason: str, summary: str) -> str:
    with _conn() as con:
        hid = _next_id(con, "handoffs", "handoff_id", "DEMO-HO-", 300)
        con.execute("INSERT INTO handoffs VALUES (?,?,?,?,?)", (hid, key, reason, summary, time.time()))
        return hid


def subscribers(topic: str | None = None) -> list[dict]:
    with _conn() as con:
        rows = con.execute("SELECT key, address, topics, lang FROM users WHERE subscribed=1").fetchall()
    out = []
    for r in rows:
        topics = json.loads(r["topics"]) or ["all"]
        if topic is None or "all" in topics or topic in topics:
            out.append({"key": r["key"], "address": r["address"], "topics": topics, "lang": r["lang"]})
    return out


def log_alert(text: str, recipients: int) -> None:
    with _conn() as con:
        con.execute("INSERT INTO alerts_sent(alert_text, recipients, ts) VALUES (?,?,?)", (text, recipients, time.time()))
