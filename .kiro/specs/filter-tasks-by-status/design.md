# Design Document

## Overview

`list_tasks` in `app/main.py` declares `status: str | None = None` but never uses it, so `GET /tasks?status=done` returns every task. The fix applies the filter inside that handler only. No new endpoint, model, or app dependency.

## Glossary

- **Bug_Condition (C)**: a `GET /tasks` request with a non-null `status` query parameter.
- **Property (P)**: for inputs where C holds, the response contains exactly the tasks whose status equals the parameter.
- **Preservation**: for inputs where C does not hold (no `status`), and for all other endpoints, behavior is unchanged.
- **F / F'**: the original and fixed `list_tasks`.

## Bug Details

### Bug Condition

The bug triggers whenever `status` is provided. The handler returns `list(TASKS.values())` regardless.

```
FUNCTION isBugCondition(request)
  INPUT: request to GET /tasks
  OUTPUT: boolean
  RETURN request.query.status IS NOT NULL
END FUNCTION
```

### Examples

- Tasks: A(todo), B(done). `GET /tasks?status=done` returns A and B. Expected: B only.
- Tasks: A(todo), B(done). `GET /tasks?status=todo` returns A and B. Expected: A only.
- `GET /tasks?status=xyz` returns all tasks. Expected: `[]` with 200.
- `GET /tasks` returns all tasks. This is correct and must stay.

## Expected Behavior

### Correctness (Fix Checking)

```
FOR ALL request WHERE isBugCondition(request) DO
  result := list_tasks'(request)
  ASSERT result = [t IN TASKS WHERE t.status = request.query.status]
END FOR
```

An unknown status value returns an empty list with 200, not 422. Rejecting unknown values is a new behavior the report does not ask for.

### Preservation

```
FOR ALL request WHERE NOT isBugCondition(request) DO
  ASSERT list_tasks(request) = list_tasks'(request)
END FOR
```

## Hypothesized Root Cause

The handler was written with the `status` parameter in its signature but the filtering step was never implemented (the source carries a "SEEDED BUG" comment marking it). No other code path reads the parameter.

## Fix Implementation

File `app/main.py`, function `list_tasks`. Compare with `is not None`, so an empty `status=` is treated as a value that matches nothing and not as "no filter". Update the docstring, and remove the "SEEDED BUG" comment.

```python
@app.get('/tasks')
def list_tasks(status: str | None = None) -> list[dict[str, Any]]:
    """Return all tasks, or only tasks with the given status."""
    tasks = list(TASKS.values())
    if status is not None:
        tasks = [t for t in tasks if t['status'] == status]
    return tasks
```

## Error Handling

No new error paths. No match yields `[]` with 200.

## Testing Strategy

Tests use pytest with `TestClient`. Property tests use Hypothesis (add to `requirements.txt`), at least 100 iterations each. `TASKS` and `_next_id` are shared module state, so each property test resets them before generating data.

- Fix check: an exploration test creates one `todo` and one `done` task and asserts `?status=done` returns only the `done` one. It fails on unfixed code.
- Preservation check: Properties 2 and 3 below, written and run against unfixed code first, plus the existing example tests for create, complete, rename, and delete.
- Edge case: `?status=nonexistent` returns `[]` with 200.

## Correctness Properties

### Property 1: Filter returns exactly the matching tasks

*For any* set of tasks with arbitrary statuses and any status value, `GET /tasks?status=<value>` returns exactly the tasks whose status equals `<value>`, and no others.

**Validates: Requirements 2.1, 2.2**

### Property 2: Unfiltered listing returns every task

*For any* set of created tasks, `GET /tasks` without `status` returns all of them.

**Validates: Requirements 3.1**

### Property 3: Filtered result is an order-preserving subsequence of the unfiltered result

*For any* set of tasks and any status value, the filtered list contains the same task objects, with unchanged fields, in the same relative order as in the unfiltered list.

**Validates: Requirements 4.1**
