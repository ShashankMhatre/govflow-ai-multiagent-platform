"""FastAPI workflow endpoints with role and object-level authorization."""
import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request

from .auth import Principal, require
from .models import Approval, Run, RunRequest
from .orchestrator import Orchestrator
from .providers import provider_from_env
from .storage import Conflict, Store


def create_app(store=None, provider=None):
    @asynccontextmanager
    async def lifespan(app):
        app.state.engine = Orchestrator(
            store or Store(os.getenv("GOVFLOW_DATABASE_URL", "sqlite:///govflow.db"),
                           os.getenv("GOVFLOW_REDIS_URL")),
            provider or provider_from_env())
        yield

    app = FastAPI(title="GovFlow AI", version="0.1.0", lifespan=lifespan)
    if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from .telemetry import instrument
        instrument(app)

    def engine(request: Request):
        return request.app.state.engine

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/runs", response_model=Run, status_code=201)
    async def create(payload: RunRequest, user: Principal = Depends(require("developer")),
                     flow: Orchestrator = Depends(engine)):
        return await flow.create(user.subject, payload.requirement)

    @app.get("/runs/{run_id}", response_model=Run)
    def get_run(run_id: str, user: Principal = Depends(require("developer", "reviewer")),
                flow: Orchestrator = Depends(engine)):
        run = flow.store.get(run_id)
        if not run or (run.owner != user.subject and "reviewer" not in user.roles):
            raise HTTPException(404, "Run not found")
        return run

    @app.post("/runs/{run_id}/approval", response_model=Run)
    async def approve(run_id: str, payload: Approval, user: Principal = Depends(require("reviewer")),
                      flow: Orchestrator = Depends(engine)):
        run = flow.store.get(run_id)
        if not run:
            raise HTTPException(404, "Run not found")
        try:
            return await flow.approve(run, user.subject, payload.decision, payload.comment)
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from None
        except (Conflict, ValueError) as exc:
            raise HTTPException(409, str(exc)) from None

    return app


app = create_app()
