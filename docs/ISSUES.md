# Project issues

One GitHub issue per line below. Each issue gets its own branch and pull request
that says `Closes #<number>` in its description.

| # | Title | Branch | Labels |
|---|---|---|---|
| 1 | Project setup: repo skeleton, board, branch protection | `main` (initial commit) | setup |
| 2 | Backend: Tasks CRUD API with unit tests | `feat/backend-api` | backend |
| 3 | Containerize the API with a Dockerfile | `feat/dockerfile` | docker |
| 4 | CI: lint, test and build on every pull request | `ci/build-test` | ci |
| 5 | Observability: Prometheus metrics, JSON logs, OpenTelemetry tracing | `feat/observability` | observability |
| 6 | Docker Compose stack: API, Prometheus, Grafana, Jaeger + dashboard | `feat/compose-stack` | docker, observability |
| 7 | SAST: Semgrep, Bandit and Trivy in CI | `ci/sast` | security, ci |
| 8 | Publish the Docker image to Docker Hub from CI | `ci/docker-publish` | ci, docker |
| 9 | Kubernetes manifests and local deploy (kind/minikube) | `feat/k8s` | kubernetes |
| 10 | CD: deploy to kind in CI and run OWASP ZAP DAST | `ci/deploy-dast` | ci, security, kubernetes |
| 11 | Documentation: complete README | `docs/readme` | docs |
| 12 | Bonus: deploy to a cloud service | `feat/cloud-deploy` | bonus |
| 13 | Final report and presentation | `docs/report` | docs |

## Acceptance criteria

**#1 Project setup**
- Repository created, `.gitignore`, README skeleton, issue list.
- GitHub Project board with To do / In progress / In review / Done.
- `main` protected: pull request required, status checks must pass.

**#2 Backend API**
- CRUD endpoints for tasks plus `/health`.
- Input validation (422 on bad payloads), 404 on missing tasks.
- Unit tests for every endpoint; `app/main.py` under 150 lines.

**#3 Dockerfile**
- Multi-stage build, slim base image, non-root user, `HEALTHCHECK`.
- `.dockerignore`; image runs with `docker run -p 8000:8000`.

**#4 CI build/test**
- GitHub Actions workflow on push and pull request.
- Runs ruff, pytest with coverage, and builds the Docker image.

**#5 Observability**
- `/metrics` with request count, latency histogram and error count.
- Structured JSON logs for each request and for errors, including the trace id.
- OpenTelemetry tracing exported over OTLP.

**#6 Compose stack**
- `docker compose up` starts API, Prometheus, Grafana and Jaeger.
- Grafana dashboard (request rate, p95 latency, errors) provisioned from the repo.

**#7 SAST**
- Semgrep and Bandit scan the code; Trivy scans the image.
- Reports uploaded as workflow artifacts.

**#8 Docker publish**
- Image pushed to Docker Hub on merge to `main`, tagged `latest` and the commit SHA.
- Credentials stored as GitHub secrets.

**#9 Kubernetes**
- Namespace, Deployment (2 replicas, probes, resource limits), Service, ConfigMap.
- Deploy steps documented for kind/minikube.

**#10 CD + DAST**
- CI creates a kind cluster, deploys the manifests and waits for rollout.
- OWASP ZAP scans the running API; report uploaded as an artifact.

**#11 README**
- Setup, local run, Docker, Compose, Kubernetes, API examples, CI badges.

**#12 Cloud (bonus)**
- Service reachable on a public URL.

**#13 Report**
- 1–2 page report: architecture, tools, observability, security, Kubernetes,
  lessons learned. Slides for a 10-minute presentation.
