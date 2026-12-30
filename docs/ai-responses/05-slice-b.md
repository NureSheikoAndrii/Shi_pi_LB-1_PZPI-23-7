# AI Response — Запис 5: Зріз B (PATCH + матриця переходів статусів)

**Запит:** «Використай Skill tracker-slice для зрізу B: PATCH /issues/{id} (title, description, priority, assignee_id; null-семантика; атомарність; 422 на невідомі поля; 409 на CLOSED) та PATCH /issues/{id}/status (матриця 3x3, 409 на заборонений перехід) + тести T07-T10, T14. Контекст: docs/requirements.md (§PATCH-правила, §Матриця переходів статусів 3x3, §Каталог помилок), docs/api-contract.md (§6, §7), SKILL.md, references/slices.md (Slice B). Дозволені файли: app/routes.py, app/services.py, app/schemas.py, tests/test_issues.py. Не змінюй API, залежності, docs/. Не додавай FR-08.»

**Відповідь AI:**

## План (коротко)
1. `app/schemas.py`: додати `Status`, `Priority`, `IssuePatch` (з `extra="forbid"`, `_forbid_null` для title/description/priority, trim title `mode="before"`), `StatusUpdate`.
2. `app/services.py`: додати `patch_issue`, `change_status` (матриця `_ALLOWED`, same-state → ok).
3. `app/routes.py`: додати `PATCH /issues/{id}` (перевірка `{}` → 422, 404/409/422), `PATCH /issues/{id}/status`.
4. `tests/test_issues.py`: додати T07, T08, T09, T10, T14 + atomic + 404.
5. Запустити pytest + ruff.

---

## `app/schemas.py`

