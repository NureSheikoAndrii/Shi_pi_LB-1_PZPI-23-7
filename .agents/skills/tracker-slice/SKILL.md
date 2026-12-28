---
name: tracker-slice
description: Implements bounded vertical slices (A-D) of the Mini Issue Tracker
  (FastAPI + SQLite) strictly per docs/requirements.md and docs/api-contract.md.
  Use when asked to implement, fix, or test a slice A-D, a route from
  api-contract.md, or a transition from the status matrix. Do NOT use for
  README, environment setup, LR1 documents, or general Python/FastAPI questions.
---

# Tracker Slice Skill

## Procedure
1. Identify which slice (A/B/C/D) the task belongs to.
2. Read ONLY relevant sections of docs/ (link, do not copy).
3. List acceptance checks from criteria.
4. Produce a SHORT plan before editing.
5. Make a minimal change with tests in allowed files only.
6. Inspect own diff for dangerous operations.
7. Run: python -m pytest -q && python -m ruff check app tests --select E4,E7,E9,F,I
8. At most 2 self-fix attempts, then stop and report.
9. Final report: changed, passed, NOT done.

## Prohibitions
- Do NOT change docs/ or dependencies.
- Do NOT add features outside LR1 scope (no FR-08, auth, delete, pagination, frontend).
- Do NOT weaken tests.
- Do NOT nest new Pydantic models inside existing ones; all schema classes must be at module top level.
- Human decides whether to accept the change.
