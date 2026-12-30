"""Unit tests for the rule-based triage classifier (D01-D04)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.triage.classifier import RuleBasedClassifier
from app.triage.schemas import Suggestion

DEV_PATH = Path(__file__).resolve().parents[1] / "data" / "triage-dev.jsonl"


def _load_dev() -> list[dict]:
    with open(DEV_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


@pytest.mark.parametrize("row", _load_dev(), ids=lambda r: r["id"])
def test_rule_classifier_on_dev(row):
    s = RuleBasedClassifier().classify(row["title"], row["description"])
    assert s.category == row["expected_category"]
    assert s.priority == row["expected_priority"]
    assert 1 <= len(s.summary) <= 160


def test_summary_strips_and_truncates():
    long_desc = "  " + ("а" * 200) + "  "
    s = RuleBasedClassifier().classify("Заявка", long_desc)
    assert len(s.summary) <= 160
    assert s.summary.endswith("...")


def test_suggestion_rejects_unknown_category():
    with pytest.raises(ValidationError):
        Suggestion(category="unknown", priority="low", summary="x")


def test_suggestion_rejects_empty_summary():
    with pytest.raises(ValidationError):
        Suggestion(category="other", priority="low", summary="   ")


def test_suggestion_rejects_extra_field():
    with pytest.raises(ValidationError):
        Suggestion(category="other", priority="low", summary="x", extra=1)
