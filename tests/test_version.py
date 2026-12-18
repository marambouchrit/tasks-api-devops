"""GET /version tells which build is running (used by the deploy-cloud CI job)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_version_defaults_to_dev(monkeypatch):
    monkeypatch.delenv("GIT_SHA", raising=False)
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"version": "1.0.0", "commit": "dev"}


def test_version_reports_commit_from_env(monkeypatch):
    monkeypatch.setenv("GIT_SHA", "221f5ae9de811b40030766ca798915811a65c2b9")
    response = client.get("/version")
    assert response.json()["commit"] == "221f5ae9de811b40030766ca798915811a65c2b9"
