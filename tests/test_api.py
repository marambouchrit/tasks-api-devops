import pytest
from fastapi.testclient import TestClient

from app.main import app, store

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_store():
    store.clear()
    yield
    store.clear()


def make_task(**overrides):
    payload = {"title": "Write tests", "description": "pytest", "done": False}
    payload.update(overrides)
    response = client.post("/tasks", json=payload)
    assert response.status_code == 201
    return response.json()


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_task_returns_201_and_id():
    task = make_task()
    assert task["id"] == 1
    assert task["title"] == "Write tests"
    assert task["done"] is False


def test_list_tasks():
    make_task(title="A")
    make_task(title="B")
    response = client.get("/tasks")
    assert response.status_code == 200
    assert [t["title"] for t in response.json()] == ["A", "B"]


def test_list_tasks_filtered_by_done():
    make_task(title="open")
    make_task(title="closed", done=True)
    response = client.get("/tasks", params={"done": "true"})
    assert [t["title"] for t in response.json()] == ["closed"]


def test_get_task():
    task = make_task()
    response = client.get(f"/tasks/{task['id']}")
    assert response.status_code == 200
    assert response.json() == task


def test_get_missing_task_returns_404():
    response = client.get("/tasks/999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Task 999 not found"


def test_update_task():
    task = make_task()
    response = client.put(
        f"/tasks/{task['id']}",
        json={"title": "Updated", "description": "", "done": True},
    )
    assert response.status_code == 200
    assert response.json() == {
        "id": task["id"],
        "title": "Updated",
        "description": "",
        "done": True,
    }


def test_update_missing_task_returns_404():
    response = client.put("/tasks/42", json={"title": "x"})
    assert response.status_code == 404


def test_delete_task():
    task = make_task()
    response = client.delete(f"/tasks/{task['id']}")
    assert response.status_code == 204
    assert client.get(f"/tasks/{task['id']}").status_code == 404


def test_delete_missing_task_returns_404():
    assert client.delete("/tasks/7").status_code == 404


@pytest.mark.parametrize(
    "payload",
    [{}, {"title": ""}, {"title": "x" * 101}, {"title": "ok", "done": "maybe"}],
)
def test_invalid_payload_returns_422(payload):
    response = client.post("/tasks", json=payload)
    assert response.status_code == 422
