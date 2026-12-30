# AI Response — Запис 6: Зріз C (Коментарі)

**Запит:** «Використай Skill tracker-slice для зрізу C: POST /issues/{id}/comments (author_id 1|2, text trim 1..1000, 422 на порожній/невідомий автор, 404 на невідому заявку, коментар на CLOSED дозволено) та GET /issues/{id}/comments (сортування created_at ASC, id ASC, 404) + тести T11, T12. Контекст: docs/requirements.md (§Модель даних Comment, §Сортування, §Каталог помилок), docs/api-contract.md (§8, §9), SKILL.md, references/slices.md (Slice C). Дозволені файли: app/routes.py, app/services.py, app/schemas.py, tests/test_comments.py. Не змінюй API, залежності, docs/. Не додавай FR-08.»

**Відповідь AI:**

## План (коротко)
1. `app/schemas.py`: додати `CommentCreate` (trim `text` через `mode="before"`, `min_length=1`, `max_length=1000`, `author_id` ∈ {1,2}) і `CommentOut`. Важливо: на верхньому рівні модуля, не вкладені в `IssueOut`.
2. `app/services.py`: додати `add_comment` (перевіряє лише існування заявки — коментар на CLOSED дозволено, FR-06) і `list_comments` (`ORDER BY created_at ASC, id ASC`).
3. `app/routes.py`: додати `POST /issues/{issue_id}/comments` (201) і `GET /issues/{issue_id}/comments` (200/404), оновити імпорт `CommentCreate`.
4. `tests/test_comments.py`: додати T11, T12 (залишити `test_users_seeded`).
5. Запустити `pytest` + `ruff`.

---

## `app/schemas.py` (додано в кінець; на верхньому рівні)

```python
class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    author_id: int
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text", mode="before")
    @classmethod
    def _text_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("author_id")
    @classmethod
    def _author_allowed(cls, v: int) -> int:
        if v not in (1, 2):
            raise ValueError("author_id must be 1 or 2")
        return v


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    issue_id: int
    author_id: int
    text: str
    created_at: str

---
app/services.py (додано в кінець)
---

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

---
app/routes.py (оновлений імпорт + два маршрути)
===
from .schemas import CommentCreate, IssueCreate, IssuePatch, StatusUpdate

@router.post("/issues/{issue_id}/comments", status_code=201)
def add_comment(issue_id: int, payload: CommentCreate, request: Request):
    outcome, comment = services.add_comment(
        _db(request), issue_id, payload.author_id, payload.text
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    return comment


@router.get("/issues/{issue_id}/comments")
def list_comments(issue_id: int, request: Request):
    outcome, comments = services.list_comments(_db(request), issue_id)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    return comments

---
tests/test_comments.py
---
"""Slice C tests: T11, T12 (comments) + existing users_seeded."""


# --- existing: users seeded ---
def test_users_seeded(client):
    r = client.get("/users")
    assert r.status_code == 200
    assert r.json() == [
        {"id": 1, "name": "Agent A"},
        {"id": 2, "name": "Agent B"},
    ]


# --- T11: valid comment -> 201 and appears in list; empty text -> 422 ---
def test_comment_create_and_list(client):
    iid = client.post("/issues", json={"title": "Comment target"}).json()["id"]

    r = client.post(
        f"/issues/{iid}/comments",
        json={"author_id": 1, "text": "First comment"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["issue_id"] == iid
    assert body["author_id"] == 1
    assert body["text"] == "First comment"
    assert body["created_at"]

    # appears in list
    lst = client.get(f"/issues/{iid}/comments")
    assert lst.status_code == 200
    assert len(lst.json()) == 1
    assert lst.json()[0]["text"] == "First comment"

    # empty text -> 422
    r = client.post(f"/issues/{iid}/comments", json={"author_id": 1, "text": ""})
    assert r.status_code == 422

    # whitespace-only text -> 422 (trim to "")
    r = client.post(f"/issues/{iid}/comments", json={"author_id": 1, "text": "   "})
    assert r.status_code == 422

    # unknown author_id -> 422
    r = client.post(
        f"/issues/{iid}/comments",
        json={"author_id": 3, "text": "Valid text"},
    )
    assert r.status_code == 422


# --- T12: comment on unknown issue -> 404; comment on CLOSED allowed ---
def test_comment_unknown_issue_and_closed_allowed(client):
    # unknown issue -> 404
    r = client.post(
        "/issues/99999/comments",
        json={"author_id": 1, "text": "Valid text"},
    )
    assert r.status_code == 404

    # GET on unknown issue -> 404
    assert client.get("/issues/99999/comments").status_code == 404

    # comment on CLOSED is allowed (FR-06)
    iid = client.post("/issues", json={"title": "Close then comment"}).json()["id"]
    client.patch(f"/issues/{iid}/status", json={"status": "CLOSED"})

    r = client.post(
        f"/issues/{iid}/comments",
        json={"author_id": 2, "text": "Comment on closed"},
    )
    assert r.status_code == 201
    assert r.json()["author_id"] == 2

---
$ python -m pytest -q
---
...................                                                      [100%]
19 passed, 1 warning in 1.48s

$ python -m ruff check app tests --select E4,E7,E9,F,I
All checks passed!

