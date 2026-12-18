# Roadmap — Tasks API DevOps project

Each phase = one GitHub issue = one branch = one pull request.
A phase is **done only when every "Verify" check passes and its evidence file
exists**. Status is tracked in the table below and must match reality:
run `.\scripts\verify.ps1` to check it.

Legend: ⬜ not started · 🟨 in progress · 🟦 PR open · ✅ merged and verified

| Phase | Issue | Branch | Status |
|---|---|---|---|
| 0 Setup | #1 | `main` | ✅ |
| 1 Backend API | #2 | `feat/backend-api` | ✅ merged (PR #14) |
| 2 Dockerfile | #3 | `feat/dockerfile` | ✅ merged (PR #15) |
| 3 CI build/test | #4 | `ci/build-test` | ✅ merged (PR #16) |
| 4 Observability | #5 | `feat/observability` | ✅ merged (PR #17) |
| 5 Compose stack | #6 | `feat/compose-stack` | ✅ merged (PR #18) |
| 6 SAST | #7 | `ci/sast` | ✅ merged (PR #19) |
| 7 Docker Hub publish | #8 | `ci/docker-publish` | ✅ merged (PR #20) |
| 8 Kubernetes | #9 | `feat/k8s` | ✅ merged (PR #21) |
| 9 CD + DAST | #10 | `ci/deploy-dast` | ✅ merged (PR #22) |
| 10 Peer review | — | — | ✅ done (review on PR #26, given on Azza-chr#28) |
| 11 README | #11 | `docs/readme` | ⬜ |
| 12 Cloud (bonus) | #12, #25 | `feat/cloud-deploy`, `feat/version-endpoint` | ✅ merged (PR #24); #25 🟦 PR open |
| 13 Report + slides | #13 | `docs/report` | ⬜ |

## Prerequisites (on your machine)

| Tool | Install (PowerShell) | Check |
|---|---|---|
| Python 3.12+ | `winget install Python.Python.3.12` | `python --version` |
| Git | `winget install Git.Git` | `git --version` |
| GitHub CLI | `winget install GitHub.cli` then `gh auth login` | `gh auth status` |
| Docker Desktop | `winget install Docker.DockerDesktop` | `docker version` |
| kind | `winget install Kubernetes.kind` | `kind version` |
| kubectl | `winget install Kubernetes.kubectl` | `kubectl version --client` |

Accounts: GitHub, Docker Hub (create an access token: Account settings →
Personal access tokens).

---

## Phase 0 — Project setup (#1)
**Tasks**
- [x] `git init -b main`; commit skeleton only: `.gitignore`, `README.md`,
      `CLAUDE.md`, `.claude/`, `docs/`, `scripts/`, `pyproject.toml`
- [x] Create GitHub repo (empty) and push `main` — created as `marambouchrit/tasks-api-devops`
- [x] Run `.\scripts\create_issues.ps1` (13 issues + labels)
- [x] Create a GitHub Project board (To do / In progress / In review / Done), add all issues
- [x] Protect `main`: require pull request before merging (+ status checks after Phase 3)

**Verify**
- `git log --oneline main` shows the skeleton commit
- `gh repo view --json url` returns the repo URL
- `gh issue list --state all --limit 20` lists 13 issues
- `gh api repos/{owner}/{repo}/branches/main/protection` does not return 404

**Evidence:** `docs/evidence/00-board.png` (screenshot of the project board)

## Phase 1 — Backend API (#2)
**Tasks**
- [x] Branch `feat/backend-api` with `app/`, `tests/`, requirements files
- [x] venv + `pip install -r requirements-dev.txt`
- [x] All tests pass, lint clean, `app/main.py` < 150 lines
- [x] PR "Closes #2", merged (PR #14)

**Verify**
- `pytest --cov=app` → all passed, coverage ≥ 90%
- `ruff check .` → "All checks passed!"
- `(Get-Content app/main.py).Count` → less than 150

**Evidence:** `docs/evidence/01-pytest.txt` (pytest output), `docs/evidence/01-pr-merged.png`

## Phase 2 — Dockerfile (#3)
**Tasks**
- [x] Multi-stage `Dockerfile` on `python:3.12-slim`, deps installed in builder stage
- [x] Non-root user, `EXPOSE 8000`, `HEALTHCHECK` calling `/health`
- [x] `.dockerignore` (venv, tests cache, .git, docs)
- [x] README "Docker" section

**Verify**
- `docker build -t tasks-api:local .` succeeds
- `docker run -d -p 8000:8000 --name tasks-api tasks-api:local` then
  `curl http://localhost:8000/health` → `{"status":"ok"}`
- `docker exec tasks-api whoami` → not `root`
- `docker inspect --format "{{.State.Health.Status}}" tasks-api` → `healthy`

**Evidence:** `docs/evidence/02-docker.txt` (build summary + health output)

## Phase 3 — CI: lint, test, build (#4)
**Tasks**
- [x] `.github/workflows/ci.yml` on `push` and `pull_request`
- [x] Jobs: `lint-test` (ruff, pytest + coverage report artifact), `docker-build`
- [x] Add CI badge to README; make CI a required status check on `main`

**Verify**
- `gh run list --workflow ci.yml --limit 1` → status `completed`, conclusion `success`
- PR page shows green checks

**Evidence:** `docs/evidence/03-ci-green.png` (screenshot), `docs/evidence/03-ci-run.txt` (gh output)

## Phase 4 — Observability in code (#5)
**Tasks**
- [x] `app/observability.py` (keeps `main.py` < 150 lines)
- [x] Metrics with `prometheus_client`: `http_requests_total{method,path,status}`,
      `http_request_duration_seconds` histogram, `http_errors_total`; `GET /metrics`
- [x] JSON logs for each request (method, path, status, duration_ms, trace_id)
      and for unhandled errors (with stack trace)
- [x] OpenTelemetry: FastAPI instrumentation, OTLP exporter, endpoint from
      `OTEL_EXPORTER_OTLP_ENDPOINT`, service name `tasks-api`; disabled cleanly
      when no endpoint is set (tests must not need Jaeger)
- [x] Tests for `/metrics` and for log format

**Verify**
- `pytest` passes; `(Get-Content app/main.py).Count` < 150
- `curl http://localhost:8000/metrics` contains `http_requests_total`
- Console shows one JSON line per request including `trace_id`

**Evidence:** `docs/evidence/04-metrics.txt`, `docs/evidence/04-logs.txt`

## Phase 5 — Docker Compose stack (#6)
**Tasks**
- [x] `docker-compose.yml`: `api`, `prometheus`, `grafana`, `jaeger`
- [x] `observability/prometheus.yml` scraping `api:8000/metrics`
- [x] Grafana provisioning: Prometheus datasource + dashboard JSON
      (request rate, p95 latency, error rate)
- [x] `scripts/load.ps1` to generate traffic for the demo
- [x] README "Observability" section with URLs

**Verify**
- `docker compose up -d` → `docker compose ps` shows 4 services running
- http://localhost:9090/targets → api target **UP**
- http://localhost:3000 → dashboard shows data after running the load script
- http://localhost:16686 → traces for service `tasks-api`

**Evidence:** `docs/evidence/05-grafana.png`, `05-jaeger.png`, `05-prom-targets.png` (screenshots), `05-stack.txt` (command output)

## Phase 6 — SAST (#7)
**Tasks**
- [x] CI job `sast`: Semgrep (`p/python` ruleset), Bandit (`-r app -f json`)
- [x] CI job `image-scan`: Trivy on the built image (fail on CRITICAL)
- [x] Reports uploaded as artifacts; findings fixed or justified in README
      (Dockerfile: `apt-get upgrade` + pip removed → 270 to 198 vulns, 0 CRITICAL, 0 fixable left)

**Verify**
- `gh run list --workflow ci.yml --limit 1` → success
- `gh run download <run-id>` contains bandit, semgrep and trivy reports

**Evidence:** `docs/evidence/06-sast/` (the three reports + `06-ci-run.txt`)

## Phase 7 — Publish to Docker Hub (#8)
**Tasks**
- [x] GitHub secrets `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` (`gh secret list` shows both)
- [x] Job `publish` on push to `main` only: tags `latest` and `${{ github.sha }}`
      (run 50179643053 on `main` green incl. `publish`; clean `docker pull`
      of both tags works → `07-dockerhub-pull.txt`)
- [x] README: `docker pull marambouchrit/tasks-api`

**Verify**
- `gh secret list` shows both secrets
- `docker pull <user>/tasks-api:latest` succeeds from a clean machine/cache

**Evidence:** `docs/evidence/07-dockerhub.png`

## Phase 8 — Kubernetes (#9)
**Tasks**
- [x] `k8s/namespace.yaml`, `configmap.yaml`, `deployment.yaml`
      (2 replicas, liveness/readiness on `/health`, requests/limits,
      `prometheus.io/scrape` annotations, non-root securityContext),
      `service.yaml`
- [x] `k8s/kind/kind-config.yaml` (subfolder so `kubectl apply -f k8s/` skips it);
      README "Kubernetes" section

**Verify**
- `kind create cluster --name devops --config k8s/kind/kind-config.yaml`
- `kubectl apply -f k8s/namespace.yaml; kubectl apply -f k8s/` then
  `kubectl -n tasks-api rollout status deploy/tasks-api` → successfully rolled out
- `kubectl -n tasks-api get pods` → 2/2 Running
- `kubectl -n tasks-api port-forward svc/tasks-api 8080:80` +
  `curl http://localhost:8080/health` → ok
  (8081 used locally: 8080 is taken by an Oracle TNS listener)

**Evidence:** `docs/evidence/08-k8s.txt` (get pods/svc output)

## Phase 9 — CD to kind + DAST (#10)
**Tasks**
- [x] CI job `deploy`: `helm/kind-action`, `kind load docker-image`, `kubectl apply`, rollout status
      (shared steps in `.github/actions/kind-deploy/`; CI deploys the image of the commit)
- [x] Job `dast`: port-forward, OWASP ZAP API scan against `/openapi.json`
- [x] Upload ZAP HTML report as artifact; fix or document findings
      (2 WARN fixed with security headers in `app/security.py` → 120 PASS, 0 WARN, 0 FAIL)

**Verify**
- [x] Latest workflow run on `main`: all jobs green, including `deploy` and `dast`
      (run 50387380238 after merging PR #22: 7/7 green incl. `publish` → `09-pipeline.png`)
- [x] Artifact `zap-report` downloadable (`gh run download 50384324419 -n zap-report`)

**Evidence:** `docs/evidence/09-zap-report.html`, `09-ci-run.txt`, `09-pipeline.png`

## Phase 10 — Peer review
**Tasks**
- [x] Add a classmate as reviewer on at least one PR; review at least one of theirs
      (Azza-chr reviewed PR #26; I reviewed Azza-chr/devops-project#28)
- [x] Comments are specific, constructive, respectful (what, why, suggestion)
      (file + line, labelled suggestion/question, code suggestion for the missing test)
- [x] Respond to and resolve review comments on your PR (2 replies, line comment resolved)

**Verify**
- `gh pr list --state all --search "reviewed-by:@me"` (your reviews) and the PR page of yours shows a classmate review

**Evidence:** `docs/evidence/10-review-given.txt` (exported from the GitHub API), `10-review-received.png`

## Phase 11 — README (#11)
- [ ] No "_(coming)_" left; badges; architecture diagram; every command tested

**Verify:** `Select-String -Path README.md -Pattern "coming"` → no matches

## Phase 12 — Cloud deploy (bonus, #12)
- [x] Deploy the Docker Hub image to a cloud service; public URL in README
      (Render free Web Service from the Docker Hub image: https://tasks-api-l7w3.onrender.com)
- [x] CI job `deploy-cloud` after `publish`: Render deploy hook with this commit's image tag
      (run 50398572610 on `main` green, once the secret `RENDER_DEPLOY_HOOK_URL` was set)
- [ ] Follow-up #25 (`feat/version-endpoint`): `GET /version` + `deploy-cloud` waits until
      the public URL runs this commit (PR kept open for the Phase 10 classmate review)

**Verify:** `curl https://<public-url>/health` → ok
(`curl.exe https://tasks-api-l7w3.onrender.com/health` → `{"status":"ok"}` → `docs/evidence/12-cloud.txt`)

## Phase 13 — Report + presentation (#13)
- [ ] `docs/report.md` (1–2 pages): architecture, tools, observability, security,
      Kubernetes, lessons learned, with evidence screenshots
- [ ] Slides for 10 minutes + demo script; prepare Q&A answers

**Verify:** report exists and every evidence file it references exists
