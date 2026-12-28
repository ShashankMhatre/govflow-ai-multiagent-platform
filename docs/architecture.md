# Architecture and design decisions

## Scope and boundaries

GovFlow AI is an independent public-sector-inspired prototype, not a government service. The reference use case is a fictional digital permit application. The platform generates and reviews engineering artifacts, not real permit decisions.

| Specialist | Artifact | Responsibility |
|---|---|---|
| Requirements | Stories and acceptance criteria | Convert input into independently reviewable requirements |
| Architecture | Route list, controls, design | Establish API and security contract |
| Development | Proposed Python files | Supply code for inspection only |
| Security | Advisory findings, independent AST gate | Block high-severity findings and selected unsafe source patterns |
| Testing | Test-plan cases | Propose tests; CI executes trusted checked-in tests |
| Evaluation | Observations and golden coverage | Compare artifact IDs to fixed benchmark checks |
| Release | Readiness checklist | Require independent approval, never deploy automatically |

The provider interface separates the orchestration logic from inference. Demo mode produces a stable fictional sample; Azure mode invokes specialist Microsoft Agent Framework agents with a bounded context. Each subsequent specialist receives the prior artifacts. The central orchestration code owns control flow and approvals, not model outputs.

## Persistence and concurrency

Each run has a UUID, owner, provider, revision, status, ordered event history, and stage artifact map. SQL persists these in one revisioned record. SQLite supports reproducible local work; PostgreSQL is the intended multi-instance source of truth. Compare-and-swap updates avoid silent overwrites: concurrent requests can duplicate compute, but only one revision can commit. Production should use a durable job queue, request idempotency keys, an outbox, append-only audit storage, and a normalized data retention model. Redis Pub/Sub signals state changes but is not durable memory; missing messages must be recovered from SQL.

## Decision records

- **ADR-001**: deterministic workflow over autonomous routing. Explicit stage order and fail-closed gates improve testability.
- **ADR-002**: SQL is authoritative. Redis is advisory, so notification failure cannot invalidate a committed approval.
- **ADR-003**: human checkpoints in the API, not in prompts. Separate identities are required for developer and reviewer.
- **ADR-004**: candidate source is untrusted. No dynamic execution or writes occur from generated artifacts; use a separately designed sandbox for execution.
- **ADR-005**: mock/demo evidence is distinct from live AI evaluation. No claim of real model quality is made from deterministic coverage.
- **ADR-006**: permit reference service is a distinct FastAPI app, intentionally ephemeral until a database migration and concurrency model are implemented.

## Reference links

- Microsoft Agent Framework Python provider guidance: https://learn.microsoft.com/en-us/agent-framework/integrations/by-component/model-providers/openai
- Local MCP tools: https://learn.microsoft.com/en-us/agent-framework/agents/tools/local-mcp-tools
- FastAPI: https://fastapi.tiangolo.com/
