# Deployment guide

## Local Compose

Install Docker with Compose, copy `.env.example` to `.env`, set a strong local secret and `POSTGRES_PASSWORD` to a random URL-safe password. Do not commit the file. Run:

```bash
docker compose up --build
curl --fail http://127.0.0.1:8080/health
```

Compose binds only localhost. PostgreSQL and Redis are internal, not published to the host. This is a demo configuration, not a production security boundary. Supply explicit Azure/OpenTelemetry settings if needed; cloud dependencies are opt-in via `GOVFLOW_INSTALL_CLOUD=true`. Stop with `docker compose down`; adding `-v` deletes the database.

## Kubernetes

1. Build and push a reviewed image to your own registry; record its immutable digest. For Azure provider, build with `--build-arg INSTALL_CLOUD=true`.
2. Provision PostgreSQL (and optionally Redis) independently with TLS, private networking, backup, rotation and least-privilege users.
3. Create a Kubernetes Secret named `govflow-runtime` from a secure external secret manager with `GOVFLOW_DATABASE_URL`, optional `GOVFLOW_REDIS_URL`, `GOVFLOW_OIDC_ISSUER`, `GOVFLOW_OIDC_AUDIENCE`, `GOVFLOW_OIDC_JWKS_URL` and provider configuration. No secrets are included here.
4. Replace the placeholder image in `deploy/k8s/deployment.yaml` with the verified registry digest.
5. For managed identity, configure a namespace service account and Azure Workload Identity federation; update the pod labels/service account and token projection as appropriate. The default template does not provision identity.
6. Review and apply manifests in a non-production namespace. Add TLS ingress, network policies, egress allowlists, monitoring, rate limits and readiness checks before any external exposure.
7. Verify RBAC, persistence and approval paths in that environment.

## Terraform (optional Azure AKS starter)

This scaffold creates an Azure resource group and an AKS cluster only. It does not create model deployments, databases, Redis, registry, private DNS, federated identity, ingress or application secrets. Cloud resources cost money; review the plan and your subscription's policies before any apply.

```bash
cd infra/terraform
cp example.tfvars terraform.tfvars
# Edit subscription ID and resource names for an authorized sandbox.
terraform init
terraform fmt -check
terraform validate
terraform plan
```

No infrastructure is applied automatically. A production deployment requires additional hardening and validated infrastructure policies.

## CI and release

GitHub Actions on push/PR runs lint, pytest, benchmark, Bandit and pip-audit, plus a Docker smoke test after quality passes. SonarQube runs with the configured secret and URL on the trusted branch. Configure branch protection to require quality and container checks after verifying workflows in your own GitHub account. Approval in the app does not trigger CI deployment; releases remain operator-controlled.
