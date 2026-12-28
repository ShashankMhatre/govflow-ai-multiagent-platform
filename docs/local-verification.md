# Local verification

Date: 2026-12-28. Tests used Python 3.12.16 and installed FastAPI, PyJWT, HTTPX and MCP libraries in a local execution environment. No Azure credentials or deployment services were used.

| Check | Observed result |
|---|---|
| `python -m unittest discover -s tests -v` | 18/18 passed |
| `PYTHONPATH=. python tools/run_demo.py` | Both approval checkpoints reached; final readiness approved |
| Golden contract coverage | 16/16 assertions passed for deterministic fixture |
| `PYTHONPATH=. python tools/check_mcp.py` | Tool discovery and read-only contract retrieval passed (installed MCP SDK 1.29.0) |

The unit suite includes API authentication, wrong/expired tokens, role restrictions, object-level access, owner self-approval prevention, rejection, SQL persistence, optimistic concurrency, static gate failures, golden-coverage failure, applicant submit/track/review and reviewer authorization.

This evidence is not a live Azure/LLM benchmark, penetration test, production deployment or SonarQube result. The local test runner was Python unittest because pytest was not installed; pytest-compatible tests and a CI configuration are provided. Docker, Kubernetes, Terraform, PostgreSQL, Redis, OIDC integration, OpenTelemetry export and live Agent Framework/Azure integration were not executed in this environment. The optional cloud dependency may need version alignment; validate its MCP compatibility separately.
