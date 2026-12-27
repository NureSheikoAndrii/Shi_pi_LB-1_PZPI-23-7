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