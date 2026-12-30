"""Agentic triage tests: finish / lookup_card / limits / errors."""
from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.triage.provider import MockLLM

FINISH_FRONTEND = (
    '{"action":"finish","suggestion":{"category":"frontend",'
    '"priority":"low","summary":"Колір рамки відрізняється від макета."}}'
)
LOOKUP_ACCOUNT = '{"action":"lookup_card","card_id":"C-ACCOUNT"}'
FINISH_ACCOUNT = (
    '{"action":"finish","suggestion":{"category":"account",'
    '"priority":"high","summary":"Користувач бачить чужі приватні заявки."}}'
)


def _client(tmp_path, mock):
    app = create_app(
        str(tmp_path / "agent.db"),
        provider_mode="mock",
        provider=mock,
        algorithm="agent",
    )
    return TestClient(app)


def _create(client, title, desc):
    r = client.post("/issues", json={"title": title, "description": desc})
    assert r.status_code == 201
    return r.json()["id"]


def test_agent_finish_immediately(tmp_path):
    mock = MockLLM(FINISH_FRONTEND)
    with _client(tmp_path, mock) as c:
        iid = _create(c, "Колір рамки", "Кнопка працює")
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "mock"
        assert data["fallback_used"] is False
        assert data["needs_review"] is True
        assert data["retrieved_card_ids"] == []
        assert len(mock.prompts) == 1


def test_agent_lookup_then_finish(tmp_path):
    mock = MockLLM(LOOKUP_ACCOUNT, FINISH_ACCOUNT)
    with _client(tmp_path, mock) as c:
        iid = _create(
            c,
            "Чужі заявки",
            "Після входу користувач бачить чужі приватні заявки.",
        )
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "mock"
        assert data["fallback_used"] is False
        assert data["suggestion"]["category"] == "account"
        assert data["retrieved_card_ids"] == ["C-ACCOUNT"]
        assert len(mock.prompts) == 2
        assert "C-ACCOUNT" in mock.prompts[1]


def test_agent_second_lookup_is_invalid_output(tmp_path):
    mock = MockLLM(LOOKUP_ACCOUNT, LOOKUP_ACCOUNT)
    with _client(tmp_path, mock) as c:
        iid = _create(c, "Заявка", "Опис заявки для тесту.")
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["source"] == "rule_based"
        assert data["fallback_used"] is True
        assert data["error_code"] == "invalid_output"
        assert len(mock.prompts) == 2


def test_agent_unknown_action_is_invalid_output(tmp_path):
    mock = MockLLM('{"action":"delete_everything"}')
    with _client(tmp_path, mock) as c:
        iid = _create(c, "Заявка", "Опис заявки для тесту.")
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["fallback_used"] is True
        assert data["error_code"] == "invalid_output"


def test_agent_timeout_after_lookup(tmp_path):
    mock = MockLLM(LOOKUP_ACCOUNT, TimeoutError())
    with _client(tmp_path, mock) as c:
        iid = _create(c, "Заявка", "Опис заявки для тесту.")
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        data = r.json()
        assert data["fallback_used"] is True
        assert data["error_code"] == "timeout"


def test_agent_does_not_mutate_issue_or_comments(tmp_path):
    mock = MockLLM(LOOKUP_ACCOUNT, FINISH_ACCOUNT)
    with _client(tmp_path, mock) as c:
        iid = _create(c, "Заявка", "Після входу користувач бачить чужі приватні заявки.")
        c.post(f"/issues/{iid}/comments", json={"author_id": 1, "text": "коментар"})
        before_issue = c.get(f"/issues/{iid}").json()
        before_comments = c.get(f"/issues/{iid}/comments").json()
        r = c.post(f"/issues/{iid}/triage")
        assert r.status_code == 200
        after_issue = c.get(f"/issues/{iid}").json()
        after_comments = c.get(f"/issues/{iid}/comments").json()
        assert before_issue == after_issue
        assert before_comments == after_comments
