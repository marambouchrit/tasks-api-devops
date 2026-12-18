<#
.SYNOPSIS
  Checks each roadmap phase against real files and command results.
.EXAMPLE
  .\scripts\verify.ps1              # all phases, static checks + tests
  .\scripts\verify.ps1 -Phase 2     # one phase
  .\scripts\verify.ps1 -Runtime     # also docker build / compose / kubectl checks
#>
param(
    [int]$Phase = -1,
    [switch]$Runtime
)

$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$results = New-Object System.Collections.Generic.List[object]

function Add-Result([int]$p, [string]$check, [string]$status, [string]$detail = '') {
    $results.Add([pscustomobject]@{ Phase = $p; Check = $check; Result = $status; Detail = $detail })
}
function Should-Run([int]$n) { return ($Phase -lt 0 -or $Phase -eq $n) }
function Has-Command([string]$name) { return [bool](Get-Command $name -ErrorAction SilentlyContinue) }

function Check-File([int]$p, [string]$path) {
    if (Test-Path $path) { Add-Result $p "file $path" 'PASS' }
    else { Add-Result $p "file $path" 'FAIL' 'missing' }
}

function Check-Contains([int]$p, [string]$path, [string]$pattern, [string]$label) {
    if (-not (Test-Path $path)) { Add-Result $p $label 'FAIL' "$path missing"; return }
    $content = Get-Content $path -Raw
    if ($content -match $pattern) { Add-Result $p $label 'PASS' }
    else { Add-Result $p $label 'FAIL' "pattern '$pattern' not found in $path" }
}

function Check-Workflows([int]$p, [string]$pattern, [string]$label) {
    $files = Get-ChildItem .github/workflows -Include *.yml, *.yaml -Recurse -ErrorAction SilentlyContinue
    if (-not $files) { Add-Result $p $label 'FAIL' 'no workflow files'; return }
    $all = ($files | ForEach-Object { Get-Content $_.FullName -Raw }) -join "`n"
    if ($all -match $pattern) { Add-Result $p $label 'PASS' }
    else { Add-Result $p $label 'FAIL' "pattern '$pattern' not in workflows" }
}

function Check-Command([int]$p, [string]$label, [scriptblock]$block) {
    $output = & $block 2>&1 | Out-String
    if ($LASTEXITCODE -eq 0) { Add-Result $p $label 'PASS' }
    else {
        $tail = ($output.Trim() -split "`n" | Select-Object -Last 3) -join ' | '
        Add-Result $p $label 'FAIL' $tail
    }
}

function Check-Evidence([int]$p, [string[]]$paths) {
    foreach ($e in $paths) {
        if (Test-Path "docs/evidence/$e") { Add-Result $p "evidence $e" 'PASS' }
        else { Add-Result $p "evidence $e" 'WARN' 'not saved yet' }
    }
}

function Check-MainLines([int]$p) {
    if (-not (Test-Path app/main.py)) { Add-Result $p 'app/main.py < 150 lines' 'FAIL' 'missing'; return }
    $n = (Get-Content app/main.py).Count
    if ($n -lt 150) { Add-Result $p 'app/main.py < 150 lines' 'PASS' "$n lines" }
    else { Add-Result $p 'app/main.py < 150 lines' 'FAIL' "$n lines" }
}

$py = if (Test-Path .venv/Scripts/python.exe) { '.venv/Scripts/python.exe' }
      elseif (Test-Path .venv/bin/python) { '.venv/bin/python' }
      else { 'python' }
$hasGh = (Has-Command gh)
$hasDocker = (Has-Command docker)

# ---------------- Phase 0: setup ----------------
if (Should-Run 0) {
    if (Test-Path .git) { Add-Result 0 'git repository' 'PASS' } else { Add-Result 0 'git repository' 'FAIL' 'run git init -b main' }
    $remote = git remote get-url origin 2>$null
    if ($remote) { Add-Result 0 'remote origin' 'PASS' $remote } else { Add-Result 0 'remote origin' 'FAIL' 'no origin remote' }
    if ($hasGh -and $remote) {
        $count = (gh issue list --state all --limit 100 --json number 2>$null | ConvertFrom-Json).Count
        if ($count -ge 13) { Add-Result 0 'GitHub issues >= 13' 'PASS' "$count issues" }
        else { Add-Result 0 'GitHub issues >= 13' 'FAIL' "$count issues" }
    } else { Add-Result 0 'GitHub issues >= 13' 'SKIP' 'gh not installed or no remote' }
    Check-Evidence 0 @('00-board.png')
}

