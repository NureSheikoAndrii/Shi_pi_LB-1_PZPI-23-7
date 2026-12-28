"""LR3 tests: AI-proposed (fixed) + own scenarios. T1 set."""
import sqlite3

import pytest

# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------

def create_issue(client, **overrides):
    payload = {"title": "Test issue", "description": "Test description"}
    payload.update(overrides)
    r = client.post("/issues", json=payload)
    assert r.status_code == 201, r.text
    return r.json()


# ---------------------------------------------------------
# GET /issues/{id}/comments
# ---------------------------------------------------------

def test_get_comments_returns_empty_list(client):
    """AC-COM-01: existing issue without comments -> 200 []."""
    issue = create_issue(client)
    r = client.get(f"/issues/{issue['id']}/comments")
    assert r.status_code == 200
    assert r.json() == []


def test_get_comments_sorted_by_created_at_then_id(client):
    """AC-COM-02: comments ordered by created_at ASC, id ASC.
    FIXED: AI omitted author_id -> 422; added author_id=1."""
    issue = create_issue(client)
    iid = issue["id"]
    texts = ["First comment", "Second comment", "Third comment"]
    for text in texts:
        r = client.post(
            f"/issues/{iid}/comments",
            json={"author_id": 1, "text": text},
        )
        assert r.status_code == 201, r.text

    r = client.get(f"/issues/{iid}/comments")
    assert r.status_code == 200
    comments = r.json()
    assert [c["text"] for c in comments] == texts
    keys = [(c["created_at"], c["id"]) for c in comments]
    assert keys == sorted(keys)


# ---------------------------------------------------------
# POST /issues/{id}/comments
# ---------------------------------------------------------

def test_create_comment_text_over_1000_returns_422(client):
    """AC-COM-03: comment text > 1000 -> 422, nothing created.
    FIXED: AI omitted author_id -> would be 422 for wrong reason."""
    issue = create_issue(client)
    r = client.post(
        f"/issues/{issue['id']}/comments",
        json={"author_id": 1, "text": "a" * 1001},
    )
    assert r.status_code == 422
    lst = client.get(f"/issues/{issue['id']}/comments")
    assert lst.status_code == 200
    assert lst.json() == []


# ---------------------------------------------------------
# POST /issues
# ---------------------------------------------------------

def test_create_issue_description_over_2000_returns_422(client):
    """AC-ISS-01: description > 2000 -> 422."""
    r = client.post(
        "/issues",
        json={"title": "Valid title", "description": "a" * 2001},
    )
    assert r.status_code == 422


def test_create_issue_invalid_priority_returns_422(client):
    """AC-ISS-02: priority not in {low, medium, high} -> 422."""
    r = client.post(
        "/issues",
        json={"title": "Valid title", "priority": "urgent"},
    )
    assert r.status_code == 422


def test_create_issue_invalid_assignee_returns_422(client):
    """AC-ISS-03: assignee_id not in {1, 2, null} -> 422."""
    r = client.post(
        "/issues",
        json={"title": "Valid title", "assignee_id": 999},
    )
    assert r.status_code == 422


# ---------------------------------------------------------
# PATCH /issues/{id}
# ---------------------------------------------------------

def test_update_issue_title_over_120_returns_422(client):
    """AC-ISS-04: title > 120 -> 422, title unchanged."""
    issue = create_issue(client)
    r = client.patch(f"/issues/{issue['id']}", json={"title": "a" * 121})
    assert r.status_code == 422
    got = client.get(f"/issues/{issue['id']}")
    assert got.status_code == 200
    assert got.json()["title"] == issue["title"]


# ---------------------------------------------------------
# PATCH /issues/{id}/status
# ---------------------------------------------------------

def test_update_status_unknown_value_returns_422(client):
    """AC-STS-01: unknown status -> 422, status unchanged."""
    issue = create_issue(client)
    r = client.patch(
        f"/issues/{issue['id']}/status", json={"status": "UNKNOWN"}
    )
    assert r.status_code == 422
    got = client.get(f"/issues/{issue['id']}")
    assert got.json()["status"] == "OPEN"


def test_transition_open_to_closed_returns_200(client):
    """AC-STS-02: OPEN -> CLOSED directly allowed."""
    issue = create_issue(client)
    r = client.patch(
        f"/issues/{issue['id']}/status", json={"status": "CLOSED"}
    )
    assert r.status_code == 200
    got = client.get(f"/issues/{issue['id']}")
    assert got.json()["status"] == "CLOSED"


