# Creates the project labels and issues on GitHub.
# Requires the GitHub CLI (https://cli.github.com) and `gh auth login`.
# Run from the repository root:  .\scripts\create_issues.ps1

$labels = @{
    "setup"         = "ededed"
    "backend"       = "1d76db"
    "docker"        = "0e8a16"
    "ci"            = "5319e7"
    "observability" = "fbca04"
    "security"      = "d93f0b"
    "kubernetes"    = "006b75"
    "docs"          = "c5def5"
    "bonus"         = "f9d0c4"
}
foreach ($name in $labels.Keys) {
    gh label create $name --color $labels[$name] --force | Out-Null
}

$issues = @(
    @("Project setup: repo skeleton, board, branch protection", "setup"),
    @("Backend: Tasks CRUD API with unit tests", "backend"),
    @("Containerize the API with a Dockerfile", "docker"),
    @("CI: lint, test and build on every pull request", "ci"),
    @("Observability: Prometheus metrics, JSON logs, OpenTelemetry tracing", "observability"),
    @("Docker Compose stack: API, Prometheus, Grafana, Jaeger + dashboard", "docker,observability"),
    @("SAST: Semgrep, Bandit and Trivy in CI", "security,ci"),
    @("Publish the Docker image to Docker Hub from CI", "ci,docker"),
    @("Kubernetes manifests and local deploy (kind/minikube)", "kubernetes"),
    @("CD: deploy to kind in CI and run OWASP ZAP DAST", "ci,security,kubernetes"),
    @("Documentation: complete README", "docs"),
    @("Bonus: deploy to a cloud service", "bonus"),
    @("Final report and presentation", "docs")
)

foreach ($issue in $issues) {
    $body = "See docs/ISSUES.md for the acceptance criteria."
    gh issue create --title $issue[0] --label $issue[1] --body $body
}
