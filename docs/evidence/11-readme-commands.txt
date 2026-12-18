README commands tested on Windows 11 / PowerShell 5.1, 2026-12-19 (branch docs/readme).
Results below are copied from the real command output.

Run locally + tests
  pip install -r requirements-dev.txt        -> exit 0
  pytest --cov=app --cov-report=term-missing -> 27 passed, TOTAL 99%
  ruff check .                               -> All checks passed!
  uvicorn app.main:app --port 8001           -> /docs HTTP 200, /version {"version":"1.0.0","commit":"dev"}
  (port 8001 because the Compose stack uses 8000)

API examples (PowerShell)
  Invoke-RestMethod POST /tasks              -> {"title":"Buy milk","description":"2 litres","done":false,"id":1}
  curl.exe /tasks, /tasks/1, ?done=false     -> the task listed / returned
  Invoke-RestMethod PUT /tasks/1             -> {"title":"Buy milk","description":"2 litres","done":true,"id":1}
  curl.exe -i -X DELETE /tasks/1             -> HTTP/1.1 204 No Content
  curl.exe -i /tasks/1                       -> HTTP/1.1 404 Not Found

Docker (container published on 8001 instead of 8000)
  docker build -t tasks-api:local .          -> sha256:69bea45f5e5c...
  /health                                    -> {"status":"ok"}
  docker exec tasks-api whoami               -> app
  docker inspect ... Health.Status           -> healthy
  /metrics                                   -> http_requests_total{method="GET",path="/health",status="200"} 2.0
  docker logs tasks-api                      -> JSON log line ("level": "INFO", "message": "request", ...)
  docker pull marambouchrit/tasks-api:latest -> OK, /health {"status":"ok"}

CI commands
  gh run list --workflow ci.yml --limit 3    -> runs listed
  gh run download 50398572610 -n coverage-report / sast-reports / trivy-report / zap-report
                                             -> coverage.xml, pytest-report.xml / bandit-report.json,
                                                semgrep-report.json / trivy-report.json /
                                                report_html.html, report_json.json, report_md.md

Observability (Docker Compose)
  docker compose up -d --build               -> 4 containers started
  docker compose ps                          -> api, grafana, jaeger, prometheus: running
  .\scripts\load.ps1 -Rounds 5               -> 200: 20, 201: 5, 204: 5, 404: 5, 422: 1
  (the first try right after "up" failed because the API was still starting;
   README now says to wait for /health first)

SAST (local)
  bandit -r app                              -> exit 0, no issues
  pipx run semgrep scan --config p/python app -> Ran 151 rules on 4 files: 0 findings.

Kubernetes (kind)
  kind delete cluster + kind create cluster --name devops --config k8s/kind/kind-config.yaml -> OK
  kubectl apply -f k8s/namespace.yaml; kubectl apply -f k8s/ -> created
  kubectl -n tasks-api rollout status        -> deployment "tasks-api" successfully rolled out
  kubectl -n tasks-api get pods              -> 2 pods 1/1 Running
  port-forward svc/tasks-api 8081:80         -> /health {"status":"ok"},
                                                /version {"version":"1.0.0","commit":"ac2ab81ba1bf5498b52a94978af47acc271619ad"}
  (8081 because 8080 is taken on this machine; the README explains this)

Cloud (Render)
  /health   -> {"status":"ok"}
  /version  -> {"version":"1.0.0","commit":"ac2ab81ba1bf5498b52a94978af47acc271619ad"}
  /tasks    -> []
  /docs     -> HTTP 200

Badges (shields.io answered)
  docker pulls: 305 | image size: 67.3 MiB | live: tasks-api-l7w3.onrender.com

Not run
  docker compose down    -> not run, to keep the running Compose stack up
  Linux/macOS variants (source .venv/bin/activate, bash curl) -> no Linux machine here