# ---------------- Phase 1: backend ----------------
if (Should-Run 1) {
    Check-File 1 app/main.py
    Check-File 1 tests/test_api.py
    Check-MainLines 1
    Check-Command 1 'ruff check' { & $py -m ruff check . }
    Check-Command 1 'pytest (coverage >= 90%)' { & $py -m pytest -q --cov=app --cov-fail-under=90 }
    Check-Evidence 1 @('01-pytest.txt')
}

# ---------------- Phase 2: Dockerfile ----------------
if (Should-Run 2) {
    Check-File 2 .dockerignore
    Check-Contains 2 Dockerfile '(?im)^FROM .+ AS ' 'multi-stage build'
    Check-Contains 2 Dockerfile '(?im)^USER ' 'non-root USER'
    Check-Contains 2 Dockerfile '(?im)^HEALTHCHECK ' 'HEALTHCHECK'
    if ($Runtime -and $hasDocker) { Check-Command 2 'docker build' { docker build -q -t tasks-api:verify . } }
    elseif ($Runtime) { Add-Result 2 'docker build' 'SKIP' 'docker not installed' }
    Check-Evidence 2 @('02-docker.txt')
}

# ---------------- Phase 3: CI ----------------
if (Should-Run 3) {
    Check-File 3 .github/workflows/ci.yml
    Check-Workflows 3 'pytest' 'CI runs pytest'
    Check-Workflows 3 'ruff' 'CI runs ruff'
    Check-Workflows 3 'docker' 'CI builds image'
    if ($hasGh) {
        $run = gh run list --workflow ci.yml --branch main --limit 1 --json conclusion 2>$null | ConvertFrom-Json
        if ($run -and $run[0].conclusion -eq 'success') { Add-Result 3 'latest CI run on main' 'PASS' }
        else { Add-Result 3 'latest CI run on main' 'FAIL' 'no successful run found' }
    } else { Add-Result 3 'latest CI run on main' 'SKIP' 'gh not installed' }
    Check-Evidence 3 @('03-ci-green.png')
}

# ---------------- Phase 4: observability ----------------
if (Should-Run 4) {
    Check-File 4 app/observability.py
    Check-MainLines 4
    Check-Contains 4 requirements.txt 'prometheus' 'prometheus client dependency'
    Check-Contains 4 requirements.txt 'opentelemetry' 'opentelemetry dependency'
    Check-Contains 4 app/observability.py 'http_requests_total' 'request counter metric'
    Check-Contains 4 app/observability.py 'trace_id' 'trace_id in logs'
    Check-Command 4 'pytest' { & $py -m pytest -q }
    Check-Evidence 4 @('04-metrics.txt', '04-logs.txt')
}

# ---------------- Phase 5: compose ----------------
if (Should-Run 5) {
    foreach ($svc in 'prometheus', 'grafana', 'jaeger') {
        Check-Contains 5 docker-compose.yml $svc "compose service $svc"
    }
    Check-File 5 observability/prometheus.yml
    $dash = Get-ChildItem observability -Recurse -Filter *.json -ErrorAction SilentlyContinue
    if ($dash) { Add-Result 5 'Grafana dashboard JSON' 'PASS' $dash[0].Name } else { Add-Result 5 'Grafana dashboard JSON' 'FAIL' 'none under observability/' }
    if ($Runtime -and $hasDocker) { Check-Command 5 'docker compose config' { docker compose config -q } }
    Check-Evidence 5 @('05-grafana.png', '05-jaeger.png', '05-prom-targets.png')
}

# ---------------- Phase 6: SAST ----------------
if (Should-Run 6) {
    Check-Workflows 6 'semgrep' 'Semgrep in CI'
    Check-Workflows 6 'bandit' 'Bandit in CI'
    Check-Workflows 6 'trivy' 'Trivy in CI'
    if (Test-Path docs/evidence/06-sast) { Add-Result 6 'evidence 06-sast/' 'PASS' } else { Add-Result 6 'evidence 06-sast/' 'WARN' 'not saved yet' }
}

