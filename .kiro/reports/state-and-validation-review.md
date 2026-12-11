# Taskly: state storage and input validation review

Scope: `app/main.py` (read-only review, no project files modified).

## 1. Where task state is stored

| Item | Location | Notes |
|---|---|---|
| Tasks | `TASKS: dict[int, dict[str, Any]]`, module global, `app/main.py` line 7 | In-process memory only. Keyed by task id. |
| ID counter | `_next_id`, module global, line 8 | Incremented in `create_task` via `global`. |

Consequences:
- **No persistence.** All tasks and the counter are lost on restart or redeploy.
- **Per-process state.** With more than one worker or instance (for example `uvicorn --workers N`), each process has its own `TASKS`, so clients see inconsistent data.
- **No locking.** The id read, `TASKS[...]` write and increment in `create_task` are not atomic. Under threads this can produce duplicate ids and overwritten tasks. FastAPI runs sync handlers in a thread pool.
- **Shared mutable objects.** Handlers return the stored dict itself. Callers that mutate a returned value can change stored state. `complete_task` and `rename_task` mutate in place.
- **Test coupling.** Tests must reset `main.TASKS` and `main._next_id` directly.

## 2. Where input validation is missing

| # | Location | Gap | Impact |
|---|---|---|---|
| 1 | `TaskIn.title` (`POST /tasks`) | Plain `str`. No `min_length`, no whitespace strip, no `max_length`. | Empty, whitespace-only and arbitrarily long titles are accepted. `TaskRename` already enforces strip and `min_length=1`, so create and rename are inconsistent. |
| 2 | `TaskRename.title` | Has `min_length=1` and strip, but no `max_length`. | Unbounded title size (memory growth). |
| 3 | `list_tasks` `status` query param | Free-form `str | None`. Not restricted to `todo` or `done`. | Typos such as `Done` or `donee` return `[]` with 200 instead of a 422. The edge-case test currently asserts this behavior, so changing it is a design decision. |
| 4 | `complete_task` | Not validated against the current status. Completing a `done` task succeeds silently. | Idempotent, which may be intended, but it is undocumented. |
| 5 | `task_id` path parameters | `int` only. Zero and negative values are accepted and fall through to 404. | Harmless, but `Path(ge=1)` would give a clearer 422. |
| 6 | `status` values | Plain strings (`'todo'`, `'done'`) repeated across handlers. | No single source of truth. An `Enum` or `Literal` would give validation and OpenAPI documentation. |
| 7 | Request bodies | No `extra='forbid'` on models. | Unknown fields are silently ignored. |
| 8 | Collection size | No cap on the number of tasks. | Unbounded memory growth through repeated `POST /tasks`. |
| 9 | Error bodies | `HTTPException(404, 'not found')` is repeated and not specific. | Minor. A shared helper would be cleaner. |

Priority: items 1 and 2 (title length and emptiness), then 3 and 6 (status typing), then 8 (resource limits).

## 3. Repository hygiene (observed, not changed)

The project root contains three stray files: `dict[str`, `None` and `review main.py`. The first two look like accidental shell redirects of the text `-> dict[str, Any]` and `-> None`. Check whether they are tracked in git, then delete them if they are junk. The `.hypothesis` and `.pytest_cache` directories should be in `.gitignore`.

## 4. Suggested next steps (not applied)

1. Make `TaskIn.title` reuse the `TaskRename` constraints and add `max_length`, for example 200.
2. Define `Status = Literal['todo', 'done']` and use it for the `status` query parameter and the stored value.
3. If persistence is needed, move state behind a small repository interface (SQLite or DynamoDB) and guard id allocation.
4. Add tests for each new constraint.
