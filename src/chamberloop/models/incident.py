"""Validated incident and observable evidence contracts."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Observation:
    service: str
    timestamp_ms: int
    severity: int
    message: str


@dataclass(frozen=True)
class Incident:
    incident_id: str
    services: tuple[str, ...]
    metrics: tuple[Observation, ...]
    logs: tuple[Observation, ...]
    deployments: tuple[Observation, ...]
    ground_truth: str  # For evaluation only. Do not expose to investigation steps.

    def __post_init__(self) -> None:
        if not self.incident_id or not self.services:
            raise ValueError("Incident ID and services are required")
        if len(self.services) != len(set(self.services)):
            raise ValueError("Service identifiers must be unique")
        if self.ground_truth not in self.services:
            raise ValueError("Ground truth must refer to a service")
        for observation in (*self.metrics, *self.logs, *self.deployments):
            if observation.service not in self.services:
                raise ValueError(f"Unknown service: {observation.service}")
            if observation.timestamp_ms < 0 or not 0 <= observation.severity <= 10:
                raise ValueError("Invalid timestamp or severity")
