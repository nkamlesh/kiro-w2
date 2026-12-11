# Bugfix Requirements Document

## Introduction

`GET /tasks` accepts a `status` query parameter, but the handler ignores it. A request such as `GET /tasks?status=done` returns every task instead of only tasks whose status is `done`. The fix must filter by status when the parameter is given and leave unfiltered `GET /tasks` unchanged.

## Bug Analysis

### Current Behavior (Defect)

`list_tasks` in `app/main.py` returns `list(TASKS.values())` regardless of the `status` parameter.

1.1 WHEN a client calls `GET /tasks?status=done` THEN the system returns all tasks, including those with status `todo`
1.2 WHEN a client calls `GET /tasks?status=todo` THEN the system returns all tasks, including those with status `done`

### Expected Behavior (Correct)

2.1 WHEN a client calls `GET /tasks?status=<value>` THEN the system SHALL return only the tasks whose status equals `<value>`
2.2 WHEN a client calls `GET /tasks?status=<value>` and no task has that status THEN the system SHALL return an empty list with HTTP 200

### Unchanged Behavior (Regression Prevention)

3.1 WHEN a client calls `GET /tasks` without a `status` parameter THEN the system SHALL CONTINUE TO return all tasks
3.2 WHEN a client creates, completes, renames, or deletes a task THEN the system SHALL CONTINUE TO behave as before
4.1 WHEN a client calls `GET /tasks?status=<value>` THEN the system SHALL CONTINUE TO return tasks in the same shape (`id`, `title`, `status`) and insertion order as the unfiltered list
