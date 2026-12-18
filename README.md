# Tasks API — DevOps Project

[![CI](https://github.com/marambouchrit/tasks-api-devops/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/marambouchrit/tasks-api-devops/actions/workflows/ci.yml)
[![Docker pulls](https://img.shields.io/docker/pulls/marambouchrit/tasks-api)](https://hub.docker.com/r/marambouchrit/tasks-api)
[![Image size](https://img.shields.io/docker/image-size/marambouchrit/tasks-api/latest)](https://hub.docker.com/r/marambouchrit/tasks-api)
[![Python](https://img.shields.io/badge/python-3.12-blue)](https://www.python.org/)
[![Live on Render](https://img.shields.io/badge/live-tasks--api--l7w3.onrender.com-46e3b7)](https://tasks-api-l7w3.onrender.com/docs)

A small CRUD REST API (FastAPI) used to practise DevOps end to end: Git workflow,
CI/CD, containerization, observability, security scanning (SAST and DAST),
Kubernetes and a cloud deployment.

**Live:** https://tasks-api-l7w3.onrender.com/docs (free plan: the first request
after 15 min of inactivity takes about 1 minute).

## Contents

- [Architecture](#architecture)
- [Tech stack](#tech-stack)
- [Run locally](#run-locally) · [Run the tests](#run-the-tests) · [API](#api)
- [Docker](#docker) · [Continuous integration](#continuous-integration)
- [Observability](#observability) · [Security](#security)
- [Kubernetes](#kubernetes) · [Cloud deployment](#cloud-deployment)
- [Project workflow](#project-workflow)

## Architecture

```mermaid
flowchart LR
    dev["Developer<br/>branch + pull request"] --> gha

    subgraph gha["GitHub Actions: ci.yml"]
        direction LR
        lint["lint-test<br/>ruff + pytest"] --> build["docker-build<br/>+ smoke test"]
        lint --> scan["image-scan<br/>Trivy"]
        sast["sast<br/>Bandit + Semgrep"]
        build --> deploy["deploy<br/>kind cluster"]
        scan --> deploy
        deploy --> dast["dast<br/>OWASP ZAP"]
        dast --> publish["publish<br/>main only"]
        sast --> publish
        publish --> dcloud["deploy-cloud<br/>main only"]
    end

    publish -->|":latest + :sha"| hub[("Docker Hub<br/>marambouchrit/tasks-api")]
    dcloud -->|"deploy hook<br/>waits for /version = sha"| render["Render<br/>public URL"]
    hub --> render
    hub -->|"local deploy"| k8s["Kubernetes (kind)<br/>2 replicas + Service"]

    subgraph obs["Observability: docker compose"]
        api["Tasks API<br/>FastAPI"] -->|"/metrics"| prom["Prometheus"]
        prom --> graf["Grafana<br/>dashboard"]
        api -->|"OTLP traces"| jaeger["Jaeger"]
        api -->|"JSON logs"| logs["stdout"]
    end
```

- Every change goes through a **pull request**. `main` is protected: a PR is
  required, and `lint-test` and `docker-build` must be green.
- Every job builds the image from the **same commit and Dockerfile** (shared
  GitHub Actions build cache). It is tested on kind and scanned by ZAP before
  `publish` pushes it, and Render then runs exactly the tag of that commit.

## Tech stack

| Area | Tools |
|---|---|
| Backend | Python 3.12, FastAPI, Uvicorn (in-memory storage) |
| Tests / lint | pytest, pytest-cov (90 % minimum in CI), ruff |
| CI/CD | GitHub Actions: lint, test, build, scans, kind deploy, DAST, Docker Hub publish, Render deploy |
| Containers | Docker (multi-stage, non-root), Docker Compose, Docker Hub |
| Observability | Prometheus, Grafana, OpenTelemetry + Jaeger, JSON logs |
| Security | Bandit, Semgrep (SAST), Trivy (image), OWASP ZAP (DAST), security headers |
| Orchestration | Kubernetes on kind (local and in CI) |
| Cloud | Render (free Web Service, Docker Hub image) |

## Run locally

Requires Python 3.12+. Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

On Linux / macOS, activate with `source .venv/bin/activate` instead.

Interactive API docs: http://localhost:8000/docs

## Run the tests

```powershell
pytest --cov=app --cov-report=term-missing
ruff check .
```

## API

| Method | Path | Description | Success |
|---|---|---|---|
| GET | `/health` | Health check | 200 |
| GET | `/version` | App version and the Git commit the image was built from (`"dev"` for local builds) | 200 |
| GET | `/tasks?done=true\|false` | List tasks (optional filter) | 200 |
| GET | `/tasks/{id}` | Get one task | 200 / 404 |
| POST | `/tasks` | Create a task | 201 / 422 |
| PUT | `/tasks/{id}` | Replace a task | 200 / 404 / 422 |
| DELETE | `/tasks/{id}` | Delete a task | 204 / 404 |

Task body:

```json
{ "title": "Buy milk", "description": "2 litres", "done": false }
```

### Examples (Windows PowerShell)

Reads with `curl.exe` (the real curl; in PowerShell `curl` is an alias of
`Invoke-WebRequest`). Writes with `Invoke-RestMethod`, because Windows PowerShell
5.1 breaks the double quotes of a JSON body passed to `curl.exe`.

```powershell
$api = "http://localhost:8000"

Invoke-RestMethod -Method Post -Uri "$api/tasks" -ContentType "application/json" `
  -Body '{"title": "Buy milk", "description": "2 litres"}'

curl.exe "$api/tasks"
curl.exe "$api/tasks/1"
curl.exe "$api/tasks?done=false"

Invoke-RestMethod -Method Put -Uri "$api/tasks/1" -ContentType "application/json" `
  -Body '{"title": "Buy milk", "description": "2 litres", "done": true}'

curl.exe -i -X DELETE "$api/tasks/1"    # HTTP/1.1 204 No Content
curl.exe -i "$api/tasks/1"              # HTTP/1.1 404 Not Found
```

Linux / macOS (bash):

```bash
curl -X POST http://localhost:8000/tasks -H "Content-Type: application/json" \
  -d '{"title": "Buy milk", "description": "2 litres"}'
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

### Pre-built image (Docker Hub)

Every merge to `main` publishes the image to Docker Hub as
[`marambouchrit/tasks-api`](https://hub.docker.com/r/marambouchrit/tasks-api),
with two tags: `latest` and the full commit SHA (one image per merged commit,
so any version can be pulled again or rolled back).

```powershell
docker pull marambouchrit/tasks-api:latest
docker run -d -p 8000:8000 --name tasks-api marambouchrit/tasks-api:latest
curl.exe http://localhost:8000/health                            # {"status":"ok"}
```

## Continuous integration

Workflow: [.github/workflows/ci.yml](.github/workflows/ci.yml). Runs on every
pull request, on every push to `main`, and manually (`workflow_dispatch`).

| Job | What it does |
|---|---|
| `lint-test` | `ruff check .`, then `pytest` with coverage (fails under 90 %). Uploads `coverage.xml` and `pytest-report.xml` as the `coverage-report` artifact. |
| `docker-build` | Runs after `lint-test`. Builds the image with Buildx (GitHub Actions cache), starts it, waits for `healthy`, calls `/health` and checks the user is not root. |
| `sast` | Bandit + Semgrep on `app/` (see [Security](#security)). |
| `image-scan` | Runs after `lint-test`. Builds the image and scans it with Trivy; fails on CRITICAL. |
| `deploy` | Runs after `docker-build` and `image-scan`. Creates a kind cluster (`helm/kind-action`), `kind load docker-image` of the image built from this commit, `kubectl apply` of [k8s/](k8s/), waits for the rollout, then calls `/health` and `POST /tasks` through the Service (see [Kubernetes](#kubernetes)). |
| `dast` | Runs after `deploy`. Deploys to its own kind cluster the same way, port-forwards the Service and runs an **OWASP ZAP API scan** (see [Security](#security)). Uploads the `zap-report` artifact. |
| `publish` | **Only on push to `main`** (after a merge), and only if all the jobs above are green. Logs in to Docker Hub and pushes `marambouchrit/tasks-api:latest` and `:<commit-sha>`. Skipped on pull requests. |
| `deploy-cloud` | **Only on push to `main`**, after `publish`. Calls the Render deploy hook (secret `RENDER_DEPLOY_HOOK_URL`) to deploy the image tagged with this commit, then waits until the public `/version` reports this commit (see [Cloud deployment](#cloud-deployment)). |

Pipeline: `lint-test` → `docker-build` + `image-scan` (with `sast` in parallel) →
`deploy` → `dast` → `publish` → `deploy-cloud` (the last two on main only).

`deploy` and `dast` share the steps in
[.github/actions/kind-deploy/action.yml](.github/actions/kind-deploy/action.yml).
A kind cluster only lives as long as the job that created it, so `dast` cannot
reuse the cluster from `deploy` and creates its own. In CI the Deployment uses
the image just built (`tasks-api:ci`, `imagePullPolicy: Never`) instead of
`marambouchrit/tasks-api:latest`. That way the pipeline tests the code of the
commit, not the last published image.

`lint-test` and `docker-build` are **required status checks** on `main`: a pull
request cannot be merged while they are red.

Docker Hub credentials are **GitHub secrets** (`DOCKERHUB_USERNAME`,
`DOCKERHUB_TOKEN`, a Docker Hub personal access token with Read & Write). They
are never in the repository and are masked (`***`) in the logs.

```powershell
gh run list --workflow ci.yml --limit 5        # recent runs
gh run view <run-id> --log-failed              # why a run failed
gh run download <run-id> -n coverage-report    # get the coverage artifact
```

## Observability

All observability code lives in [app/observability.py](app/observability.py)
(`main.py` only calls `setup_observability(app)`).

**Metrics**: `GET /metrics` (Prometheus format)

| Metric | Type | Labels |
|---|---|---|
| `http_requests_total` | counter | `method`, `path`, `status` |
| `http_request_duration_seconds` | histogram | `method`, `path` |
| `http_errors_total` | counter (status ≥ 400) | `method`, `path`, `status` |

`path` is the route template (`/tasks/{task_id}`), not the raw URL, so the
number of series stays small.

**Logs**: one JSON line per request on stdout, and an `ERROR` line with the
stack trace (`exception`) when a route raises. Unhandled errors return
`{"detail": "Internal Server Error"}` with status 500.

```json
{"timestamp": "...", "level": "INFO", "logger": "tasks-api", "message": "request",
 "method": "POST", "path": "/tasks", "status": 201, "duration_ms": 2.02,
 "trace_id": "378107fbbe6aa11d471bce704ad58f8a", "span_id": "c614a28b8b835eda"}
```

**Traces**: OpenTelemetry FastAPI instrumentation, service name `tasks-api`.
Spans are always created (that is where `trace_id` comes from) but are only
**exported** when `OTEL_EXPORTER_OTLP_ENDPOINT` is set, e.g.
`http://jaeger:4318` (OTLP over HTTP). Without it nothing is sent, so tests and
plain `docker run` need no collector. `/metrics` is not traced.

| Variable | Default | Purpose |
|---|---|---|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | _(unset = no export)_ | OTLP/HTTP collector, e.g. Jaeger |
| `OTEL_SERVICE_NAME` | `tasks-api` | Service name in traces and logs |
| `LOG_LEVEL` | `INFO` | Log level |

```powershell
curl.exe http://localhost:8000/metrics     # Prometheus metrics
docker logs tasks-api                      # JSON log lines
```

### Local stack (Docker Compose)

[docker-compose.yml](docker-compose.yml) starts the API with Prometheus,
Grafana and Jaeger. Everything is configured from files in the repo: no
clicking needed.

```powershell
docker compose up -d --build     # start the 4 services
docker compose ps                # api, prometheus, grafana, jaeger -> running
curl.exe http://localhost:8000/health   # wait until it answers (a few seconds after "up")
.\scripts\load.ps1               # send demo traffic (50 rounds; -Rounds 200 for more)
docker compose down              # stop and remove
```

| Service | URL | What to look at |
|---|---|---|
| API | http://localhost:8000/docs | Swagger UI |
| Prometheus | http://localhost:9090/targets | target `tasks-api` (`api:8000`) is **UP** |
| Grafana | http://localhost:3000 | dashboard **Tasks API** (opens as home page, no login needed) |
| Jaeger | http://localhost:16686 | service **tasks-api** → Find Traces |

| File | Role |
|---|---|
| `observability/prometheus.yml` | scrapes `api:8000/metrics` every 5 s |
| `observability/grafana/provisioning/datasources/prometheus.yml` | Prometheus data source (`uid: prometheus`) |
| `observability/grafana/provisioning/dashboards/dashboards.yml` | loads dashboards from `observability/grafana/dashboards/` |
| `observability/grafana/dashboards/tasks-api.json` | request rate, p95 latency, error rate, error ratio |
| `scripts/load.ps1` | create / list / get / update / delete + 404 and 422 requests |

Image versions: `prom/prometheus:v3.16.0`, `grafana/grafana:13.3.2`,
`jaegertracing/jaeger:2.23.0`. In Compose the API gets
`OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4318`, so traces are exported to
Jaeger. Grafana allows anonymous **read-only** access for the local demo; the
admin login is Grafana's default (`admin` / `admin`, change it on first login).

## Security

### SAST (static analysis, in CI)

Two CI jobs in [.github/workflows/ci.yml](.github/workflows/ci.yml) scan every
pull request and every push to `main`:

| Job | Tool | Scans | Fails when | Artifact |
|---|---|---|---|---|
| `sast` | Bandit 1.9.4 (`bandit -r app`) | Python source in `app/` | any finding | `sast-reports` → `bandit-report.json` |
| `sast` | Semgrep 1.190.0 (`--config p/python`) | Python source in `app/` | any finding | `sast-reports` → `semgrep-report.json` |
| `image-scan` | Trivy (`aquasecurity/trivy-action@v0.36.0`) | the built Docker image (OS packages + Python libs) | a **CRITICAL** vulnerability | `trivy-report` → `trivy-report.json` (all severities) |

Run the code scanners locally (Semgrep is installed outside the project venv,
because its own dependencies clash with the OpenTelemetry versions we pin):

```powershell
pip install bandit
bandit -r app                                   # Python security linter
pipx run semgrep scan --config p/python app     # needs pipx (pip install pipx)
gh run download <run-id> -n sast-reports        # reports from a CI run
gh run download <run-id> -n trivy-report
```

### Findings and decisions

- **Bandit, Semgrep**: 0 findings (Semgrep ran 151 rules on the 3 files of `app/`).
- **Trivy, first scan** (before fixes): 270 vulnerabilities, 0 CRITICAL, 60 HIGH.
  72 had a fix available; the only Python ones were in `pip` 25.0.1.
- **Fixed** in the [Dockerfile](Dockerfile):
  - `apt-get upgrade` in the runtime stage installs Debian security updates
    (openssl, libc, libzstd, passwd, ...)
  - `pip` is removed from the runtime image, since nothing is installed at
    runtime.
- **Trivy now**: 198 vulnerabilities in Debian 13.8 packages (0 CRITICAL,
  49 HIGH, 60 MEDIUM, 68 LOW, 21 UNKNOWN), 0 in Python packages.
  **None has a fixed version yet.**
- **Accepted (justified)**: the remaining HIGH ones are in base-system packages
  (util-linux/mount, ncurses, sqlite, systemd libs, perl-base, dpkg). The API
  does not call them: it runs as a non-root user, with no shell use and no
  SQLite. They will be fixed by rebuilding when Debian publishes updates.
  The CI gate fails on CRITICAL only, so we see new criticals without being
  blocked by issues we cannot fix yet.

### DAST (dynamic analysis, in CI)

The `dast` job attacks the **running** API, deployed on kind, with the
[OWASP ZAP](https://www.zaproxy.org/) API scan (`zaproxy/action-api-scan@v0.10.0`,
ZAP 2.17.1). ZAP reads `/openapi.json` to learn every endpoint and parameter,
then runs its passive and active rules against them (SQL injection, path
traversal, command injection, SSTI, XXE, ...).

- **Gate**: `fail_action: true`, so the job fails on any WARN or FAIL alert that is
  not set to IGNORE in [.zap/rules.tsv](.zap/rules.tsv). That file is empty: no
  rule is ignored.
- **Report**: the `zap-report` artifact (`report_html.html`, `.md`, `.json`).
- **First scan**: 118 PASS, 2 WARN:
  - *X-Content-Type-Options Header Missing* [10021]
  - *Cross-Origin-Resource-Policy Header Missing* [90004]
- **Fixed** in [app/security.py](app/security.py): a middleware adds
  `X-Content-Type-Options: nosniff` and `Cross-Origin-Resource-Policy: same-origin`
  to every response (tested in `tests/test_security.py`).
- **Now**: **120 PASS, 0 WARN, 0 FAIL**. The report lists 3 *informational*
  items, which are not vulnerabilities:
  - "Client Error response code": the 4xx answers to ZAP's malformed inputs.
    That is the validation working.
  - "Storable / Non-Storable Content": a note about caching.

```powershell
gh run download <run-id> -n zap-report   # report_html.html, report_md.md, report_json.json
```

## Kubernetes

Manifests in [k8s/](k8s/), tested on a local [kind](https://kind.sigs.k8s.io/)
cluster (one control-plane and one worker node).

| File | What it creates |
|------|-----------------|
| [namespace.yaml](k8s/namespace.yaml) | Namespace `tasks-api`, with Pod Security `restricted` enforced |
| [configmap.yaml](k8s/configmap.yaml) | `LOG_LEVEL`, `OTEL_SERVICE_NAME` as environment variables |
| [deployment.yaml](k8s/deployment.yaml) | 2 replicas of `marambouchrit/tasks-api:latest` |
| [service.yaml](k8s/service.yaml) | ClusterIP Service, port 80 → container port 8000 |
| [kind/kind-config.yaml](k8s/kind/kind-config.yaml) | The kind cluster (in a subfolder: it is not a Kubernetes object, so `kubectl apply -f k8s/` must not pick it up) |

What the Deployment includes:
- **Probes** on `/health`: the *readiness* probe keeps a pod out of the Service
  until it answers, and the *liveness* probe restarts it if it stops answering.
- **Resources**: requests `50m` CPU / `96Mi`, limits `250m` CPU / `256Mi`.
- **Security**: runs as UID 10001 (`runAsNonRoot`), read-only root filesystem,
  no privilege escalation, all Linux capabilities dropped, `RuntimeDefault`
  seccomp, no service-account token mounted.
- **Prometheus annotations** (`prometheus.io/scrape: "true"`, port `8000`,
  path `/metrics`) so a Prometheus running in the cluster can find the pods.

Deploy locally (needs Docker Desktop, `kind` and `kubectl`):

```powershell
kind create cluster --name devops --config k8s/kind/kind-config.yaml
kubectl apply -f k8s/namespace.yaml     # first: the other objects live in it
kubectl apply -f k8s/
kubectl -n tasks-api rollout status deploy/tasks-api
kubectl -n tasks-api get pods           # 2 pods, 1/1 Running

kubectl -n tasks-api port-forward svc/tasks-api 8080:80
# in another terminal:
curl.exe http://localhost:8080/health   # {"status":"ok"}
```

If port 8080 is already used on your machine, choose another local port
(e.g. `8081:80`). Delete the cluster with `kind delete cluster --name devops`.

## Cloud deployment

The API runs publicly on [Render](https://render.com) (free plan):
**https://tasks-api-l7w3.onrender.com**

```powershell
curl.exe https://tasks-api-l7w3.onrender.com/health    # {"status":"ok"}
curl.exe https://tasks-api-l7w3.onrender.com/version   # {"version":"1.0.0","commit":"<sha>"}
curl.exe https://tasks-api-l7w3.onrender.com/tasks
# Swagger UI: https://tasks-api-l7w3.onrender.com/docs
```

How it is set up:
- The Render **Web Service** runs the **Docker Hub image** (`docker.io/marambouchrit/tasks-api`,
  "Existing Image"). Render does not build anything: it runs exactly the image CI
  built, scanned and published.
- `PORT=8000` environment variable: Render's default port is 10000, but the
  container listens on 8000.
- **Health check path** `/health`: Render only sends traffic to a new version once
  it answers, so deploys have no downtime.
- **Continuous deployment**: Render does not redeploy by itself when an image is
  pushed. After `publish`, the CI job `deploy-cloud` calls the **deploy hook**
  with `imgURL=docker.io/marambouchrit/tasks-api:<commit-sha>`, so Render
  deploys exactly the image of that commit.
- **Is the new version live?** During a deploy Render keeps the old instance
  serving, so a `/health` answer does not prove the new version is running.
  The `publish` job builds the image with `--build-arg GIT_SHA=<commit>`, and
  `GET /version` returns it. `deploy-cloud` waits (up to 10 min) until the public
  `/version` returns the commit being deployed, and fails otherwise.
  The hook URL contains a key, so it is stored only as the GitHub secret
  `RENDER_DEPLOY_HOOK_URL`.

Limits of the free plan: the service **sleeps after 15 min without traffic**,
and the first request after that takes up to about 1 minute. It runs on
0.1 CPU / 512 MB and one instance. Tasks are kept in memory (no database), so
they are lost on every restart or deploy.

## Project workflow

- **Issues**: every piece of work is a GitHub issue (list and acceptance criteria
  in [docs/ISSUES.md](docs/ISSUES.md)), tracked on the public Project board
  "Tasks API DevOps".
- **One issue = one branch = one pull request**: branches like `feat/...`, `ci/...`,
  `docs/...`. Commits follow Conventional Commits (`feat:`, `fix:`, `ci:`, `docs:`).
  Every PR description has `Closes #N`, a summary and how it was tested.
- **Protected `main`**: no direct push (admins included). A PR is required, and
  the `lint-test` and `docker-build` checks must be green before merging.
- **Peer review**: a classmate reviewed PR #26 (`GET /version`); the review
  comments were answered and resolved. In return, one of the classmate's pull
  requests was reviewed with specific, labelled suggestions.
- **Proof**: [docs/ROADMAP.md](docs/ROADMAP.md) lists each phase with its checks;
  [docs/evidence/](docs/evidence/) holds the outputs and screenshots, and
  `.\scripts\verify.ps1` re-checks everything (`-Phase N` for one phase,
  `-Runtime` to also run Docker / kubectl).
