# AI Response — Запис 4: Зріз A (створення та читання заявок)

**Запит:** «Використай Skill tracker-slice для зрізу A: створення та читання заявок (POST /issues, GET /issues, GET /issues/{id}) + тести T01-T03. Контекст: docs/requirements.md (§Модель даних, §Каталог помилок, §Сортування), docs/api-contract.md (§3-5), SKILL.md, references/slices.md (Slice A). Дозволені файли: app/routes.py, app/services.py, app/schemas.py, app/database.py, tests/test_issues.py. Не змінюй API, залежності, docs/. Не додавай FR-08.»

**Відповідь AI:**

## План (коротко)
1. Розширити `app/schemas.py`: `IssueCreate` з `extra="forbid"`, trim `title` ДО перевірки довжини (`mode="before"`), defaults для `description`, `priority`, `assignee_id`.
2. Додати в `app/services.py`: `create_issue`, `list_issues`, `get_issue` (сортування `created_at ASC, id ASC`).
3. Додати в `app/routes.py`: `POST /issues` (201), `GET /issues` (200), `GET /issues/{id}` (200/404).
4. Додати тести T01–T03 у `tests/test_issues.py`.
5. Запустити `pytest` + `ruff`.

---

## `app/schemas.py`

```python
"""Pydantic input schemas. Validates shape only; business rules live in services."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class IssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    priority: Literal["low", "medium", "high"] = "medium"
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: str
    priority: str
    assignee_id: Optional[int]
    created_at: str

app/services.py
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
---
app/routes.py
---

"""HTTP layer: converts service results to HTTP responses."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from . import services
from .schemas import IssueCreate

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

---
tests/test_issues.py
---
"""Slice A tests: T01, T02, T03."""
import pytest


# --- T01: create with minimal body ---
def test_create_issue_defaults(client):
    r = client.post("/issues", json={"title": "First issue"})
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1
    assert body["title"] == "First issue"
    assert body["status"] == "OPEN"
    assert body["priority"] == "medium"
    assert body["description"] == ""
    assert body["assignee_id"] is None
    assert body["created_at"]


# --- T02: title trim + length boundaries 2/3/120/121 ---
@pytest.mark.parametrize(
    "title,expected",
    [
        ("ab", 422),
        ("abc", 201),
        ("  abc  ", 201),
        ("  ab  ", 422),
        ("a" * 120, 201),
        ("a" * 121, 422),
    ],
)
def test_title_boundaries(client, title, expected):
    r = client.post("/issues", json={"title": title})
    assert r.status_code == expected
    if expected == 201:
        assert r.json()["title"] == title.strip()


# --- T03: list & details match created; unknown id -> 404 ---
def test_list_and_get_issue(client):
    r1 = client.post("/issues", json={"title": "Alpha"})
    r2 = client.post("/issues", json={"title": "Beta", "priority": "high"})
    assert r1.status_code == 201 and r2.status_code == 201
    id1, id2 = r1.json()["id"], r2.json()["id"]

    lst = client.get("/issues")
    assert lst.status_code == 200
    items = lst.json()
    assert [i["id"] for i in items] == [id1, id2]  # created_at ASC, id ASC

    one = client.get(f"/issues/{id1}")
    assert one.status_code == 200
    assert one.json()["title"] == "Alpha"

    missing = client.get("/issues/99999")
    assert missing.status_code == 404


def test_empty_list_returns_empty_array(client):
    r = client.get("/issues")
    assert r.status_code == 200
    assert r.json() == []

---
$ python -m pytest -q
---
..........                                                               [100%]
10 passed, 1 warning in 0.64s

$ python -m ruff check app tests --select E4,E7,E9,F,I
All checks passed!
    
