"""Mock-provider run on 20 TRI issues: valid_raw_fraction, fallback_fraction.

Synthetic: MockLLM returns a schema-valid Suggestion for each issue (derived from
rule-based answer, but the raw text is validated as if from a provider).
Writes reports/lr4/eval-mock.json and eval-mock.md.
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

from app.database import init_db  # noqa: E402
from app.services import create_issue  # noqa: E402
from app.triage.classifier import RuleBasedClassifier  # noqa: E402
from app.triage.provider import MockLLM  # noqa: E402
from app.triage.service import triage_issue  # noqa: E402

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
    valid_raw = 0
    fallback = 0
    latencies = []

    for i, row in enumerate(rows):
        db = str(OUT_DIR / f"_mock_{i}.db")
        if Path(db).exists():
            Path(db).unlink()
        init_db(db)
        issue = create_issue(db, {"title": row["title"], "description": row["description"]})
        sug = clf.classify(row["title"], row["description"])
        raw = json.dumps(sug.model_dump(), ensure_ascii=False)
        mock = MockLLM(raw)
        started = time.perf_counter()
        outcome, resp = triage_issue(db, issue["id"], mock, "mock")
        latency_ms = int((time.perf_counter() - started) * 1000)
        latencies.append(latency_ms)
        if resp and resp.fallback_used is False and resp.error_code is None:
            valid_raw += 1
        if resp and resp.fallback_used:
            fallback += 1
        results.append({
            "id": row["id"],
            "run_id": run_id,
            "source": resp.source if resp else None,
            "fallback_used": resp.fallback_used if resp else None,
            "error_code": resp.error_code if resp else None,
            "provider_calls": mock.calls,
            "latency_ms": latency_ms,
        })

    n = len(rows)
    summary = {
        "run_id": run_id,
        "n": n,
        "note": "synthetic MockLLM (schema-valid responses); not a real LLM quality estimate",
        "valid_raw_fraction": valid_raw / n,
        "fallback_fraction": fallback / n,
        "latency_ms": {
            "median": statistics.median(latencies),
            "max": max(latencies),
            "n": len(latencies),
        },
    }
    (OUT_DIR / "eval-mock.json").write_text(
        json.dumps({"summary": summary, "results": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    lines = [
        f"# Evaluation (mock provider) — run_id={run_id}",
        "",
        "Synthetic: `MockLLM` returns a schema-valid `Suggestion` for each issue.",
        "",
        f"- n = {n}",
        f"- valid_raw_fraction = {summary['valid_raw_fraction']:.2f} ({valid_raw}/{n})",
        f"- fallback_fraction = {summary['fallback_fraction']:.2f} ({fallback}/{n})",
        f"- latency_ms median = {summary['latency_ms']['median']}, max = {summary['latency_ms']['max']}",
    ]
    (OUT_DIR / "eval-mock.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="mock-run1")
    args = parser.parse_args()
    raise SystemExit(main(args.run_id))
