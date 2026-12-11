"""CLI exposes the identical baseline runner and structured output."""

import json
from pathlib import Path

from typer.testing import CliRunner

from chamberloop.cli import app

SCENARIO = (
    Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"
)


def test_baseline_command() -> None:
    result = CliRunner().invoke(
        app, ["baseline", "--scenario", str(SCENARIO), "--fail-step", "diagnose"]
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["completed"] is True
    assert payload["attempts"] == 2
    assert payload["repeated_step_calls"] == 4