def test_transition_in_progress_to_open_returns_409(client):
    """AC-STS-03: IN_PROGRESS -> OPEN forbidden, status unchanged."""
    issue = create_issue(client)
    iid = issue["id"]
    assert client.patch(
        f"/issues/{iid}/status", json={"status": "IN_PROGRESS"}
    ).status_code == 200
    r = client.patch(f"/issues/{iid}/status", json={"status": "OPEN"})
    assert r.status_code == 409
    got = client.get(f"/issues/{iid}")
    assert got.json()["status"] == "IN_PROGRESS"


# ---------------------------------------------------------
# GET /issues
# ---------------------------------------------------------

def test_get_issues_sorted_by_created_at_then_id(client):
    """AC-ISS-05: issues ordered by created_at ASC, id ASC."""
    titles = ["First issue", "Second issue", "Third issue"]
    created = [create_issue(client, title=t) for t in titles]
    r = client.get("/issues")
    assert r.status_code == 200
    issues = r.json()
    expected_ids = [i["id"] for i in created]
    returned_ids = [i["id"] for i in issues if i["id"] in expected_ids]
    assert returned_ids == expected_ids
    mine = [i for i in issues if i["id"] in expected_ids]
    keys = [(i["created_at"], i["id"]) for i in mine]
    assert keys == sorted(keys)


# ---------------------------------------------------------
# FK ON DELETE RESTRICT (FIXED: own TestClient + tmp_path)
# ---------------------------------------------------------

def test_comment_issue_foreign_key_on_delete_restrict(tmp_path):
    """AC-DB-01: comments.issue_id FK ON DELETE RESTRICT.
    FIXED: AI used client.app.state.db_path which does not exist;
    rewrote with own TestClient on tmp_path (no conftest change)."""
    from fastapi.testclient import TestClient

    from app.main import create_app

    db = str(tmp_path / "fk.db")
    app = create_app(db)
    with TestClient(app) as c:
        iid = c.post("/issues", json={"title": "FK test"}).json()["id"]
        r = c.post(
            f"/issues/{iid}/comments",
            json={"author_id": 1, "text": "Comment prevents deletion"},
        )
        assert r.status_code == 201, r.text

    conn = sqlite3.connect(db)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM issues WHERE id = ?", (iid,))
            conn.commit()
        conn.rollback()
        row = conn.execute(
            "SELECT id FROM issues WHERE id = ?", (iid,)
        ).fetchone()
        assert row is not None
    finally:
        conn.close()


# ---------------------------------------------------------
# OWN SCENARIOS (not from AI)
# ---------------------------------------------------------

def test_title_preserves_apostrophe(client):
    """AC-OWN-01: title with apostrophe stored and read exactly.
    Needed to catch M3 (SQL string-building mutation)."""
    r = client.post("/issues", json={"title": "O'Brien"})
    assert r.status_code == 201
    iid = r.json()["id"]
    got = client.get(f"/issues/{iid}")
    assert got.status_code == 200
    assert got.json()["title"] == "O'Brien"


def test_patch_atomic_with_assignee(client):
    """AC-OWN-02: valid title + invalid assignee -> 422, title unchanged.
    Needed to catch M2 (partial PATCH mutation)."""
    iid = client.post("/issues", json={"title": "Atomic"}).json()["id"]
    r = client.patch(
        f"/issues/{iid}",
        json={"title": "Changed", "assignee_id": 999},
    )
    assert r.status_code == 422
    got = client.get(f"/issues/{iid}")
    assert got.json()["title"] == "Atomic"
# ---------------------------------------------------------
# OWN SCENARIO: all 9 status pairs (explicit 9/9)
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "from_status,to_status,expected",
    [
        ("OPEN", "OPEN", 200),
        ("OPEN", "IN_PROGRESS", 200),
        ("OPEN", "CLOSED", 200),
        ("IN_PROGRESS", "OPEN", 409),
        ("IN_PROGRESS", "IN_PROGRESS", 200),
        ("IN_PROGRESS", "CLOSED", 200),
        ("CLOSED", "OPEN", 409),
        ("CLOSED", "IN_PROGRESS", 409),
        ("CLOSED", "CLOSED", 200),
    ],
)
def test_status_matrix_all_nine_pairs(client, from_status, to_status, expected):
    """AC: status transition matrix 3x3 — all 9 pairs covered explicitly."""
    iid = client.post("/issues", json={"title": "Matrix"}).json()["id"]
    if from_status != "OPEN":
        # OPEN -> IN_PROGRESS -> CLOSED is allowed; OPEN -> CLOSED direct allowed
        r = client.patch(
            f"/issues/{iid}/status", json={"status": from_status}
        )
        assert r.status_code == 200
    r = client.patch(
        f"/issues/{iid}/status", json={"status": to_status}
    )
    assert r.status_code == expected
    # status after must match expectation
    got = client.get(f"/issues/{iid}").json()["status"]
    if expected == 200:
        assert got == to_status
    else:
        assert got == from_status
