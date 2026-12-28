# Security and threat model

Only fictional data is permitted. Do not connect real government services, production credentials or citizen data without an independent security and privacy assessment.

| Risk | MVP control | Remaining work |
|---|---|---|
| Authentication bypass | JWT signature, issuer, audience, expiry; HTTPS JWKS URL; fail closed | Validate tenant-specific identity provider configuration |
| Privilege escalation | Explicit developer/reviewer/applicant roles | Enterprise role lifecycle and entitlement review |
| Object-level leakage | Run owner or reviewer can retrieve run; applicant only retrieves own permit | Tenant segregation and reviewer scope policies |
| Self-approval | Reviewer subject must differ from run owner | Stronger segregation of duties and independent release operators |
| Prompt injection | Treat input as untrusted; bounded data; no arbitrary tools; read-only MCP tool | Adversarial dataset, output schemas, model policy evaluation |
| Dangerous generated code | AST checks, high-severity advisory gate, no code execution | Sandbox, resource quotas, deeper static/semantic analysis |
| Secret exposure | Environment variables; no tokens in repository; no raw exception persistence | Secret vault, rotation, managed identity, centralized logs |
| Concurrency | Revision compare-and-swap for orchestration state | Durable worker, locking/idempotency and permit optimistic concurrency |
| Supply-chain compromise | Configured dependency audit and static scan; minimal workflow permissions | Pin dependencies and GitHub Actions by verified digest, sign images, SBOM |
| Audit tampering | Persisted ordered workflow events | Tamper-evident audit store and retention controls |
| Availability | Bounded model timeout and health probes | Rate limits, per-user quota, durable retries, DB readiness, load tests |

The deterministic security gate is intentionally narrow and is not equivalent to a comprehensive security assessment. The platform never deploys as a consequence of a model result or approval. A separate operator-controlled pipeline must review evidence and deploy a verified image.

Report vulnerabilities privately to the repository owner. Do not open public issues containing secrets or sensitive exploit details.