# ---------------- Phase 7: Docker Hub ----------------
if (Should-Run 7) {
    Check-Workflows 7 'docker/login-action' 'Docker Hub login in CI'
    Check-Workflows 7 'DOCKERHUB_TOKEN' 'uses DOCKERHUB_TOKEN secret'
    if ($hasGh) {
        $secrets = gh secret list 2>$null | Out-String
        if ($secrets -match 'DOCKERHUB_TOKEN' -and $secrets -match 'DOCKERHUB_USERNAME') { Add-Result 7 'GitHub secrets set' 'PASS' }
        else { Add-Result 7 'GitHub secrets set' 'FAIL' 'DOCKERHUB_USERNAME / DOCKERHUB_TOKEN missing' }
    } else { Add-Result 7 'GitHub secrets set' 'SKIP' 'gh not installed' }
    Check-Evidence 7 @('07-dockerhub.png')
}

# ---------------- Phase 8: Kubernetes ----------------
if (Should-Run 8) {
    foreach ($f in 'namespace', 'deployment', 'service', 'configmap') { Check-File 8 "k8s/$f.yaml" }
    Check-Contains 8 k8s/deployment.yaml 'livenessProbe' 'liveness probe'
    Check-Contains 8 k8s/deployment.yaml 'readinessProbe' 'readiness probe'
    Check-Contains 8 k8s/deployment.yaml 'limits' 'resource limits'
    if ($Runtime -and (Has-Command kubectl)) { Check-Command 8 'kubectl dry-run' { kubectl apply --dry-run=client -f k8s/ } }
    Check-Evidence 8 @('08-k8s.txt')
}

# ---------------- Phase 9: CD + DAST ----------------
if (Should-Run 9) {
    Check-Workflows 9 'kind' 'kind cluster in CI'
    Check-Workflows 9 'kubectl' 'kubectl deploy in CI'
    Check-Workflows 9 '(?i)zap' 'OWASP ZAP in CI'
    Check-Evidence 9 @('09-zap-report.html', '09-pipeline.png')
}

# ---------------- Phase 10: peer review ----------------
if (Should-Run 10) {
    # review given: exported from the GitHub API (gh api .../pulls/<n>/reviews)
    Check-Evidence 10 @('10-review-given.txt', '10-review-received.png')
}

# ---------------- Phase 11: README ----------------
if (Should-Run 11) {
    if (Select-String -Path README.md -Pattern '\(coming\)' -Quiet) { Add-Result 11 'README complete' 'FAIL' '"(coming)" sections remain' }
    else { Add-Result 11 'README complete' 'PASS' }
}

# ---------------- Phase 12: cloud ----------------
if (Should-Run 12) {
    $cloudUrl = 'https://tasks-api-l7w3.onrender.com'
    Check-Workflows 12 'RENDER_DEPLOY_HOOK_URL' 'Render deploy hook in CI'
    Check-Contains 12 README.md ([regex]::Escape($cloudUrl)) 'public URL in README'
    # Free Render instances sleep when idle: allow ~1 min to wake up
    Check-Command 12 "public URL /health ($cloudUrl)" { curl.exe -fsS -m 90 "$cloudUrl/health" }
    Check-Evidence 12 @('12-cloud.txt')
}

# ---------------- Phase 13: report ----------------
if (Should-Run 13) {
    Check-File 13 docs/report.md
}

# ---------------- Summary ----------------
$results | Format-Table Phase, Result, Check, Detail -AutoSize -Wrap
$results | Group-Object Phase | ForEach-Object {
    $fail = @($_.Group | Where-Object Result -eq 'FAIL').Count
    $warn = @($_.Group | Where-Object Result -eq 'WARN').Count
    $state = if ($fail -gt 0) { 'NOT DONE' } elseif ($warn -gt 0) { 'DONE, evidence missing' } else { 'VERIFIED' }
    "Phase {0,-2} : {1}  ({2} fail, {3} warn)" -f $_.Name, $state, $fail, $warn
}
if (@($results | Where-Object Result -eq 'FAIL').Count -gt 0) { exit 1 } else { exit 0 }
