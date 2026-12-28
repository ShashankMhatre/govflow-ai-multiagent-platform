"""No-cloud end-to-end demonstration and measurable coverage report."""
import json
import tempfile
from pathlib import Path
from datetime import datetime, UTC

from govflow.orchestrator import Orchestrator
from govflow.providers import DemoProvider
from govflow.storage import Store
import asyncio


async def main():
    with tempfile.TemporaryDirectory() as directory:
        flow = Orchestrator(Store("sqlite:///" + str(Path(directory) / "demo.db")), DemoProvider())
        requirement = json.loads(Path("examples/permit_requirement.json").read_text())["requirement"]
        run = await flow.create("fictional-dev", requirement)
        print("Checkpoint 1:", run.status)
        run = await flow.approve(run, "fictional-reviewer", True, "Architecture reviewed")
        print("Checkpoint 2:", run.status)
        benchmark = run.artifacts["benchmark"]
        print(f"Golden coverage: {benchmark['passed']}/{benchmark['total']} ({benchmark['score']:.0%})")
        run = await flow.approve(run, "fictional-reviewer", True, "Readiness reviewed")
        print("Final:", run.status)
        print("Deployment: not triggered")
        directory = Path("artifacts")
        directory.mkdir(exist_ok=True)
        (directory / "demo-report.json").write_text(json.dumps({
            "executed_at": datetime.now(UTC).isoformat(), "provider": run.provider,
            "state": run.status, "events": [e.model_dump() for e in run.events], "benchmark": benchmark,
            "note": "Deterministic offline demo only. No live model or deployment validation."
        }, indent=2))
        if run.status != "approved":
            raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
