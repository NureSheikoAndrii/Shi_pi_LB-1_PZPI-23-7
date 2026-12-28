# M2 — partial PATCH (title saved before assignee validation)

## Symptom
PATCH /issues/{id} with body {"title": "Changed", "assignee_id": 999}
returns 422 (expected), but the title is already changed to "Changed"
in the database. Atomicity violated: valid field saved despite invalid field.

## AC (from lab01 spec)
PATCH rules: "Коректна + некоректна зміна → 422, атомарно"
(valid + invalid in one body -> 422, nothing saved).

## Fields before PATCH
GET /issues/{id} before:
  title = "Atomic"
  assignee_id = null

## Request
PATCH /issues/{id}
  {"title": "Changed", "assignee_id": 999}

## Response
HTTP 422 (invalid_assignee)

## Fields after GET (on M2)
GET /issues/{id} after:
  title = "Changed"      <-- WRONG: should stay "Atomic"
  assignee_id = null

## Root cause
In app/services.py patch_issue (M2 mutation), title is written and
committed BEFORE the assignee_id existence check:

    if "title" in changes:
        conn.execute("UPDATE issues SET title = ? WHERE id = ?", ...)
        conn.commit()
    if "assignee_id" in changes and changes["assignee_id"] is not None:
        if not _user_exists(conn, changes["assignee_id"]):
            return "invalid_assignee", None   # title already committed

## Why T0 did not detect
T0's test_patch_atomic uses {"title": "Changed", "priority": "bogus"}.
Pydantic rejects priority="bogus" BEFORE the service is called, so
patch_issue never runs and nothing is written. No T0 test sends a valid
title + invalid assignee_id in one PATCH.

## Why T1 detects
T1's test_patch_atomic_with_assignee sends
{"title": "Changed", "assignee_id": 999}; Pydantic accepts both
(assignee_id is Optional[int], 999 is int), service runs, title is
committed, then assignee check returns invalid_assignee -> 422.
The test asserts title unchanged -> fails on M2.

## How to guarantee atomicity (explanation)
Validate ALL fields BEFORE any UPDATE, then perform a single UPDATE
with all changed fields and a single commit. In the current R0' code
this is already the case: assignee_id is validated with _user_exists
before the UPDATE, and Pydantic validates shape before the service.
The M2 mutation broke this by moving the title UPDATE before validation.

Alternative: wrap the whole patch in a single transaction and roll back
on validation failure (conn.rollback() before returning 422).

## Status
Detected by T1, explained, NOT fixed (per methodical guidelines:
"Для M2 достатньо виявити частковий запис і пояснити, як гарантувати
атомарність операції").
