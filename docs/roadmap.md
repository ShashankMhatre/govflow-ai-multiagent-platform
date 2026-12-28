# Roadmap

## v0.1 — delivered local baseline

- Seven sequential specialist stages, two human checkpoints, persistent SQL context.
- Fictional permit reference API and deterministic golden-contract evaluation.
- Local JWT role/ownership rules and static advisory policy gates.
- Read-only MCP registry and local protocol smoke check.
- Optional integration code and deployment templates.

## v0.2 — validate real infrastructure

- Install and lock compatible Microsoft Agent Framework/provider/MCP versions; run Azure inference with synthetic data.
- Test PostgreSQL and Redis across app restarts in Compose and verify multi-worker contention.
- Validate OIDC with an authorized test tenant, Azure Workload Identity and OTLP collector.
- Run GitHub Actions, SonarQube quality gates and container scans in GitHub.
- Expand golden datasets to multiple scenarios; measure semantic correctness, latency and cost with real model output.

## v0.3 — release engineering

- Harden schema validation and prompt injection defenses.
- Add durable queue, retry policies, cancellation, immutable artifacts and correlation IDs.
- Design isolated ephemeral code-sandbox execution with no secrets/network and strict CPU/memory/time limits.
- Add candidate-specific test execution, resource isolation, SBOM, signed images, rollback and approval evidence.
- Validate Kubernetes and Terraform in authorized non-production environments; add managed databases, private networking and identity.

No future milestone is represented as completed.