```python
"""Pydantic input schemas. Validates shape only; business rules live in services."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]


class IssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    priority: Priority = "medium"
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v


class IssuePatch(BaseModel):
    """PATCH /issues/{id}. Only allowed fields; null semantics enforced here."""
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[Priority] = None
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("title", "description", "priority")
    @classmethod
    def _forbid_null(cls, v):
        if v is None:
            raise ValueError("null is not allowed for this field")
        return v


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: str
    priority: str
    assignee_id: Optional[int]
    created_at: str

---
app/services.py
---

"""Business rules: status matrix, PATCH semantics, filters. Filled in slices."""
from __future__ import annotations

from datetime import datetime, timezone

from .database import connect

STATUSES = ("OPEN", "IN_PROGRESS", "CLOSED")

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
    """Returns (outcome, issue). outcome in: ok, not_found, conflict, invalid_assignee."""
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        if row is None:
            return "not_found", None
        if row["status"] == "CLOSED":
            return "conflict", None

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
        conn.execute(f"UPDATE issues SET {', '.join(sets)} WHERE id = ?", params)
        conn.commit()
        updated = conn.execute(
            "SELECT * FROM issues WHERE id = ?", (issue_id,)
        ).fetchone()
        return "ok", dict(updated)
    finally:
        conn.close()


def change_status(db_path: str, issue_id: int, new_status: str) -> tuple[str, dict | None]:
    """Returns (outcome, issue). outcome in: ok, not_found, conflict."""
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

---
app/routes.py
---

"""HTTP layer: converts service results to HTTP responses."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from . import services
from .schemas import IssueCreate, IssuePatch, StatusUpdate

router = APIRouter()


def _db(request: Request) -> str:
    return request.app.state.db_path


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/users")
def users(request: Request):
    return services.list_users(_db(request))


@router.post("/issues", status_code=201)
def create_issue(payload: IssueCreate, request: Request):
    return services.create_issue(_db(request), payload.model_dump())


@router.get("/issues")
def list_issues(request: Request):
    return services.list_issues(_db(request))


@router.get("/issues/{issue_id}")
def get_issue(issue_id: int, request: Request):
    issue = services.get_issue(_db(request), issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")
    return issue


@router.patch("/issues/{issue_id}")
def patch_issue(issue_id: int, payload: IssuePatch, request: Request):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=422, detail="Empty patch body")
    outcome, issue = services.patch_issue(_db(request), issue_id, changes)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    if outcome == "conflict":
        raise HTTPException(status_code=409, detail="Issue is CLOSED")
    if outcome == "invalid_assignee":
        raise HTTPException(status_code=422, detail="Unknown assignee_id")
    return issue


@router.patch("/issues/{issue_id}/status")
def change_status(issue_id: int, payload: StatusUpdate, request: Request):
    outcome, issue = services.change_status(_db(request), issue_id, payload.status)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    if outcome == "conflict":
        raise HTTPException(status_code=409, detail="Forbidden status transition")
    return issue

---
tests/test_issues.py
---

# --- T07: partial PATCH; null for title/priority forbidden ---
def test_patch_partial_and_null_rules(client):
    r = client.post("/issues", json={"title": "Original", "description": "d"})
    iid = r.json()["id"]

    r = client.patch(f"/issues/{iid}", json={"priority": "high"})
    assert r.status_code == 200
    body = r.json()
    assert body["priority"] == "high"
    assert body["title"] == "Original"
    assert body["description"] == "d"

    assert client.patch(f"/issues/{iid}", json={"title": None}).status_code == 422
    assert client.patch(f"/issues/{iid}", json={"priority": None}).status_code == 422
    assert client.patch(f"/issues/{iid}", json={"description": None}).status_code == 422


# --- T08: assignee known/null/unknown ---
def test_assignee_rules(client):
    iid = client.post("/issues", json={"title": "Assign me"}).json()["id"]

    r = client.patch(f"/issues/{iid}", json={"assignee_id": 1})
    assert r.status_code == 200
    assert r.json()["assignee_id"] == 1

    r = client.patch(f"/issues/{iid}", json={"assignee_id": None})
    assert r.status_code == 200
    assert r.json()["assignee_id"] is None

    r = client.patch(f"/issues/{iid}", json={"assignee_id": 999})
    assert r.status_code == 422


# --- T09: allowed transition; same-state -> 200 ---
def test_status_transitions_allowed_and_same(client):
    iid = client.post("/issues", json={"title": "Move"}).json()["id"]

    r = client.patch(f"/issues/{iid}/status", json={"status": "OPEN"})
    assert r.status_code == 200
    assert r.json()["status"] == "OPEN"

    r = client.patch(f"/issues/{iid}/status", json={"status": "IN_PROGRESS"})
    assert r.status_code == 200
    assert r.json()["status"] == "IN_PROGRESS"

    r = client.patch(f"/issues/{iid}/status", json={"status": "IN_PROGRESS"})
    assert r.status_code == 200

    r = client.patch(f"/issues/{iid}/status", json={"status": "CLOSED"})
    assert r.status_code == 200
    assert r.json()["status"] == "CLOSED"

    r = client.patch(f"/issues/{iid}/status", json={"status": "CLOSED"})
    assert r.status_code == 200


# --- T10: CLOSED -> OPEN = 409, status unchanged ---
def test_closed_cannot_reopen(client):
    iid = client.post("/issues", json={"title": "Close me"}).json()["id"]
    client.patch(f"/issues/{iid}/status", json={"status": "CLOSED"})

    r = client.patch(f"/issues/{iid}/status", json={"status": "OPEN"})
    assert r.status_code == 409
    assert client.get(f"/issues/{iid}").json()["status"] == "CLOSED"

    r = client.patch(f"/issues/{iid}/status", json={"status": "IN_PROGRESS"})
    assert r.status_code == 409

    r = client.patch(f"/issues/{iid}", json={"title": "New title"})
    assert r.status_code == 409


# --- T14: empty PATCH, unknown field, status via general PATCH -> 422 ---
def test_patch_invalid_bodies(client):
    iid = client.post("/issues", json={"title": "Validate"}).json()["id"]

    assert client.patch(f"/issues/{iid}", json={}).status_code == 422
    assert client.patch(f"/issues/{iid}", json={"unknown": 1}).status_code == 422
    assert client.patch(f"/issues/{iid}", json={"status": "CLOSED"}).status_code == 422


# --- Atomicity: valid + invalid in one body -> 422, nothing saved ---
def test_patch_atomic(client):
    iid = client.post("/issues", json={"title": "Atomic"}).json()["id"]
    r = client.patch(
        f"/issues/{iid}",
        json={"title": "Changed", "priority": "bogus"},
    )
    assert r.status_code == 422
    assert client.get(f"/issues/{iid}").json()["title"] == "Atomic"


# --- 404 on unknown issue for both PATCH routes ---
def test_patch_unknown_issue_404(client):
    assert (
        client.patch("/issues/99999", json={"title": "Valid title"}).status_code
        == 404
    )
    assert (
        client.patch("/issues/99999/status", json={"status": "CLOSED"}).status_code
        == 404
    )

---
$ python -m pytest -q
---
.................                                                        [100%]
17 passed, 1 warning in 1.19s

$ python -m ruff check app tests --select E4,E7,E9,F,I
All checks passed!
