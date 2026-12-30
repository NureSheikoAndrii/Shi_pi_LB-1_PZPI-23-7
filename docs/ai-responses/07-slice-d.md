# AI Response — Запис 7: Зріз D (Фільтри + чисті предикати)

**Запит:** «Використай Skill tracker-slice для зрізу D: GET /issues?status&priority (AND-семантика, порожній результат -> 200 [], невідоме значення -> 422), чисті предикати matches_status(issue, value) і matches_priority(issue, value) (value=None -> True, інакше точна рівність; без БД і без мутацій) + тести T04, T05, T06. Контекст: docs/requirements.md (§Сортування, §Каталог помилок), docs/api-contract.md (§4), SKILL.md, references/slices.md (Slice D). Дозволені файли: app/services.py, app/routes.py, tests/test_issues.py. Не змінюй API, залежності, docs/. Не додавай FR-08.»

**Відповідь AI:**

## План (коротко)
1. `app/services.py`: додати чисті предикати `matches_status` / `matches_priority` (без БД, без мутацій) і `list_issues_filtered` (AND, `ORDER BY created_at ASC, id ASC`).
2. `app/routes.py`: `GET /issues` приймає `status` і `priority` query-параметри; невідомі значення → 422.
3. `tests/test_issues.py`: додати T04 (status), T05 (priority + unknown → 422), T06 (AND-перетин).
4. Запустити `pytest` + `ruff`.

---

## `app/services.py` (додано в кінець)

```python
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

---
app/routes.py (змінено GET /issues)
---

@router.get("/issues")
def list_issues(
    request: Request,
    status: str | None = None,
    priority: str | None = None,
):
    if status is not None and status not in ("OPEN", "IN_PROGRESS", "CLOSED"):
        raise HTTPException(status_code=422, detail="Invalid status filter")
    if priority is not None and priority not in ("low", "medium", "high"):
        raise HTTPException(status_code=422, detail="Invalid priority filter")
    return services.list_issues_filtered(_db(request), status=status, priority=priority)

---
tests/test_issues.py (додано в кінець)
---

# ============================================================
# Slice D — T04, T05, T06 (filters)
# ============================================================

def test_filter_by_status(client):
    a = client.post("/issues", json={"title": "Open one"}).json()["id"]
    b = client.post("/issues", json={"title": "Progress one"}).json()["id"]
    c = client.post("/issues", json={"title": "Closed one"}).json()["id"]
    client.patch(f"/issues/{b}/status", json={"status": "IN_PROGRESS"})
    client.patch(f"/issues/{c}/status", json={"status": "CLOSED"})

    r = client.get("/issues", params={"status": "OPEN"})
    assert r.status_code == 200
    assert [i["id"] for i in r.json()] == [a]

    r = client.get("/issues", params={"status": "IN_PROGRESS"})
    assert [i["id"] for i in r.json()] == [b]

    r = client.get("/issues", params={"status": "CLOSED"})
    assert [i["id"] for i in r.json()] == [c]

    r = client.get("/issues", params={"status": "CLOSED", "priority": "high"})
    assert r.status_code == 200
    assert r.json() == []


def test_filter_by_priority_and_unknown_value(client):
    a = client.post("/issues", json={"title": "Low", "priority": "low"}).json()["id"]
    b = client.post("/issues", json={"title": "High", "priority": "high"}).json()["id"]
    client.post("/issues", json={"title": "Med", "priority": "medium"})

    r = client.get("/issues", params={"priority": "low"})
    assert [i["id"] for i in r.json()] == [a]

    r = client.get("/issues", params={"priority": "high"})
    assert [i["id"] for i in r.json()] == [b]

    r = client.get("/issues", params={"priority": "urgent"})
    assert r.status_code == 422

    r = client.get("/issues", params={"status": "BOGUS"})
    assert r.status_code == 422


def test_filter_and_intersection(client):
    i1 = client.post("/issues", json={"title": "O-M", "priority": "medium"}).json()["id"]
    i2 = client.post("/issues", json={"title": "O-H", "priority": "high"}).json()["id"]
    i3 = client.post("/issues", json={"title": "P-H", "priority": "high"}).json()["id"]
    client.patch(f"/issues/{i3}/status", json={"status": "IN_PROGRESS"})

    r = client.get("/issues", params={"status": "OPEN", "priority": "high"})
    assert r.status_code == 200
    assert [i["id"] for i in r.json()] == [i2]

    r = client.get("/issues", params={"status": "OPEN", "priority": "medium"})
    assert [i["id"] for i in r.json()] == [i1]

    r = client.get("/issues", params={"status": "CLOSED", "priority": "low"})
    assert r.status_code == 200
    assert r.json() == []

---
Перевірка
$ python -m pytest -q
---
......................                                                   [100%]
22 passed, 1 warning in 1.76s

$ python -m ruff check app tests --select E4,E7,E9,F,I
All checks passed!
