# Git Branching and CI/CD Workflow Standard

- **Document ID:** `eng_git_ci_workflow`
- **Department:** Engineering
- **Owner:** Platform Engineering
- **Version:** 2.8
- **Last Updated:** 2026-10-03

## Trunk-Based Development Model

All NovaGrid repositories follow trunk-based development targeting a green 'main' branch at all times. Long-lived feature branches exceeding 5 business days require feature flags via LaunchDarkly.

### Pull Request and Review Policies

- Branch naming format: '<team>/<linear-id>-<kebab-summary>' (e.g., 'rag/ENG-1420-chunk-overlap').
- Keep pull requests under 400 changed lines excluding lockfiles and generated snapshots.
- Standard PRs require 1 CODEOWNERS approval; changes to 'auth/', 'billing/', or 'infra/' require 2 approvals including 1 Staff+ engineer or SecOps reviewer. Intern PRs always require mentor sign-off.

## CI/CD Pipeline Stages and SLA Targets

| Pipeline Stage | Checks Executed | Runtime SLA | Merge / Deploy Gate |
| --- | --- | --- | --- |
| 1. Lint & Typecheck | ruff check, mypy --strict, eslint | <= 2 minutes | Blocking on PR |
| 2. Unit Tests | pytest -n auto (min 80% diff coverage) | <= 6 minutes | Blocking on PR |
| 3. Integration Suite | Testcontainers PG16 + Redis migrations | <= 10 minutes | Blocking on merge queue |
| 4. Container Security | Trivy CVE scan + CycloneDX SBOM | <= 3 minutes | Blocks Critical/High CVEs |
| 5. Progressive Canary | Argo Rollouts 5% -> 25% -> 100% | 15 minutes | Auto-rollback on 5xx > 0.5% |

## Production Change Windows and Rollbacks

Non-emergency production deployments freeze on Fridays after 2:00 PM PT and during major US/EU public holidays. Automated Argo Rollouts aborts and reverts any canary whose 5xx error rate exceeds 0.5% or P99 latency rises 40% over 3 consecutive minutes.
