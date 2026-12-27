def test_users_seeded(client):
    r = client.get("/users")
    assert r.status_code == 200
    assert r.json() == [
        {"id": 1, "name": "Agent A"},
        {"id": 2, "name": "Agent B"},
    ]