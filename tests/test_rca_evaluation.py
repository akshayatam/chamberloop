"""RCA evaluation keeps ground truth separate from provider input."""

import asyncio
from pathlib import Path

from chamberloop.evaluation.rca_eval import build_evidence, evaluate_rca
from chamberloop.simulation.fixtures import load_scenario

ROOT = Path(__file__).resolve().parents[1]
SCENARIO = ROOT / "benchmarks/scenarios/db_pool_exhaustion.json"


def test_evidence_excludes_ground_truth() -> None:
    incident = load_scenario(SCENARIO)
    payload = build_evidence(incident, provider="mock", model=None)
    assert "ground_truth" not in payload
    assert payload["logs"]


def test_mock_evaluation_matches_fixture() -> None:
    results = asyncio.run(evaluate_rca([SCENARIO]))
    assert len(results) == 1
    assert results[0]["prediction"] == "database"
    assert results[0]["correct"] is True
    assert results[0]["valid_output"] is True
