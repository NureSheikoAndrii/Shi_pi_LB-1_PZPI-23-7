"""Business rules: status matrix, PATCH semantics, filters. Filled in slices."""
from __future__ import annotations

from datetime import datetime, timezone

from .database import connect

STATUSES = ("OPEN", "IN_PROGRESS", "CLOSED")

# Allowed transitions. Same-state -> success without change (handled separately).
_ALLOWED = {
    "OPEN": {"IN_PROGRESS", "CLOSED"},
    "IN_PROGRESS": {"CLOSED"},
    "CLOSED": set(),
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def list_users(db_path: str) -> list[dict]:
    conn = connect(db_path)
    try:
        rows = conn.execute("SELECT id, name FROM users ORDER BY id").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _user_exists(conn, user_id: int) -> bool:
    row = conn.execute("SELECT 1 FROM users WHERE id = ?", (user_id,)).fetchone()
    return row is not None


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


def patch_issue(db_path: str, issue_id: int, changes: dict) -> tuple[str, dict | None]:
    """
    Returns (outcome, issue_dict_or_None).
    outcome in: "ok", "not_found", "conflict", "invalid_assignee"
    `changes` contains ONLY explicitly passed fields (exclude_unset=True).
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        if row is None:
            return "not_found", None
        if row["status"] == "CLOSED":
            return "conflict", None
        # M2: mutation — write title BEFORE validating assignee
        if "title" in changes:
            conn.execute(
                "UPDATE issues SET title = ? WHERE id = ?",
                (changes["title"], issue_id),
            )
            conn.commit()
        # Validate assignee if provided and not None.
        if "assignee_id" in changes and changes["assignee_id"] is not None:
            if not _user_exists(conn, changes["assignee_id"]):
                return "invalid_assignee", None

        if not changes:
            return "ok", dict(row)

        sets = []
        params = []
        for field in ("title", "description", "priority", "assignee_id"):
            if field in changes:
                sets.append(f"{field} = ?")
                params.append(changes[field])
        params.append(issue_id)
        conn.execute(
            f"UPDATE issues SET {', '.join(sets)} WHERE id = ?", params
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        return "ok", dict(updated)
    finally:
        conn.close()


def change_status(db_path: str, issue_id: int, new_status: str) -> tuple[str, dict | None]:
    """
    Returns (outcome, issue_dict_or_None).
    outcome in: "ok", "not_found", "conflict".
    """
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        if row is None:
            return "not_found", None
        current = row["status"]
        if new_status == current:
            return "ok", dict(row)
        if new_status not in _ALLOWED.get(current, set()):
            return "conflict", None
        conn.execute(
            "UPDATE issues SET status = ? WHERE id = ?", (new_status, issue_id)
        )
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        return "ok", dict(updated)
    finally:
        conn.close()

def add_comment(db_path: str, issue_id: int, author_id: int, text: str) -> tuple[str, dict | None]:
    """
    Returns (outcome, comment_dict_or_None).
    outcome in: "ok", "not_found".
    """
    conn = connect(db_path)
    try:
        issue = conn.execute(
            "SELECT id FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        if issue is None:
            return "not_found", None
        cur = conn.execute(
            """
            INSERT INTO comments (issue_id, author_id, text, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (issue_id, author_id, text, utc_now()),
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM comments WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return "ok", dict(row)
    finally:
        conn.close()


def list_comments(db_path: str, issue_id: int) -> tuple[str, list[dict] | None]:
    """
    Returns (outcome, comments_list_or_None).
    outcome in: "ok", "not_found".
    """
    conn = connect(db_path)
    try:
        issue = conn.execute(
            "SELECT id FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        if issue is None:
            return "not_found", None
        rows = conn.execute(
            "SELECT * FROM comments WHERE issue_id = ? "
            "ORDER BY created_at ASC, id ASC",
            (issue_id,),
        ).fetchall()
        return "ok", [dict(r) for r in rows]
    finally:
        conn.close()

def matches_status(issue: dict, value: str | None) -> bool:
    """Pure predicate. None -> do not filter; else exact match. No DB, no mutation."""
    if value is None:
        return True
    return issue["status"] == value


def matches_priority(issue: dict, value: str | None) -> bool:
    """Pure predicate. None -> do not filter; else exact match. No DB, no mutation."""
    if value is None:
        return True
    return issue["priority"] == value


def list_issues_filtered(
    db_path: str, status: str | None = None, priority: str | None = None
) -> list[dict]:
    """GET /issues with optional AND filters; ORDER BY created_at ASC, id ASC."""
    issues = list_issues(db_path)
    return [
        i
        for i in issues
        if matches_status(i, status) and matches_priority(i, priority)
    ]
