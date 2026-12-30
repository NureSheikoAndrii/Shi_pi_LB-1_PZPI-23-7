"""Service-level tests for triage: modes, fallback, immutability."""
from __future__ import annotations

from app.database import init_db
from app.services import add_comment, create_issue, get_issue, list_comments
from app.triage.provider import MockLLM
from app.triage.service import triage_issue

VALID_JSON = (
    '{"category":"frontend","priority":"low",'
    '"summary":"Колір рамки відрізняється від макета."}'
)


def _setup(tmp_path):
    db = str(tmp_path / "t.db")
    init_db(db)
    issue = create_issue(db, {"title": "Колір рамки", "description": "Кнопка працює"})
    add_comment(db, issue["id"], 1, "перевіряю")
    return db, issue["id"]


def test_disabled_returns_rules_without_provider_call(tmp_path):
    db, iid = _setup(tmp_path)
    mock = MockLLM()
    outcome, resp = triage_issue(db, iid, mock, "disabled")
    assert outcome == "ok"
    assert resp.source == "rule_based"
    assert resp.fallback_used is True
    assert resp.error_code == "disabled"
    assert mock.calls == 0
    assert resp.retrieved_card_ids == []


def test_mock_valid_returns_mock_source(tmp_path):
    db, iid = _setup(tmp_path)
    mock = MockLLM(VALID_JSON)
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert outcome == "ok"
    assert resp.source == "mock"
    assert resp.fallback_used is False
    assert resp.error_code is None
    assert resp.suggestion.category == "frontend"
    assert resp.suggestion.priority == "low"
    assert mock.calls == 1
    assert resp.retrieved_card_ids


def test_mock_timeout_falls_back(tmp_path):
    db, iid = _setup(tmp_path)
    mock = MockLLM(TimeoutError())
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert outcome == "ok"
    assert resp.source == "rule_based"
    assert resp.fallback_used is True
    assert resp.error_code == "timeout"
    assert mock.calls == 1


def test_mock_invalid_json_falls_back(tmp_path):
    db, iid = _setup(tmp_path)
    mock = MockLLM("{")
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert resp.fallback_used is True
    assert resp.error_code == "invalid_output"


def test_mock_invalid_schema_falls_back(tmp_path):
    db, iid = _setup(tmp_path)
    bad = '{"category":"unknown","priority":"low","summary":"x"}'
    mock = MockLLM(bad)
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert resp.fallback_used is True
    assert resp.error_code == "invalid_output"


def test_mock_extra_field_falls_back(tmp_path):
    db, iid = _setup(tmp_path)
    bad = '{"category":"frontend","priority":"low","summary":"x","execute":"delete"}'
    mock = MockLLM(bad)
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert resp.fallback_used is True
    assert resp.error_code == "invalid_output"


def test_mock_oversized_response_falls_back(tmp_path):
    db, iid = _setup(tmp_path)
    huge = "{" + " " * 5000 + "}"
    mock = MockLLM(huge)
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert resp.fallback_used is True
    assert resp.error_code == "invalid_output"


def test_mock_connection_error_falls_back_unavailable(tmp_path):
    db, iid = _setup(tmp_path)
    mock = MockLLM(ConnectionError("down"))
    outcome, resp = triage_issue(db, iid, mock, "mock")
    assert resp.fallback_used is True
    assert resp.error_code == "unavailable"


def test_unknown_issue_returns_not_found(tmp_path):
    db, _ = _setup(tmp_path)
    mock = MockLLM()
    outcome, resp = triage_issue(db, 99999, mock, "mock")
    assert outcome == "not_found"
    assert resp is None
    assert mock.calls == 0


def test_triage_does_not_mutate_issue_or_comments(tmp_path):
    db, iid = _setup(tmp_path)
    before_issue = get_issue(db, iid)
    before_comments = list_comments(db, iid)[1]
    mock = MockLLM(VALID_JSON)
    triage_issue(db, iid, mock, "mock")
    after_issue = get_issue(db, iid)
    after_comments = list_comments(db, iid)[1]
    assert before_issue == after_issue
    assert before_comments == after_comments
