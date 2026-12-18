"""Tasks API - a small CRUD REST service used for the DevOps project."""

import os
from threading import Lock

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from app.observability import setup_observability
from app.security import setup_security

app = FastAPI(
    title="Tasks API",
    version="1.0.0",
    description="A minimal CRUD API for managing tasks.",
)
setup_observability(app)
setup_security(app)


class TaskIn(BaseModel):
    """Payload sent by clients to create or update a task."""

    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field("", max_length=500)
    done: bool = False


class Task(TaskIn):
    """A stored task, with its server-assigned id."""

    id: int


class TaskStore:
    """Thread-safe in-memory storage for tasks."""

    def __init__(self) -> None:
        self._tasks: dict[int, Task] = {}
        self._next_id = 1
        self._lock = Lock()

    def list(self, done: bool | None = None) -> list[Task]:
        with self._lock:
            tasks = list(self._tasks.values())
        if done is None:
            return tasks
        return [t for t in tasks if t.done == done]

    def get(self, task_id: int) -> Task | None:
        with self._lock:
            return self._tasks.get(task_id)

    def create(self, data: TaskIn) -> Task:
        with self._lock:
            task = Task(id=self._next_id, **data.model_dump())
            self._tasks[task.id] = task
            self._next_id += 1
            return task

    def update(self, task_id: int, data: TaskIn) -> Task | None:
        with self._lock:
            if task_id not in self._tasks:
                return None
            task = Task(id=task_id, **data.model_dump())
            self._tasks[task_id] = task
            return task

    def delete(self, task_id: int) -> bool:
        with self._lock:
            return self._tasks.pop(task_id, None) is not None

    def clear(self) -> None:
        with self._lock:
            self._tasks.clear()
            self._next_id = 1


store = TaskStore()


def _not_found(task_id: int) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Task {task_id} not found",
    )


@app.get("/health", tags=["ops"])
def health() -> dict[str, str]:
    """Liveness/readiness probe used by Docker and Kubernetes."""
    return {"status": "ok"}


@app.get("/version", tags=["ops"])
def version() -> dict[str, str]:
    """App version and the Git commit the image was built from (CI build arg)."""
    return {"version": app.version, "commit": os.getenv("GIT_SHA", "dev")}


@app.get("/tasks", response_model=list[Task], tags=["tasks"])
def list_tasks(done: bool | None = None) -> list[Task]:
    """List all tasks, optionally filtered by completion status."""
    return store.list(done)


@app.get("/tasks/{task_id}", response_model=Task, tags=["tasks"])
def get_task(task_id: int) -> Task:
    task = store.get(task_id)
    if task is None:
        raise _not_found(task_id)
    return task


@app.post(
    "/tasks",
    response_model=Task,
    status_code=status.HTTP_201_CREATED,
    tags=["tasks"],
)
def create_task(data: TaskIn) -> Task:
    return store.create(data)


@app.put("/tasks/{task_id}", response_model=Task, tags=["tasks"])
def update_task(task_id: int, data: TaskIn) -> Task:
    task = store.update(task_id, data)
    if task is None:
        raise _not_found(task_id)
    return task


@app.delete(
    "/tasks/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["tasks"],
)
def delete_task(task_id: int) -> None:
    if not store.delete(task_id):
        raise _not_found(task_id)
