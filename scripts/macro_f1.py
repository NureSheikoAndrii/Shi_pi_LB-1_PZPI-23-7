"""Compute macro-F1 for categories from reports/lr4/eval-rules.json."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "lr4" / "eval-rules.json"
OUT = ROOT / "reports" / "lr4" / "macro-f1.md"


def main() -> int:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    results = data["results"]
    cats = ["frontend", "backend", "account", "other"]
    lines = [
        "# Macro-F1 (categories) — rules-run2",
        "",
        "| category | TP | FP | FN | F1 |",
        "|---|---|---|---|---|",
    ]
    f1s = []
    for c in cats:
        tp = sum(1 for r in results if r["final_category"] == c and r["expected_category"] == c)
        fp = sum(1 for r in results if r["final_category"] == c and r["expected_category"] != c)
        fn = sum(1 for r in results if r["final_category"] != c and r["expected_category"] == c)
        denom = 2 * tp + fp + fn
        f1 = (2 * tp / denom) if denom else 0.0
        f1s.append(f1)
        lines.append(f"| {c} | {tp} | {fp} | {fn} | {f1:.2f} |")
    macro = sum(f1s) / len(f1s)
    lines += ["", f"**macro-F1 = {macro:.2f}**", "", "Нульовий знаменник → F1 = 0.0."]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"macro-F1 = {macro:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
