"""Baseline retry behavior and measurable repeated work."""

from pathlib import Path

import pytest

from chamberloop.runtime.baseline import run_baseline
from chamberloop.simulation.fixtures import load_scenario

SCENARIO = (
    Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"
)


def test_clean_run() -> None:
    result = run_baseline(load_scenario(SCENARIO))
    assert result.completed and result.correct
    assert result.attempts == 1
    assert result.total_step_calls == 4
    assert result.repeated_step_calls == 0


def test_failure_restarts_successful_steps() -> None:
    result = run_baseline(load_scenario(SCENARIO), fail_step="diagnose", fail_count=1)
    assert result.completed and result.correct
    assert result.attempts == 2
    assert result.step_calls == dict.fromkeys(
        ("collect_metrics", "collect_logs", "check_deployments", "diagnose"), 2
    )
    assert result.repeated_step_calls == 4


def test_exhausted_retries() -> None:
    result = run_baseline(
        load_scenario(SCENARIO), fail_step="collect_logs", fail_count=2, max_attempts=2
    )
    assert not result.completed
    assert result.prediction is None
    assert len(result.failures) == 2


def test_invalid_options() -> None:
    incident = load_scenario(SCENARIO)
    with pytest.raises(ValueError, match="max_attempts"):
        run_baseline(incident, max_attempts=0)
    with pytest.raises(ValueError, match="Invalid fail_step"):
        run_baseline(incident, fail_step="unknown")
