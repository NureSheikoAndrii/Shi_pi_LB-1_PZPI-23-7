# AI log — fix M1 (tracker-slice v1, slice B)

Mode: chat (separate conversation)
Skill: tracker-slice v1, slice B
Allowed files: app/services.py (implementation only)

## Request
- Failing test: tests/test_issues.py::test_closed_cannot_reopen
  (expected 409, got 200; status after GET = OPEN)
- Hypothesis: _ALLOWED["CLOSED"] = {"OPEN", "IN_PROGRESS"} (mutation M1)
- Asked: minimal fix in app/services.py only

## AI response
Suggested:
    "CLOSED": {"CLOSED"},

AI did not see change_status() code; it did not know that same-state
(CLOSED -> CLOSED) is handled by a separate branch before _ALLOWED check.
AI could not run pytest/ruff (no repo access) — reported NOT RUN.

## Student decision
REJECTED AI's {"CLOSED"} — semantically wrong: _ALLOWED describes
transitions between DIFFERENT states. Same-state returns 200 earlier via
`if new_status == current: return "ok", dict(row)`.
Applied correct fix: "CLOSED": set() (as in lab02).

## Verification
- pytest -q: 37 passed (see fix-m1-pass.txt)
- ruff check: All checks passed! (see fix-m1-ruff.txt)
- control check: 409, status CLOSED (see fix-m1-verify.txt)
