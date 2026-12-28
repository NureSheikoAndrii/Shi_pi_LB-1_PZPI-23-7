"""Tests for issues: Slice A (T01-T03) + Slice B (T07-T10, T14)."""
import pytest

# ============================================================
# Slice A — T01, T02, T03
# ============================================================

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


# ============================================================
# Slice B — T07, T08, T09, T10, T14
# ============================================================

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

# ============================================================
# Slice D — T04, T05, T06 (filters)
# ============================================================

def test_filter_by_status(client):
    # create 3 issues in different statuses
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

    # zero matches -> 200 []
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

    # unknown priority -> 422
    r = client.get("/issues", params={"priority": "urgent"})
    assert r.status_code == 422

    # unknown status -> 422
    r = client.get("/issues", params={"status": "BOGUS"})
    assert r.status_code == 422


def test_filter_and_intersection(client):
    # four combinations
    i1 = client.post("/issues", json={"title": "O-M", "priority": "medium"}).json()["id"]
    i2 = client.post("/issues", json={"title": "O-H", "priority": "high"}).json()["id"]
    i3 = client.post("/issues", json={"title": "P-H", "priority": "high"}).json()["id"]
    client.patch(f"/issues/{i3}/status", json={"status": "IN_PROGRESS"})

    # status=OPEN & priority=high -> only i2
    r = client.get("/issues", params={"status": "OPEN", "priority": "high"})
    assert r.status_code == 200
    assert [i["id"] for i in r.json()] == [i2]

    # status=OPEN & priority=medium -> only i1
    r = client.get("/issues", params={"status": "OPEN", "priority": "medium"})
    assert [i["id"] for i in r.json()] == [i1]

    # no match -> []
    r = client.get("/issues", params={"status": "CLOSED", "priority": "low"})
    assert r.status_code == 200
    assert r.json() == []

# ============================================================
# T13 — persistence after restart
# ============================================================

def test_persistence_after_restart(tmp_path):
    """Create an issue, then build a new app on the same DB file."""
    from fastapi.testclient import TestClient

    from app.main import create_app

    db = str(tmp_path / "persist.db")

    app1 = create_app(db)
    with TestClient(app1) as c1:
        r = c1.post("/issues", json={"title": "Survives restart"})
        assert r.status_code == 201
        iid = r.json()["id"]

    app2 = create_app(db)
    with TestClient(app2) as c2:
        r = c2.get(f"/issues/{iid}")
        assert r.status_code == 200
        assert r.json()["title"] == "Survives restart"

        users = c2.get("/users").json()
        assert users == [
            {"id": 1, "name": "Agent A"},
            {"id": 2, "name": "Agent B"},
        ]