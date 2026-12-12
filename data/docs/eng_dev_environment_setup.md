# Developer Environment Setup Guide

- **Document ID:** `eng_dev_environment_setup`
- **Department:** Engineering
- **Owner:** Developer Productivity
- **Version:** 3.0
- **Last Updated:** 2026-09-15

## Core Local Toolchain

All NovaGrid software engineers, interns, and technical product staff standardize on reproducible local tooling managed via Homebrew, uv, and container runtimes.

### Required Versions and Package Policy

- Python: Python 3.13 managed exclusively through 'uv' (>= 0.12.0). Never run global 'pip install'; always use 'uv add' and commit 'uv.lock'.
- Node.js: Node 22 LTS managed via 'fnm' with pnpm 9.x for frontend monorepos.
- Containers & Infra: OrbStack or Docker Desktop 4.35+, Terraform 1.9+, and kubectl 1.31+.

## Source Control and Local Secrets

Workstations connect to GitHub Enterprise via hardware-backed SSH authentication.

### Commit Signing and Secret Management

- Generate an Ed25519 SSH key or YubiKey resident FIDO2 SSH key and enable mandatory commit signing ('git config --global commit.gpgsign true').
- Pull non-production API keys using 'novacli secrets pull --env dev' (uses short-lived 8-hour HashiCorp Vault leases).
- Production secrets or customer database dumps must never exist on local developer laptops.

## Running the Local Integration Stack

Run 'docker compose up -d postgres redis localstack' from the monorepo root. Seeded local fixtures load synthetic tenant 'tenant_dev_001' on PostgreSQL port 5432.
