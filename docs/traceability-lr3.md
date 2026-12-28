# Traceability — LR3 (AC → T1 tests)

## Status matrix (9/9)
| From \ To | OPEN | IN_PROGRESS | CLOSED |
|---|---|---|---|
| OPEN | test_status_matrix_all_nine_pairs[OPEN-OPEN] | [...OPEN-IN_PROGRESS] | [...OPEN-CLOSED] |
| IN_PROGRESS | [...IN_PROGRESS-OPEN] | [...IN_PROGRESS-IN_PROGRESS] | [...IN_PROGRESS-CLOSED] |
| CLOSED | [...CLOSED-OPEN] | [...CLOSED-IN_PROGRESS] | [...CLOSED-CLOSED] |

Also: test_status_transitions_allowed_and_same (T0), test_closed_cannot_reopen (T0),
test_transition_open_to_closed_returns_200 (T1), test_transition_in_progress_to_open_returns_409 (T1).

## PATCH rules
| AC | Test |
|---|---|
| partial PATCH, null forbidden for title/description/priority | test_patch_partial_and_null_rules (T0) |
| assignee_id: known/null/unknown | test_assignee_rules (T0) |
| empty body {} -> 422 | test_patch_invalid_bodies (T0) |
| unknown field -> 422 | test_patch_invalid_bodies (T0) |
| valid + invalid -> 422, atomic | test_patch_atomic (T0), test_patch_atomic_with_assignee (T1) |
| title > 120 -> 422 | test_update_issue_title_over_120_returns_422 (T1) |
| unknown assignee via PATCH -> 422 | test_assignee_rules (T0) |
| CLOSED -> 409 | test_closed_cannot_reopen (T0) |
| missing -> 404 | test_patch_unknown_issue_404 (T0) |

## POST /issues validation
| AC | Test |
|---|---|
| title trim + 3..120 | test_title_boundaries (T0) |
| description > 2000 -> 422 | test_create_issue_description_over_2000_returns_422 (T1) |
| invalid priority -> 422 | test_create_issue_invalid_priority_returns_422 (T1) |
| invalid assignee_id -> 422 | test_create_issue_invalid_assignee_returns_422 (T1) |
| defaults (OPEN, medium, "", null) | test_create_issue_defaults (T0) |
| apostrophe preserved | test_title_preserves_apostrophe (T1) |

## Comments
| AC | Test |
|---|---|
| GET comments empty -> 200 [] | test_get_comments_returns_empty_list (T1) |
| GET comments sorted created_at ASC, id ASC | test_get_comments_sorted_by_created_at_then_id (T1) |
| text > 1000 -> 422 | test_create_comment_text_over_1000_returns_422 (T1) |
| comment on CLOSED allowed | test_comment_unknown_issue_and_closed_allowed (T0) |
| unknown issue -> 404 | test_comment_unknown_issue_and_closed_allowed (T0) |

## Filters
| AC | Test |
|---|---|
| status exact, 0 -> [] | test_filter_by_status (T0) |
| priority exact, unknown -> 422 | test_filter_by_priority_and_unknown_value (T0) |
| AND intersection | test_filter_and_intersection (T0) |
| empty filter -> [] | test_empty_list_returns_empty_array (T0) |

## Sorting
| AC | Test |
|---|---|
| GET /issues created_at ASC, id ASC | test_list_and_get_issue (T0), test_get_issues_sorted_by_created_at_then_id (T1) |
| GET /issues/{id}/comments created_at ASC, id ASC | test_get_comments_sorted_by_created_at_then_id (T1) |

## DB
| AC | Test |
|---|---|
| FK comments.issue_id ON DELETE RESTRICT | test_comment_issue_foreign_key_on_delete_restrict (T1) |
| persistence after restart | test_persistence_after_restart (T0) |
| users seeded | test_users_seeded (T0) |
