"""Fictional reference service. In-memory persistence: isolated demo, not production."""
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Literal

from .auth import Principal, require


class PermitRequest(BaseModel):
    description: str = Field(min_length=5, max_length=1000)


class Review(BaseModel):
    decision: Literal["approved", "rejected"]
    reason: str = Field(min_length=4, max_length=500)


def create_permit_app() -> FastAPI:
    app = FastAPI(title="Fictional Digital Permit Service")
    permits: dict[str, dict] = {}

    @app.post("/permits", status_code=201)
    def submit(request: PermitRequest, user: Principal = Depends(require("applicant"))):
        permit = {"id": str(uuid4()), "owner": user.subject,
                  "description": request.description, "status": "submitted"}
        permits[permit["id"]] = permit
        return permit

    @app.get("/permits/{permit_id}")
    def track(permit_id: str, user: Principal = Depends(require("applicant", "reviewer"))):
        permit = permits.get(permit_id)
        if not permit or (permit["owner"] != user.subject and "reviewer" not in user.roles):
            raise HTTPException(404, "Permit not found")
        return permit

    @app.post("/permits/{permit_id}/review")
    def review(permit_id: str, request: Review, user: Principal = Depends(require("reviewer"))):
        permit = permits.get(permit_id)
        if not permit:
            raise HTTPException(404, "Permit not found")
        if permit["owner"] == user.subject:
            raise HTTPException(403, "Self-review prohibited")
        if permit["status"] != "submitted":
            raise HTTPException(409, "Permit already decided")
        permit.update(status=request.decision, reason=request.reason, reviewed_by=user.subject)
        return permit

    return app


app = create_permit_app()
