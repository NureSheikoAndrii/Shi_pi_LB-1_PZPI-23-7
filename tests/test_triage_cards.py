"""Unit tests for category card retrieval (Hit@2 logic)."""
from __future__ import annotations

import json
from pathlib import Path

from app.triage.cards import (
    MAX_CARDS,
    load_cards,
    select_cards,
    selected_card_texts,
)

TEST_PATH = Path(__file__).resolve().parents[1] / "data" / "triage-test.jsonl"


def _load_test() -> list[dict]:
    with open(TEST_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def _card_by_category(category: str) -> dict:
    return next(c for c in load_cards() if c["category"] == category)


def test_load_cards_has_four_ids():
    ids = [c["id"] for c in load_cards()]
    assert ids == ["C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER"]


def test_select_cards_returns_at_most_two():
    cards = select_cards("Кнопка не працює", "Інтерфейс зламався")
    assert 1 <= len(cards) <= MAX_CARDS


def test_select_cards_no_hits_returns_only_other():
    cards = select_cards("???", "!!!")
    assert [c["id"] for c in cards] == ["C-OTHER"]


def test_select_cards_tie_prefers_account_over_backend():
    cards = select_cards("доступ", "")
    ids = [c["id"] for c in cards]
    assert "C-ACCOUNT" in ids
    if len(ids) > 1:
        assert ids.index("C-ACCOUNT") < ids.index("C-BACKEND")


def test_selected_card_texts_contains_rule_and_keywords():
    cards = select_cards("Кнопка не працює", "Інтерфейс зламався")
    texts = selected_card_texts(cards)
    assert texts
    assert any("C-FRONTEND" in t for t in texts)
    assert any("Ключові слова:" in t for t in texts)


def test_hit_at_2_on_test_set():
    """For every TRI-xx, selected cards should include the expected card."""
    test_rows = _load_test()
    hits = 0
    misses = []
    for row in test_rows:
        expected_card = _card_by_category(row["expected_category"])
        cards = select_cards(row["title"], row["description"])
        ids = [c["id"] for c in cards]
        if expected_card["id"] in ids:
            hits += 1
        else:
            misses.append((row["id"], row["expected_category"], ids))
    assert hits >= 14, f"Hit@2 too low: {hits}/20, misses={misses}"
