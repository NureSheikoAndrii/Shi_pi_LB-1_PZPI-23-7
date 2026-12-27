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
        ("ab", 422),           # 2 after trim -> too short
        ("abc", 201),          # 3 -> ok
        ("  abc  ", 201),      # trim -> 3 -> ok
        ("  ab  ", 422),       # trim -> 2 -> too short
        ("a" * 120, 201),      # 120 -> ok
        ("a" * 121, 422),      # 121 -> too long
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