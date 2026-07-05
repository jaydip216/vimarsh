"""SQLite persistence for chats, evaluations, follow-up messages, and memory.

Single-user, local tool: one database file at `app/data/vimarsh.db`, no user
table. Uploaded files still live under `app/runs/<id>/`; this DB stores the
structured state the UI reads (history, evaluation payloads, chat threads) and
the cross-evaluation memory profile.

Design notes:
- `check_same_thread=False` + a module lock so the async pipeline task and the
  request handlers can share one connection safely.
- Timestamps are ISO-8601 UTC strings (sortable, human-readable).
"""
from __future__ import annotations

import json
import sqlite3
import threading
from datetime import datetime, timezone
from typing import Any, Optional

from app.config import DATA_DIR, DB_PATH

_conn: Optional[sqlite3.Connection] = None
_lock = threading.Lock()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


_SCHEMA = """
CREATE TABLE IF NOT EXISTS chats (
    id            TEXT PRIMARY KEY,
    title         TEXT NOT NULL DEFAULT '',
    question      TEXT,
    topic         TEXT,
    status        TEXT NOT NULL DEFAULT 'pending',   -- pending|processing|done|error
    stage         TEXT,                              -- transcribing|researching|evaluating
    error         TEXT,
    overall_score REAL,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluations (
    chat_id         TEXT PRIMARY KEY REFERENCES chats(id) ON DELETE CASCADE,
    result_json     TEXT NOT NULL,
    transcript      TEXT,
    reference_brief TEXT,
    run_dir         TEXT
);

CREATE TABLE IF NOT EXISTS messages (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    chat_id    TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
    role       TEXT NOT NULL,                        -- user|assistant
    content    TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS memory_items (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    category      TEXT NOT NULL,                     -- parameter name / theme
    kind          TEXT NOT NULL,                     -- weakness|strength
    statement     TEXT NOT NULL,
    occurrences   INTEGER NOT NULL DEFAULT 1,
    avg_score     REAL,
    examples_json TEXT NOT NULL DEFAULT '[]',
    first_seen    TEXT NOT NULL,
    last_seen     TEXT NOT NULL,
    UNIQUE(category, kind)
);
"""


def init_db() -> None:
    """Create the DB file and schema. Idempotent; call once on startup."""
    global _conn
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    _conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    _conn.row_factory = sqlite3.Row
    _conn.execute("PRAGMA foreign_keys = ON")
    _conn.executescript(_SCHEMA)
    _conn.commit()


def _c() -> sqlite3.Connection:
    if _conn is None:
        init_db()
    assert _conn is not None
    return _conn


# --------------------------------------------------------------------------- #
# Chats
# --------------------------------------------------------------------------- #
def create_chat(chat_id: str, *, title: str, topic: Optional[str]) -> None:
    with _lock:
        _c().execute(
            "INSERT INTO chats (id, title, topic, status, created_at) "
            "VALUES (?, ?, ?, 'pending', ?)",
            (chat_id, title, topic, _now()),
        )
        _c().commit()


def set_chat_stage(chat_id: str, stage: str) -> None:
    with _lock:
        _c().execute(
            "UPDATE chats SET status='processing', stage=? WHERE id=?",
            (stage, chat_id),
        )
        _c().commit()


def mark_chat_done(chat_id: str, *, question: Optional[str], overall_score: float) -> None:
    with _lock:
        _c().execute(
            "UPDATE chats SET status='done', stage=NULL, question=?, overall_score=? "
            "WHERE id=?",
            (question, overall_score, chat_id),
        )
        _c().commit()


def mark_chat_error(chat_id: str, error: str) -> None:
    with _lock:
        _c().execute(
            "UPDATE chats SET status='error', stage=NULL, error=? WHERE id=?",
            (error, chat_id),
        )
        _c().commit()


def get_chat(chat_id: str) -> Optional[dict[str, Any]]:
    row = _c().execute("SELECT * FROM chats WHERE id=?", (chat_id,)).fetchone()
    return dict(row) if row else None


def list_chats() -> list[dict[str, Any]]:
    rows = _c().execute(
        "SELECT * FROM chats ORDER BY created_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]


# --------------------------------------------------------------------------- #
# Evaluations
# --------------------------------------------------------------------------- #
def save_evaluation(
    chat_id: str,
    *,
    result: dict[str, Any],
    transcript: str,
    reference_brief: str,
    run_dir: str,
) -> None:
    with _lock:
        _c().execute(
            "INSERT OR REPLACE INTO evaluations "
            "(chat_id, result_json, transcript, reference_brief, run_dir) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                chat_id,
                json.dumps(result, ensure_ascii=False),
                transcript,
                reference_brief,
                run_dir,
            ),
        )
        _c().commit()


def get_evaluation(chat_id: str) -> Optional[dict[str, Any]]:
    row = _c().execute(
        "SELECT * FROM evaluations WHERE chat_id=?", (chat_id,)
    ).fetchone()
    if not row:
        return None
    data = dict(row)
    data["result"] = json.loads(data["result_json"])
    return data


# --------------------------------------------------------------------------- #
# Messages (follow-up thread)
# --------------------------------------------------------------------------- #
def add_message(chat_id: str, role: str, content: str) -> None:
    with _lock:
        _c().execute(
            "INSERT INTO messages (chat_id, role, content, created_at) "
            "VALUES (?, ?, ?, ?)",
            (chat_id, role, content, _now()),
        )
        _c().commit()


def list_messages(chat_id: str) -> list[dict[str, Any]]:
    rows = _c().execute(
        "SELECT * FROM messages WHERE chat_id=? ORDER BY id ASC", (chat_id,)
    ).fetchall()
    return [dict(r) for r in rows]


# --------------------------------------------------------------------------- #
# Memory (recurring strength/weakness profile)
# --------------------------------------------------------------------------- #
def upsert_memory_item(
    *,
    category: str,
    kind: str,
    statement: str,
    score: Optional[float],
    example: Optional[str],
) -> None:
    """Insert or fold a recurring pattern into the profile.

    On repeat (same category+kind): bump occurrences, roll the average score,
    refresh the statement, and append a de-duplicated example.
    """
    now = _now()
    with _lock:
        row = _c().execute(
            "SELECT * FROM memory_items WHERE category=? AND kind=?",
            (category, kind),
        ).fetchone()
        if row is None:
            _c().execute(
                "INSERT INTO memory_items "
                "(category, kind, statement, occurrences, avg_score, examples_json, "
                " first_seen, last_seen) VALUES (?, ?, ?, 1, ?, ?, ?, ?)",
                (
                    category,
                    kind,
                    statement,
                    score,
                    json.dumps([example] if example else [], ensure_ascii=False),
                    now,
                    now,
                ),
            )
        else:
            occ = row["occurrences"] + 1
            if row["avg_score"] is None:
                avg = score
            elif score is None:
                avg = row["avg_score"]
            else:
                avg = (row["avg_score"] * row["occurrences"] + score) / occ
            examples = json.loads(row["examples_json"])
            if example and example not in examples:
                examples = (examples + [example])[-5:]  # keep the 5 most recent
            _c().execute(
                "UPDATE memory_items SET statement=?, occurrences=?, avg_score=?, "
                "examples_json=?, last_seen=? WHERE id=?",
                (statement, occ, avg, json.dumps(examples, ensure_ascii=False), now, row["id"]),
            )
        _c().commit()


def list_memory_items() -> list[dict[str, Any]]:
    rows = _c().execute(
        "SELECT * FROM memory_items ORDER BY occurrences DESC, last_seen DESC"
    ).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["examples"] = json.loads(d["examples_json"])
        out.append(d)
    return out
