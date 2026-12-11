# Review of app/main.py (read-only investigation)

## Summary
app/main.py is small and mostly sound. One known defect: GET /tasks ignores its `status` filter (marked "SEEDED BUG for Topic 2"). Every other requested endpoint (/health, DELETE, PATCH rename with empty-title rejection) is implemented, type-hinted, and has a test. I did not run pytest (read-only step); conclusions come from reading the code.

## Evidence
- app/main.py `list_tasks(status: str | None = None)` returns `list(TASKS.values())` and never uses `status`. No test covers the filter.
- `TaskRename.title` uses `StringConstraints(strip_whitespace=True, min_length=1)`, so '' and '   ' give 422. Tests in tests/test_tasks.py (`test_rename_task_rejects_empty_title`) cover this.
- `rename_task` returns 404 for a missing id (`test_rename_missing_task`).
- `delete_task` uses `TASKS.pop(id, None) is None` -> 404, else 204 (`test_delete_task`).
- `/health` has a test (`test_health`). All functions have type hints, matching the repo rule.
- `TaskIn.title` has no constraint, so POST /tasks accepts empty or whitespace titles, which is inconsistent with the PATCH rule.
- `complete_task` uses `if not task`; works since tasks are non-empty dicts, but `is None` is clearer.
- State is a module-level dict and global counter: not thread-safe and lost on restart. Tests share state across tests (no fixture reset); currently harmless because tests use returned ids.
- Status values are only `todo` and `done` per repo facts; the code complies.
- Minor: the repo has no test for 404 on `/tasks/{id}/complete`.

## Conclusions and recommendations (not implemented)
1. Fix the `status` filter in `list_tasks`: filter when `status` is given (optionally validate it is `todo` or `done`; unknown values should return an empty list rather than error, to avoid new errors). Add a test.
2. Decide whether POST /tasks should reject empty titles; reuse `TaskRename`'s constraint type if so. This changes behavior, so confirm with the user first.
3. Add a test for 404 on complete, and a fixture to reset `TASKS` and `_next_id` for test isolation.
4. Use `is None` in `complete_task`.
5. Run `pytest -q` from the repo root to confirm the current suite passes.
