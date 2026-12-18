# CLAUDE.md — DevOps project (Tasks API)

Individual university DevOps project: a small REST API taken end to end through
Git workflow, CI/CD, Docker, observability, security scanning and Kubernetes.

- Full plan, per-phase tasks, verify checks and evidence: **docs/ROADMAP.md**
- GitHub issues and acceptance criteria: **docs/ISSUES.md**
- Automated status check: **`.\scripts\verify.ps1`** (or `-Phase N`)

Grading: backend < 150 lines 10% · GitHub workflow (issues, PRs, peer review) 10% ·
CI/CD 15% · containerization (Dockerfile, image, Compose) 10% · observability 15% ·
security SAST + DAST 10% · Kubernetes 10% · report + presentation + Q&A 20%.

Machine: **Windows, PowerShell**. Give PowerShell commands (use `curl.exe`, not
the `curl` alias, when showing HTTP calls).

## Stack (agreed, do not change without asking)
Python 3.12 + FastAPI + Uvicorn · pytest + pytest-cov · ruff · Docker
(multi-stage, non-root) · Docker Compose · GitHub Actions · Docker Hub ·
Prometheus + Grafana · OpenTelemetry + Jaeger · JSON logs · Semgrep + Bandit +
Trivy (SAST) · OWASP ZAP (DAST) · kind (local + CI).

## Hard rules
1. `app/main.py` stays **under 150 lines**. Observability code goes in
   `app/observability.py`.
2. **One issue = one branch = one PR.** Never commit features to `main`.
   PR description contains `Closes #N`, a summary, and how it was tested.
3. Before every commit: `ruff check .` and `pytest` must pass.
4. Update README.md in the same PR as the feature it documents.
5. Never commit secrets (`.env`, tokens). Docker Hub credentials live only in
   GitHub secrets.

## No-invention rules (most important)
- **Never mark a task done without running its Verify check** from
  docs/ROADMAP.md in this session and seeing the expected output.
- Report the **actual command output** (or the relevant lines). If a check was
  not run, or could not run (tool missing, Docker not started, no network),
  say so explicitly and leave the box unchecked.
- Save the proof in `docs/evidence/` with the file name the roadmap gives.
  Screenshots must be taken by the user — ask for them, never fake them.
- Do not claim a CI run passed without `gh run list` / `gh run view` output.
- Do not invent versions, URLs, usernames or results. Ask when unknown.
- After each phase run `.\scripts\verify.ps1 -Phase N` and paste its summary.

## Workflow per phase (what `/next-phase` does)
1. Read docs/ROADMAP.md, find the first phase not ✅.
2. `git checkout main; git pull; git checkout -b <branch from roadmap>`.
3. Implement the tasks. Keep changes scoped to the phase.
4. Run the Verify checks; save evidence.
5. Update the roadmap checkboxes + status table (🟦 PR open).
6. Commit with a conventional message (`feat:`, `ci:`, `docs:`, `chore:`),
   push, open the PR with `gh pr create` (body: Closes #N, summary, test output).
7. Stop and report: what changed, verify output, what the user must do
   (screenshots, secrets, merge).
After the user merges: mark the phase ✅ on `main` in the next branch.

## Custom commands
- `/next-phase` — start the next unfinished phase following the workflow above
- `/verify [phase]` — run verify checks and report pass/fail with real output
- `/review-pr <number>` — review a PR (yours or a classmate's) constructively
- `/status` — summarize roadmap status vs. verify.ps1 results

## Current status (keep in sync with docs/ROADMAP.md)
- Phase 0 ✅: repo `marambouchrit/tasks-api-devops`, 13 issues, main protected
  (PR required, admins included), public Project board "Tasks API DevOps".
- Phase 1 ✅: merged via PR #14 (14 tests, 100% coverage, ruff clean).
- Phase 2 ✅: merged via PR #15 (multi-stage Dockerfile, non-root uid 10001, healthy).
- Phase 3 ✅: merged via PR #16; CI (lint-test, docker-build) green on main,
  both jobs are required checks.
- Phase 4 ✅: merged via PR #17 (metrics, JSON logs, OTel tracing; 19 tests).
- Phase 5 ✅: merged via PR #18 (compose: api, prometheus v3.16.0, grafana 13.3.2,
  jaeger 2.23.0; dashboard; scripts/load.ps1).
  Note: Jaeger 2.23 query API is /api/v3/... (old /api/services returns 404).
- Phase 6 ✅: merged via PR #19. CI jobs `sast` (bandit 1.9.4, semgrep 1.190.0)
  and `image-scan` (trivy-action v0.36.0, fails on CRITICAL); 0 CRITICAL, 0 fixable.
  Note: don't pip install semgrep into .venv, it bumps pinned OpenTelemetry deps.
- Phase 7 ✅: merged via PR #20. Job `publish` (push to main only) pushes
  `marambouchrit/tasks-api:latest` + `:<sha>`; run on main green, docker pull OK.
- Phase 8 ✅: merged via PR #21. k8s/ manifests (ns with PSA restricted, configmap,
  2-replica deployment, ClusterIP svc 80→8000), kind config in `k8s/kind/` (not k8s/,
  so `kubectl apply -f k8s/` skips it). Apply namespace.yaml first.
  Note: local port 8080 is taken by Oracle TNS listener → port-forward 8081.
- Phase 9 ✅: merged via PR #22, run 50387380238 on main 7/7 green. Jobs `deploy` + `dast` (composite action .github/actions/kind-deploy,
  helm/kind-action v1.15.2, zaproxy/action-api-scan v0.10.0, fail_action true).
  CI renders image `tasks-api:ci` + pullPolicy Never BEFORE apply (set image after
  apply lost the image: same ID as Docker Hub :latest). ZAP 2 WARN fixed in
  app/security.py → 120 PASS. publish now needs deploy + dast.
- Phase 10 ✅: review received from Azza-chr on PR #26 (2 points, answered and
  resolved); review given by the user on Azza-chr/devops-project#28.
  Evidence 10-review-given.txt (API export), 10-review-received.png.
- Phase 11 ✅: merged via PR #27. README rewritten top (badges, Mermaid architecture,
  contents), PowerShell API examples, every command run (11-readme-commands.txt).
  Run 50409434327 on main 8/8 green.
- Phase 12 ✅: merged via PR #24. Render free Web Service from the Docker Hub image,
  PORT=8000, health check /health, URL https://tasks-api-l7w3.onrender.com. CI job
  `deploy-cloud` (after publish, main only) calls secret RENDER_DEPLOY_HOOK_URL
  with imgURL=<image>:<sha>; green on main (run 50398572610).
  Follow-up #25 ✅ (PR #26): GIT_SHA build arg → GET /version; deploy-cloud waits
  until /version == github.sha (run 50405983019 green).
