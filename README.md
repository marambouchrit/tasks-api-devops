# Tasks API — DevOps Project

A small CRUD REST API (FastAPI) used to practise DevOps end to end:
version control, CI/CD, containerization, observability, security scanning and
Kubernetes deployment.

> Status: Phase 1, backend API + unit tests. Sections marked _(coming)_ will be
> filled in by later pull requests.

## Tech stack

| Area | Tools |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn |
| Tests / lint | pytest, pytest-cov, ruff |
| CI/CD | GitHub Actions _(coming)_ |
| Containers | Docker, Docker Compose, Docker Hub _(coming)_ |
| Observability | Prometheus, Grafana, OpenTelemetry, Jaeger, JSON logs _(coming)_ |
| Security | Semgrep, Bandit, Trivy (SAST), OWASP ZAP (DAST) _(coming)_ |
| Orchestration | Kubernetes (kind / minikube) _(coming)_ |

## Run locally

Requires Python 3.12+.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/docs

## Run the tests

```bash
pytest --cov=app --cov-report=term-missing
ruff check .
```

## API

| Method | Path | Description | Success |
|---|---|---|---|
| GET | `/health` | Health check | 200 |
| GET | `/tasks?done=true\|false` | List tasks (optional filter) | 200 |
| GET | `/tasks/{id}` | Get one task | 200 / 404 |
| POST | `/tasks` | Create a task | 201 / 422 |
| PUT | `/tasks/{id}` | Replace a task | 200 / 404 / 422 |
| DELETE | `/tasks/{id}` | Delete a task | 204 / 404 |

Task body:

```json
{ "title": "Buy milk", "description": "2 litres", "done": false }
```

### Examples

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy milk", "description": "2 litres"}'

curl http://localhost:8000/tasks
curl http://localhost:8000/tasks/1
curl "http://localhost:8000/tasks?done=false"

curl -X PUT http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"title": "Buy milk", "description": "2 litres", "done": true}'

curl -X DELETE http://localhost:8000/tasks/1
```

PowerShell equivalent:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/tasks `
  -ContentType "application/json" -Body '{"title":"Buy milk"}'
```

## Docker

Multi-stage image on `python:3.12-slim`: dependencies are installed in a
`builder` stage, and the `runtime` stage only gets the virtualenv and `app/`.
The container runs as an unprivileged user (`app`, UID 10001) and has a
`HEALTHCHECK` that calls `/health`.

```powershell
docker build -t tasks-api:local .
docker run -d -p 8000:8000 --name tasks-api tasks-api:local

curl.exe http://localhost:8000/health                            # {"status":"ok"}
docker exec tasks-api whoami                                     # app (not root)
docker inspect --format "{{.State.Health.Status}}" tasks-api     # healthy

docker rm -f tasks-api                                           # stop and remove
```

`.dockerignore` keeps tests, docs, the venv and `.git` out of the build context.

## Observability _(coming)_

## Security _(coming)_

## Kubernetes _(coming)_

## Project workflow

Work is tracked in GitHub Issues/Projects (see [docs/ISSUES.md](docs/ISSUES.md)).
Each issue is done on its own branch and merged through a reviewed pull request.
