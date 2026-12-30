"""Service wrapper for agentic triage (provider chooses finish/lookup_card)."""
from __future__ import annotations

import time

from app.services import get_issue

from .agent import AgentError, build_first_prompt, card_texts, run_agent
from .classifier import RuleBasedClassifier
from .schemas import Suggestion, TriageResponse

MAX_BYTES = 4096


def _rule_suggestion(issue: dict) -> Suggestion:
    return RuleBasedClassifier().classify(issue["title"], issue["description"])


def triage_agent(
    db_path: str,
    issue_id: int,
    provider,
    provider_mode: str,
) -> tuple[str, TriageResponse | None]:
    """Agentic triage. Returns (outcome, response). outcome in: ok, not_found."""
    started = time.perf_counter()
    issue = get_issue(db_path, issue_id)
    if issue is None:
        return "not_found", None

    if provider_mode == "disabled":
        suggestion = _rule_suggestion(issue)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return "ok", TriageResponse(
            issue_id=issue_id,
            suggestion=suggestion,
            source="rule_based",
            fallback_used=True,
            error_code="disabled",
            needs_review=True,
            retrieved_card_ids=[],
            latency_ms=latency_ms,
        )

    source = "mock" if provider_mode == "mock" else "llm"
    texts = card_texts()
    actions: list[str] = []
    retrieved: list[str] = []

    def ask(prompt: str, schema, card_id: str | None = None) -> str:
        raw = provider.generate(prompt)
        if isinstance(raw, str) and len(raw.encode("utf-8")) > MAX_BYTES:
            raise AgentError("invalid_output")
        if card_id is not None:
            retrieved.append(card_id)
        return raw

    first_prompt = build_first_prompt(issue)
    error_code = None
    try:
        suggestion = run_agent(first_prompt, texts, ask, actions)
    except TimeoutError:
        error_code = "timeout"
    except (ConnectionError, OSError):
        error_code = "unavailable"
    except AgentError as exc:
        error_code = str(exc) or "invalid_output"
    except Exception:
        error_code = "invalid_output"

    if error_code is None:
        latency_ms = int((time.perf_counter() - started) * 1000)
        return "ok", TriageResponse(
            issue_id=issue_id,
            suggestion=suggestion,
            source=source,
            fallback_used=False,
            error_code=None,
            needs_review=True,
            retrieved_card_ids=retrieved,
            latency_ms=latency_ms,
        )

    suggestion = _rule_suggestion(issue)
    latency_ms = int((time.perf_counter() - started) * 1000)
    return "ok", TriageResponse(
        issue_id=issue_id,
        suggestion=suggestion,
        source="rule_based",
        fallback_used=True,
        error_code=error_code,
        needs_review=True,
        retrieved_card_ids=retrieved,
        latency_ms=latency_ms,
    )
