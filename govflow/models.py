from enum import StrEnum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


class Stage(StrEnum):
    REQUIREMENTS = "requirements"
    ARCHITECTURE = "architecture"
    DEVELOPMENT = "development"
    SECURITY = "security"
    TESTING = "testing"
    EVALUATION = "evaluation"
    RELEASE = "release"


class Status(StrEnum):
    NEW = "new"
    ARCHITECTURE_APPROVAL = "architecture_approval"
    RELEASE_APPROVAL = "release_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    BLOCKED = "blocked"


class RunRequest(BaseModel):
    requirement: str = Field(min_length=20, max_length=6000)


class Approval(BaseModel):
    decision: bool
    comment: str = Field(min_length=4, max_length=1000)


class Event(BaseModel):
    kind: str
    actor: str
    detail: str
    at: str


class Run(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    owner: str
    requirement: str
    status: Status = Status.NEW
    revision: int = 0
    provider: str
    artifacts: dict[str, dict[str, Any]] = Field(default_factory=dict)
    events: list[Event] = Field(default_factory=list)
