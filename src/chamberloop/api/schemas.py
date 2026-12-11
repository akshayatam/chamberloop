"""HTTP request and response schemas."""

from typing import Literal

from pydantic import BaseModel, Field


class InvestigationCreate(BaseModel):
    scenario_id: Literal["db_pool_exhaustion"]
    provider: Literal["mock", "openai"] = "mock"
    model: str | None = None
    fail_step: (
        Literal["collect_metrics", "collect_logs", "check_deployments", "diagnose"] | None
    ) = None
    fail_count: int = Field(default=0, ge=0, le=10)
    max_attempts: int = Field(default=2, ge=1, le=10)


class InvestigationAccepted(BaseModel):
    workflow_id: str
    status: Literal["running"] = "running"


class InvestigationStatus(BaseModel):
    workflow_id: str
    status: str
    result: dict | None = None
