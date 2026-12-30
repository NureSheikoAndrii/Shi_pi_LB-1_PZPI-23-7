"""Evaluate rule-based classifier and card retrieval on 20 TRI issues.

Usage: python scripts/evaluate_triage.py [--run-id RUN_ID]
       python -m scripts.evaluate_triage [--run-id RUN_ID]
Writes reports/lr4/eval-rules.json and eval-rules.md.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.triage.cards import select_cards  # noqa: E402
from app.triage.classifier import RuleBasedClassifier  # noqa: E402

TEST_PATH = ROOT / "data" / "triage-test.jsonl"
OUT_DIR = ROOT / "reports" / "lr4"


def load_rows() -> list[dict]:
    with open(TEST_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main(run_id: str) -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows = load_rows()
    clf = RuleBasedClassifier()
    results = []
    cat_ok = prio_ok = both_ok = hit2 = 0
    latencies = []

    for row in rows:
        started = time.perf_counter()
        sug = clf.classify(row["title"], row["description"])
        cards = select_cards(row["title"], row["description"])
        latency_ms = int((time.perf_counter() - started) * 1000)
        latencies.append(latency_ms)
        selected_ids = [c["id"] for c in cards]
        expected_card_id = {
            "account": "C-ACCOUNT",
            "backend": "C-BACKEND",
            "frontend": "C-FRONTEND",
            "other": "C-OTHER",
        }[row["expected_category"]]
        is_hit2 = expected_card_id in selected_ids
        if is_hit2:
            hit2 += 1
        c_ok = sug.category == row["expected_category"]
        p_ok = sug.priority == row["expected_priority"]
        if c_ok:
            cat_ok += 1
        if p_ok:
            prio_ok += 1
        if c_ok and p_ok:
            both_ok += 1
        results.append({
            "id": row["id"],
            "run_id": run_id,
            "expected_category": row["expected_category"],
            "expected_priority": row["expected_priority"],
            "final_category": sug.category,
            "final_priority": sug.priority,
            "summary": sug.summary,
            "source": "rule_based",
            "raw_valid": "N/A",
            "fallback_used": True,
            "error_code": "disabled",
            "provider_calls": 0,
            "latency_ms": latency_ms,
            "selected_card_ids": selected_ids,
            "retrieved_card_ids": [],
            "hit_at_2": is_hit2,
        })

    n = len(rows)
    summary = {
        "run_id": run_id,
        "n": n,
        "accuracy_category": cat_ok / n,
        "accuracy_priority": prio_ok / n,
        "accuracy_both": both_ok / n,
        "hit_at_2": hit2 / n,
        "valid_raw_fraction": "N/A",
        "fallback_fraction": 1.0,
        "latency_ms": {
            "median": statistics.median(latencies),
            "max": max(latencies),
            "n": len(latencies),
        },
    }
    (OUT_DIR / "eval-rules.json").write_text(
        json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    lines = [
        f"# Evaluation (rules) — run_id={run_id}",
        "",
        f"- n = {n}",
        f"- accuracy_category = {summary['accuracy_category']:.2f} ({cat_ok}/{n})",
        f"- accuracy_priority = {summary['accuracy_priority']:.2f} ({prio_ok}/{n})",
        f"- accuracy_both = {summary['accuracy_both']:.2f} ({both_ok}/{n})",
        f"- Hit@2 = {summary['hit_at_2']:.2f} ({hit2}/{n})",
        "- valid_raw_fraction = N/A (rules, no provider)",
        "- fallback_fraction = 1.00",
        f"- latency_ms median = {summary['latency_ms']['median']}, max = {summary['latency_ms']['max']}",
        "",
        "## Per-issue",
        "",
        "| id | expected | got | hit@2 | selected |",
        "|---|---|---|---|---|",
    ]
    for r in results:
        lines.append(
            f"| {r['id']} | {r['expected_category']}/{r['expected_priority']} | "
            f"{r['final_category']}/{r['final_priority']} | "
            f"{'yes' if r['hit_at_2'] else 'no'} | {','.join(r['selected_card_ids'])} |"
        )
    (OUT_DIR / "eval-rules.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="rules-run1")
    args = parser.parse_args()
    raise SystemExit(main(args.run_id))
