# AI review — T_AI → T1 (short)

| # | AI test | Decision | Reason |
|---|---|---|---|
| 1 | test_get_comments_returns_empty_list | accepted | AC-COM-01 |
| 2 | test_get_comments_sorted_by_created_at_then_id | FIXED | author_id missing -> added |
| 3 | test_create_comment_text_over_1000_returns_422 | FIXED | author_id missing -> added |
| 4 | test_create_issue_description_over_2000_returns_422 | accepted | AC-ISS-01 |
| 5 | test_create_issue_invalid_priority_returns_422 | accepted | AC-ISS-02 |
| 6 | test_create_issue_invalid_assignee_returns_422 | accepted | AC-ISS-03; exposed real defect |
| 7 | test_update_issue_title_over_120_returns_422 | accepted | AC-ISS-04 |
| 8 | test_update_status_unknown_value_returns_422 | accepted | AC-STS-01 |
| 9 | test_transition_open_to_closed_returns_200 | accepted | AC-STS-02 |
| 10 | test_transition_in_progress_to_open_returns_409 | accepted | AC-STS-03 |
| 11 | test_get_issues_sorted_by_created_at_then_id | accepted (simplified) | removed paginated branch |
| 12 | test_comment_issue_foreign_key_on_delete_restrict | FIXED | app.state.db_path absent; own TestClient |
| 13 | test_title_preserves_apostrophe | OWN | catches M3 |
| 14 | test_patch_atomic_with_assignee | OWN | catches M2 |
| 15 | test_status_matrix_all_nine_pairs (9 cases) | OWN | explicit 9/9 |

Weak AI checks: missing author_id (2 tests), invented app.state.db_path (1 test),
unused paginated branch (1 test). All fixed by student.
