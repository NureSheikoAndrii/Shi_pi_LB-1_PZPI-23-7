"""API tests for POST /issues/{id}/triage."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.triage.provider import MockLLM

VALID_JSON = (
    '{"category":"frontend","priority":"low",'
    '"summary":"Колір рамки відрізняється від макета."}'
)


def _client(tmp_path, provider_mode="disabled", provider=None):
    app = create_app(str(tmp_path / "api.db"), provider_mode=provider_mode, provider=provider)
    return TestClient(app)


def _create_issue(client, title="Колір рамки", desc="Кнопка працює"):
    r = client.post("/issues", json={"title": title, "description": desc})
    assert r.status_code == 201
    return r.json()["id"]


def test_triage_404_on_unknown_issue(tmp_path):
    with _client(tmp_path) as c:
        r = c.post("/issues/99999/triage")
        assert r.status_code == 404


def test_triage_disabled_returns_rules(tmp_path):
    with _client(tmp_path, provider_mode="disabled") as c:
        iid = _create_issue(c)
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["issue_id"] == iid
        assert data["source"] == "rule_based"
        assert data["fallback_used"] is True
        assert data["error_code"] == "disabled"
        assert data["needs_review"] is True
        assert data["retrieved_card_ids"] == []
        assert 0 <= len(data["suggestion"]["summary"]) <= 160


def test_triage_mock_valid(tmp_path):
    mock = MockLLM(VALID_JSON)
    with _client(tmp_path, provider_mode="mock", provider=mock) as c:
        iid = _create_issue(c)
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "mock"
        assert data["fallback_used"] is False
        assert data["error_code"] is None
        assert data["needs_review"] is True
        assert mock.calls == 1
        assert data["suggestion"]["category"] == "frontend"


def test_triage_mock_timeout_fallback(tmp_path):
    mock = MockLLM(TimeoutError())
    with _client(tmp_path, provider_mode="mock", provider=mock) as c:
        iid = _create_issue(c)
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "rule_based"
        assert data["fallback_used"] is True
        assert data["error_code"] == "timeout"


def test_triage_does_not_change_issue_or_comments(tmp_path):
    with _client(tmp_path, provider_mode="disabled") as c:
        iid = _create_issue(c)
        c.post(f"/issues/{iid}/comments", json={"author_id": 1, "text": "коментар"})
        before_issue = c.get(f"/issues/{iid}").json()
        before_comments = c.get(f"/issues/{iid}/comments").json()
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        after_issue = c.get(f"/issues/{iid}").json()
        after_comments = c.get(f"/issues/{iid}/comments").json()
        assert before_issue == after_issue
        assert before_comments == after_comments
