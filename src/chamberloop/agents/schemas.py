"""Validated diagnosis contract; the incident's ground truth is never included."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RCAResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    root_cause: str | None = None
    explanation: str = Field(min_length=1)
    evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)

    @model_validator(mode="after")
    def limit_citations(self) -> RCAResult:
        if len(self.evidence) > 20:
            raise ValueError("Too many evidence references")
        return self
