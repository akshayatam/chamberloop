"""Load deterministic, explicitly labeled simulated incidents."""

import json
from pathlib import Path

from chamberloop.models.incident import Incident, Observation


def load_scenario(path: Path) -> Incident:
    """Load one scenario; reject invalid evidence rather than silently fixing it."""
    payload = json.loads(path.read_text(encoding="utf-8"))

    def observations(key: str) -> tuple[Observation, ...]:
        return tuple(Observation(**item) for item in payload[key])

    return Incident(
        incident_id=payload["incident_id"],
        services=tuple(payload["services"]),
        metrics=observations("metrics"),
        logs=observations("logs"),
        deployments=observations("deployments"),
        ground_truth=payload["ground_truth"],
    )
