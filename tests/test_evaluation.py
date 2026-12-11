"""Phase 4 evaluation is independent of the Temporal server."""

import asyncio
import json
from pathlib import Path

import pytest

from chamberloop.evaluation.metrics import score_trial, summarize
from chamberloop.evaluation.reporting import write_reports
from chamberloop.evaluation.runner import execute_suite, scenario_paths

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "benchmarks/scenarios"


def test_scenarios_load_and_have_unique_ids() -> None:
    from chamberloop.simulation.fixtures import load_scenario

    incidents = [load_scenario(path) for path in scenario_paths(SCENARIOS)]
    assert len(incidents) >= 5
    assert len({item.incident_id for item in incidents}) == len(incidents)
    assert all(item.ground_truth in item.services for item in incidents)


def test_score_trial_does_not_trust_result_correctness() -> None:
    row = score_trial(
        scenario="incident-1",
        runtime="baseline",
        seed=42,
        failure_step=None,
        failure_count=0,
        elapsed_ms=1.25,
        ground_truth="database",
        outcome={
            "completed": True,
            "prediction": "payment",
            "correct": True,
            "step_calls": {"collect_logs": 2, "diagnose": 1},
            "failures": [],
        },
    )
    assert row["correct"] is False
    assert row["total_step_calls"] == 3
    assert row["repeated_step_calls"] == 1


def test_summary_counts_unfinished_as_incorrect() -> None:
    example = {
        "runtime": "baseline",
        "failure_step": "diagnose",
        "failure_count": 1,
        "completed": True,
        "correct": True,
        "elapsed_ms": 2.0,
        "total_step_calls": 4,
        "repeated_step_calls": 0,
    }
    rows = [example, {**example, "completed": False, "correct": False, "elapsed_ms": 5.0}]
    result = summarize(rows)[0]
    assert result["completion_rate"] == 0.5
    assert result["rca_accuracy_all"] == 0.5
    assert result["p95_elapsed_ms"] == 5.0


def test_repeated_baseline_is_deterministic() -> None:
    paths = scenario_paths(SCENARIOS)[:1]

    async def run():
        return await execute_suite(
            paths=paths,
            runtimes=("baseline",),
            repetitions=2,
            seed=42,
            max_attempts=2,
        )

    first, second = asyncio.run(run()), asyncio.run(run())
    assert len(first) == 8  # four failure cases x two repetitions

    def without_times(rows):
        return [{k: value for k, value in row.items() if k != "elapsed_ms"} for row in rows]

    assert without_times(first) == without_times(second)
    retry = next(row for row in first if row["failure_step"] == "diagnose")
    assert retry["total_step_calls"] == 8
    assert retry["repeated_step_calls"] == 4


def test_reports_generate_structured_artifacts(tmp_path: Path) -> None:
    rows = [{"runtime": "baseline", "elapsed_ms": 1.0}]
    summary = [
        {
            "runtime": "baseline",
            "failure_step": "none",
            "failure_count": 0,
            "trials": 1,
            "completion_rate": 1.0,
            "rca_accuracy_all": 1.0,
            "mean_step_calls": 4.0,
            "mean_repeated_calls": 0.0,
            "median_elapsed_ms": 1.0,
            "p95_elapsed_ms": 1.0,
        }
    ]
    meta = {"runtimes": ["baseline"], "scenario_count": 1, "repetitions": 1, "max_attempts": 2}
    write_reports(tmp_path, rows, summary, meta)
    assert json.loads((tmp_path / "trials.json").read_text()) == rows
    assert (tmp_path / "summary.csv").exists()
    assert "Synthetic" in (tmp_path / "report.md").read_text()


def test_invalid_run_parameters() -> None:
    with pytest.raises(ValueError, match="positive"):
        asyncio.run(
            execute_suite(
                paths=scenario_paths(SCENARIOS)[:1],
                runtimes=("baseline",),
                repetitions=0,
                seed=42,
                max_attempts=2,
            )
        )
