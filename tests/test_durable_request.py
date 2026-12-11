"""Contract checks do not need an external server."""

from pathlib import Path

import pytest

from chamberloop.runtime.durable import make_request
from chamberloop.simulation.fixtures import load_scenario

SCENARIO = (
    Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"
)


def test_request_excludes_ground_truth() -> None:
    incident = load_scenario(SCENARIO)
    payload = make_request(incident, fail_step="diagnose", fail_count=1, max_attempts=2)
    assert payload["incident_id"] == incident.incident_id
    assert "ground_truth" not in repr(payload)
    assert len(payload["evidence"]["logs"]) == len(incident.logs)


def test_request_validates_retry_options() -> None:
    incident = load_scenario(SCENARIO)
    with pytest.raises(ValueError, match="max_attempts"):
        make_request(incident, fail_step=None, fail_count=0, max_attempts=0)
    with pytest.raises(ValueError, match="Invalid fail_step"):
        make_request(incident, fail_step="unknown", fail_count=1, max_attempts=2)
