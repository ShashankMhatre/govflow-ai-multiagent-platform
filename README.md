# GovFlow AI — Multi-Agent Software Engineering Platform

An independent, open-source, public-sector-inspired engineering platform. GovFlow AI coordinates seven specialized agents through a bounded workflow to turn fictional service requirements into inspectable engineering artifacts with durable context, role-based access, human approvals and automated gates.

**Status:** v0.1.0 local MVP. Project inception: September 2025 (owner-reported). This initial public-ready implementation is a December 2026 snapshot; no prior commit history is asserted. Fictional service only; not affiliated with any government or employer.

## What works

| Capability | Implementation and evidence |
|---|---|
| Seven agents | Requirements, Architecture, Development, Security, Testing, Evaluation, Release; deterministic demo provider exercises the complete path |
| Human approvals | Independent reviewer after architecture and before marking release readiness; owner cannot self-approve; rejection is terminal |
| Durable shared context | SQLite tested across reopen; optional PostgreSQL backend and Redis change notifications configured |
| Access control | Explicit local JWT demo mode, expiry/audience/issuer checks, RBAC, object ownership; OIDC/JWKS integration configured |
| MCP | Read-only fictional permit contract server; stdio tool discovery and invocation tested |
| AI | Optional Microsoft Agent Framework + Azure OpenAI provider, separately configured; live integration not validated |
| Golden evaluation | 16 expected story, API route, control and test-case assertions, all passing for the deterministic scenario |
| DevSecOps | GitHub Actions workflow, pytest, Bandit, pip-audit, optional SonarQube quality gate, container smoke test configured |
| Infrastructure | Docker, Compose, Kubernetes and Terraform AKS scaffolding; infrastructure not provisioned |
| Observability | Optional OpenTelemetry FastAPI instrumentation and OTLP export; exporter not validated |

The benchmark measures **artifact coverage**, not LLM accuracy or production safety. Proposed AI-generated code is never executed by the orchestrator. Checked-in reference application code has real API tests, and release approval records readiness only; it does not deploy.

## Architecture

```mermaid
flowchart TD
    U[Developer] --> API[FastAPI / JWT and RBAC]
    API --> O[Central orchestrator]
    O <--> SQL[(Durable context and audit events)]
    SQL -. optional notifications .-> Redis[(Redis)]
    O --> A[Requirements]
    A --> B[Architecture]
    B --> C{Independent architecture approval}
    C -->|Approved| D[Development]
    C -->|Rejected| X[Rejected]
    D --> E[Security]
    E --> F{Static and advisory gate}
    F -->|Pass| G[Testing]
    F -->|Fail| Y[Blocked]
    G --> H[Evaluation]
    H --> I{Golden coverage gate}
    I -->|Pass| J[Release]
    I -->|Fail| Y
    J --> K{Independent release approval}
    K -->|Approved| L[Readiness approved]
    K -->|Rejected| X
    P[Demo or Azure Agent Framework provider] -. specialist calls .-> O
    M[Read-only fictional MCP contract] -. optional Azure architecture tool .-> P
```

## Quick start (no cloud or API key required)

Prerequisites: Python 3.12 and pip. From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate    # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
python -m pytest -q
python tools/run_demo.py
```

Expected demo:
```text
Checkpoint 1: architecture_approval
Checkpoint 2: release_approval
Golden coverage: 16/16 (100%)
Final: approved
Deployment: not triggered
```

A run-specific evidence report is written to `artifacts/demo-report.json` (gitignored). See [verified local evidence](docs/local-verification.md).

## Try the HTTP workflow

For local development only, set a random secret in the environment. Never commit it.

```bash
export GOVFLOW_AUTH_MODE=local
export GOVFLOW_LOCAL_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export GOVFLOW_PROVIDER=demo
export GOVFLOW_DATABASE_URL=sqlite:///govflow.db

# Terminal 1
uvicorn govflow.api:app --port 8080
```

In a second terminal, set the same local authentication variables (securely), then mint two distinct users:

```bash
DEV_TOKEN=$(python tools/local_token.py fictional-dev developer)
REVIEW_TOKEN=$(python tools/local_token.py fictional-reviewer reviewer)
curl -s -X POST http://localhost:8080/runs \
  -H "Authorization: Bearer $DEV_TOKEN" -H 'Content-Type: application/json' \
  --data @examples/permit_requirement.json
```

Copy the returned run ID. Inspect the workflow and approve each checkpoint:

```bash
RUN_ID="replace-with-returned-run-id"
curl -s "http://localhost:8080/runs/$RUN_ID" -H "Authorization: Bearer $DEV_TOKEN"

curl -s -X POST "http://localhost:8080/runs/$RUN_ID/approval" \
  -H "Authorization: Bearer $REVIEW_TOKEN" -H 'Content-Type: application/json' \
  -d '{"decision":true,"comment":"Architecture independently reviewed"}'

curl -s -X POST "http://localhost:8080/runs/$RUN_ID/approval" \
  -H "Authorization: Bearer $REVIEW_TOKEN" -H 'Content-Type: application/json' \
  -d '{"decision":true,"comment":"Readiness independently reviewed"}'
```

Interactive OpenAPI documentation: http://localhost:8080/docs.

The fictional reference permit service can run separately:

```bash
uvicorn govflow.permit_service:app --port 8081
```

Its three endpoints support permit submission, tracking and independent review. Its in-memory data store is intentionally temporary and is not a production implementation.

## Optional integrations

- PostgreSQL and Redis: install `.[storage]`, set database/Redis connection URLs, or use Docker Compose (see deployment guide). SQL is authoritative; Redis publishes non-durable change notifications only.
- Standalone MCP registry: install `.[mcp-demo]` and run `python tools/check_mcp.py` for a local protocol test. The optional cloud provider has a separate MCP dependency range.
- Azure OpenAI: install `.[cloud]`, configure explicit Azure endpoint, deployment name and API version, set `GOVFLOW_PROVIDER=azure`, and authorize a Microsoft Entra identity with model inference permissions. Enable the allowlisted architecture MCP tool with `GOVFLOW_ENABLE_MCP=true`. This optional integration requires live dependency/model smoke tests in your environment.
- OIDC: default authentication is fail-closed unless issuer, API audience and HTTPS JWKS URL are configured. Assign application roles `developer` and `reviewer` through your identity provider. Local mode is for local demos only.
- OTLP: install `.[observability]`, configure `OTEL_EXPORTER_OTLP_ENDPOINT`, and run your own collector.
- SonarQube: configure GitHub Actions variable `SONAR_HOST_URL` and secret `SONAR_TOKEN`. The trusted main-branch gate waits for SonarQube results when configured.

## Documentation

- [Architecture and design decisions](docs/architecture.md)
- [Security and threat model](docs/security.md)
- [Deployment and operational checklist](docs/deployment.md)
- [Local verification and limitations](docs/local-verification.md)
- [Roadmap](docs/roadmap.md)
- [Contributing](CONTRIBUTING.md)

## Repository structure

```text
govflow/                API, agents, orchestrator, stores, gates, MCP
tests/                  API, role, persistence and workflow tests
examples/               Fictional permit request
tools/                  Offline demo, local token generator, MCP smoke test
docs/                   Architecture, security, deployment and evidence
.github/workflows/      CI quality/security gate
deploy/k8s/             Kubernetes template
infra/terraform/        Azure AKS infrastructure starter
```

## License

MIT. No employer or real citizen data is included.
