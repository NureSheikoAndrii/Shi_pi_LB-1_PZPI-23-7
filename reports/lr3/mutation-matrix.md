# Mutation detection matrix

R0' = 6c0683b (base code, after assignee fix)
T0 = 23 tests (lab02)
T1 = 46 tests (lab03, T0 + test_lr3.py)

| Mutation | T0 detects? | T1 detects? | Evidence |
|---|---|---|---|
| M1 (allow reopen CLOSED) | YES (1 failed, 22 passed) | YES (1 failed, 45 passed) | test_closed_cannot_reopen: expected 409, got 200; GET status OPEN |
| M2 (partial PATCH writes title before assignee validation) | NO (23 passed) | YES (1 failed, 45 passed) | test_patch_atomic_with_assignee: 422, but title changed to "Changed" (expected "Atomic") |
| M3 (SQL f-string breaks apostrophe) | NO (23 passed) | YES (1 failed, 45 passed) | test_title_preserves_apostrophe: sqlite3.OperationalError near "Brien": syntax error |

Mutation score:
- T0: 1/3 = 33.3%
- T1: 3/3 = 100%

Notes:
- M1 detected by T0 because test_closed_cannot_reopen already existed in lab02 (T10).
- M2 not detected by T0: T0's test_patch_atomic uses priority="bogus", which Pydantic rejects before service; no T0 test sends valid title + invalid assignee_id in one PATCH.
- M3 not detected by T0: T0 has no test with apostrophe in title.
- T1 detects all three via test_closed_cannot_reopen (M1), test_patch_atomic_with_assignee (M2), test_title_preserves_apostrophe (M3).
