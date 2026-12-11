"""Retry behavior in the activity adapter, without a live Temporal cluster."""

from pathlib import Path

import pytest
from temporalio.exceptions import ApplicationError

from chamberloop.runtime.activities import run_step
from chamberloop.runtime.durable import make_request
from chamberloop.simulation.fixtures import load_scenario

SCENARIO = (
    Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"
)


def test_deterministic_failure_and_retry() -> None:
    incident = load_scenario(SCENARIO)
    payload = make_request(
        incident, fail_step="collect_logs", fail_count=1, max_attempts=2
    )
    with pytest.raises(ApplicationError, match="Injected failure"):
        run_step("collect_logs", payload, attempt=1)
    result = run_step("collect_logs", payload, attempt=2)
    assert result["attempts"] == 2
    assert len(result["observations"]) == len(incident.logs)


def test_diagnosis_uses_only_evidence() -> None:
    incident = load_scenario(SCENARIO)
    payload = make_request(incident, fail_step=None, fail_count=0, max_attempts=2)
    evidence = payload["evidence"]
    result = run_step("diagnose", {**payload, **evidence}, attempt=1)
    assert result["prediction"] == "database"
