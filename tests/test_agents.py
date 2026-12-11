"""Test RCA without network calls or model nondeterminism."""

import asyncio
from dataclasses import asdict
from pathlib import Path

import pytest

from chamberloop.agents.providers import _validate_result, investigate
from chamberloop.agents.schemas import RCAResult
from chamberloop.simulation.fixtures import load_scenario

SCENARIO = Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"


def evidence() -> dict:
    incident = load_scenario(SCENARIO)
    return {
        key: [asdict(item) for item in getattr(incident, key)]
        for key in ("metrics", "logs", "deployments")
    }


def test_mock_diagnosis_is_grounded() -> None:
    request = evidence()
    result = asyncio.run(investigate({**request, "provider": "mock"}))
    assert result.root_cause == "database"
    assert result.evidence
    assert all(ref.startswith("logs:") for ref in result.evidence)
    assert "ground_truth" not in request


def test_reject_invented_service() -> None:
    with pytest.raises(ValueError, match="service"):
        _validate_result(
            RCAResult(root_cause="imaginary", explanation="No", confidence=0.1), evidence()
        )


def test_reject_invented_evidence() -> None:
    with pytest.raises(ValueError, match="evidence"):
        _validate_result(
            RCAResult(
                root_cause="database",
                explanation="No",
                evidence=["logs:999"],
                confidence=0.2,
            ),
            evidence(),
        )


def test_reject_invalid_confidence() -> None:
    with pytest.raises(ValueError):
        RCAResult(root_cause=None, explanation="Unknown", confidence=1.2)
