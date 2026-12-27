"""Business rules: status matrix, PATCH semantics, filters. Filled in slices."""
from __future__ import annotations

from datetime import datetime, timezone

from .database import connect


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def list_users(db_path: str) -> list[dict]:
    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT id, name FROM users ORDER BY id").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def create_issue(db_path: str, data: dict) -> dict:
    conn = connect(db_path)
    try:
        cur = conn.execute(
            """
            INSERT INTO issues (title, description, status, priority,
                                assignee_id, created_at)
            VALUES (?, ?, 'OPEN', ?, ?, ?)
            """,
            (
                data["title"],
                data.get("description", ""),
                data.get("priority", "medium"),
                data.get("assignee_id"),
                utc_now(),
            ),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def list_issues(db_path: str) -> list[dict]:
    conn = connect(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM issues ORDER BY created_at ASC, id ASC"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_issue(db_path: str, issue_id: int) -> dict | None:
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()