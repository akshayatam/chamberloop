"""Scenario validation prevents malformed benchmark inputs."""

import json
from pathlib import Path

import pytest

from chamberloop.simulation.fixtures import load_scenario

SCENARIO = (
    Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"
)


def test_load_scenario() -> None:
    incident = load_scenario(SCENARIO)
    assert incident.incident_id == "db-pool-001"
    assert incident.ground_truth == "database"
    assert incident.logs[0].timestamp_ms == 100


def test_unknown_service_rejected(tmp_path: Path) -> None:
    payload = json.loads(SCENARIO.read_text())
    payload["logs"][0]["service"] = "unlisted-service"
    path = tmp_path / "invalid.json"
    path.write_text(json.dumps(payload))
    with pytest.raises(ValueError, match="Unknown service"):
        load_scenario(path)
