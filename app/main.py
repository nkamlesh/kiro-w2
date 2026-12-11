from typing import Annotated, Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

app = FastAPI()
TASKS: dict[int, dict[str, Any]] = {}
_next_id = 1

class TaskIn(BaseModel):
    title: str

class TaskRename(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]

@app.get('/health')
def health() -> dict[str, str]:
    """Return a liveness status for the service."""
    return {'status': 'ok'}

@app.post('/tasks', status_code=201)
def create_task(body: TaskIn) -> dict[str, Any]:
    """Create a task with status 'todo' and return it."""
    global _next_id
    task = {'id': _next_id, 'title': body.title, 'status': 'todo'}
    TASKS[_next_id] = task
    _next_id += 1
    return task

@app.get('/tasks')
def list_tasks(status: str | None = None) -> list[dict[str, Any]]:
    """Return all tasks, or only tasks with the given status."""
    tasks = list(TASKS.values())
    if status is not None:
        tasks = [t for t in tasks if t['status'] == status]
    return tasks

@app.post('/tasks/{task_id}/complete')
def complete_task(task_id: int) -> dict[str, Any]:
    """Mark a task as done and return it, or raise 404 if it does not exist."""
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(404, 'not found')
    task['status'] = 'done'
    return task

@app.patch('/tasks/{task_id}')
def rename_task(task_id: int, body: TaskRename) -> dict[str, Any]:
    """Rename a task and return it, or raise 404 if it does not exist."""
    task = TASKS.get(task_id)
    if not task:
        raise HTTPException(404, 'not found')
    task['title'] = body.title
    return task

@app.delete('/tasks/{task_id}', status_code=204)
def delete_task(task_id: int) -> None:
    """Delete a task, or raise 404 if it does not exist."""
    if TASKS.pop(task_id, None) is None:
        raise HTTPException(404, 'not found')
