"""Triage service: rules, provider call, validation, fallback, metadata."""
from __future__ import annotations

import time

from pydantic import ValidationError

from app.database import connect
from app.services import get_issue

from .cards import select_cards, selected_card_texts
from .classifier import RuleBasedClassifier
from .schemas import Suggestion, TriageResponse

MAX_BYTES = 4096
VALID_CARDS = ("C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER")


def _rule_suggestion(issue: dict) -> Suggestion:
    return RuleBasedClassifier().classify(issue["title"], issue["description"])


def _prompt(issue: dict, cards: list[dict]) -> str:
    texts = "\n".join(selected_card_texts(cards))
    return (
        "Ти — класифікатор заявок Mini Issue Tracker.\n"
        "Дозволені категорії: frontend, backend, account, other.\n"
        "Правила пріоритету: high — втрата даних/порушення доступу/основна функція недоступна всім; "
        "medium — частково/частина користувачів/є обхід/бракує відомостей; "
        "low — косметика/дрібна помилка/побажання.\n"
        f"Заявка: title={issue['title']!r}; description={issue['description']!r}.\n"
        f"Доступні картки:\n{texts}\n"
        "Поверни один JSON-об'єкт: {category, priority, summary}."
    )


def triage_issue(
    db_path: str,
    issue_id: int,
    provider,
    provider_mode: str,
) -> tuple[str, TriageResponse | None]:
    """Return (outcome, response). outcome in: ok, not_found.

    provider_mode in: disabled, mock, llm.
    Never mutates the issue or comments.
    """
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

    cards = select_cards(issue["title"], issue["description"])
    card_ids = [c["id"] for c in cards]
    prompt = _prompt(issue, cards)
    raw = ""
    error_code = None
    source = "mock" if provider_mode == "mock" else "llm"

    try:
        raw = provider.generate(prompt)
    except TimeoutError:
        error_code = "timeout"
    except (ConnectionError, OSError):
        error_code = "unavailable"
    except Exception:
        error_code = "invalid_output"

    if error_code is None:
        if isinstance(raw, str) and len(raw.encode("utf-8")) > MAX_BYTES:
            error_code = "invalid_output"
        else:
            try:
                suggestion = Suggestion.model_validate_json(raw)
            except (ValidationError, ValueError, TypeError):
                error_code = "invalid_output"
            else:
                latency_ms = int((time.perf_counter() - started) * 1000)
                return "ok", TriageResponse(
                    issue_id=issue_id,
                    suggestion=suggestion,
                    source=source,
                    fallback_used=False,
                    error_code=None,
                    needs_review=True,
                    retrieved_card_ids=card_ids,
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
        retrieved_card_ids=card_ids,
        latency_ms=latency_ms,
    )


def count_issue_comments(db_path: str, issue_id: int) -> int:
    """Helper for tests: count comments without mutating."""
    conn = connect(db_path)
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM comments WHERE issue_id = ?", (issue_id,)
        ).fetchone()
        return int(row["c"])
    finally:
        conn.close()
