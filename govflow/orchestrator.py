"""Seven-stage bounded orchestration with two persisted human checkpoints."""
from datetime import UTC, datetime

from .gates import evaluate, inspect_code
from .models import Event, Run, Stage, Status
from .providers import Provider
from .storage import Store


def event(run, kind, actor, detail):
    run.events.append(Event(kind=kind, actor=actor, detail=detail, at=datetime.now(UTC).isoformat()))


class Orchestrator:
    def __init__(self, store: Store, provider: Provider):
        self.store, self.provider = store, provider

    async def create(self, owner, requirement):
        run = Run(owner=owner, requirement=requirement, provider=self.provider.name)
        event(run, "created", owner, "Run created")
        await self._stages(run, [Stage.REQUIREMENTS, Stage.ARCHITECTURE], Status.ARCHITECTURE_APPROVAL)
        self.store.create(run)
        return run

    async def approve(self, run, actor, decision, comment):
        if actor == run.owner:
            raise PermissionError("Independent reviewer required")
        if run.provider != self.provider.name:
            raise ValueError("Provider differs from the provider recorded for this run")
        if run.status not in (Status.ARCHITECTURE_APPROVAL, Status.RELEASE_APPROVAL):
            raise ValueError("Run is not awaiting approval")
        revision = run.revision
        event(run, "approval" if decision else "rejection", actor, comment)
        if not decision:
            run.status = Status.REJECTED
        elif run.status == Status.ARCHITECTURE_APPROVAL:
            await self._stages(run, [Stage.DEVELOPMENT, Stage.SECURITY, Stage.TESTING,
                                     Stage.EVALUATION, Stage.RELEASE], Status.RELEASE_APPROVAL)
        else:
            run.status = Status.APPROVED
            event(run, "readiness_approved", actor, "Readiness approved; no deployment triggered")
        self.store.save(run, revision)
        return run

    async def _stages(self, run, stages, success):
        try:
            for stage in stages:
                context = {"requirement": run.requirement, "artifacts": run.artifacts}
                output = await self.provider.run(stage, context)
                run.artifacts[stage.value] = output
                event(run, "stage_completed", stage.value, "Artifact captured")
                if stage == Stage.SECURITY:
                    findings = inspect_code(run.artifacts["development"].get("files"))
                    advisory = output.get("findings", [])
                    if not isinstance(advisory, list):
                        raise ValueError("Invalid security artifact")
                    high = any(not isinstance(f, dict) or
                               str(f.get("severity", "")).lower() in {"critical", "high"} for f in advisory)
                    run.artifacts["security_gate"] = {"passed": not findings and not high, "findings": findings}
                    if findings or high:
                        run.status = Status.BLOCKED
                        event(run, "gate_failed", "security_gate", "Static or advisory policy gate failed")
                        return
                if stage == Stage.EVALUATION:
                    results = evaluate(run.artifacts)
                    run.artifacts["benchmark"] = results
                    if not results["gate_passed"]:
                        run.status = Status.BLOCKED
                        event(run, "gate_failed", "benchmark", "Golden artifact coverage gate failed")
                        return
            run.status = success
            event(run, "checkpoint", "orchestrator", success.value)
        except Exception:
            run.status = Status.BLOCKED
            # Do not persist provider exceptions, credentials, or raw request headers.
            event(run, "stage_failed", stage.value, "Provider or artifact validation failed; inspect operator logs.")
