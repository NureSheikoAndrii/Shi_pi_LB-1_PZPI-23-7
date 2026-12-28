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