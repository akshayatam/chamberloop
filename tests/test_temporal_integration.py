"""Opt-in: requires a running `temporal server start-dev` on localhost:7233."""

import asyncio
import os
from pathlib import Path

import pytest
from temporalio.client import Client
from temporalio.worker import Worker

from chamberloop.runtime.activities import ACTIVITIES
from chamberloop.runtime.durable import TASK_QUEUE, run_durable
from chamberloop.runtime.workflow import InvestigationWorkflow
from chamberloop.simulation.fixtures import load_scenario

pytestmark = pytest.mark.skipif(
    os.getenv("CHAMBERLOOP_TEMPORAL_INTEGRATION") != "1",
    reason="Set CHAMBERLOOP_TEMPORAL_INTEGRATION=1 with Temporal dev server running",
)
SCENARIO = (
    Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"
)


async def exercise() -> None:
    incident = load_scenario(SCENARIO)
    address = os.getenv("CHAMBERLOOP_TEMPORAL_ADDRESS", "localhost:7233")
    client = await Client.connect(address)
    async with Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[InvestigationWorkflow],
        activities=ACTIVITIES,
    ):
        clean = await run_durable(incident, address=address)
        assert clean["completed"] and clean["correct"]
        assert clean["total_step_calls"] == 4
        recovered = await run_durable(
            incident,
            address=address,
            fail_step="diagnose",
            fail_count=1,
            max_attempts=2,
        )
        assert recovered["completed"] and recovered["correct"]
        assert recovered["step_calls"] == {
            "collect_metrics": 1,
            "collect_logs": 1,
            "check_deployments": 1,
            "diagnose": 2,
        }
        assert recovered["repeated_step_calls"] == 1
        exhausted = await run_durable(
            incident,
            address=address,
            fail_step="collect_logs",
            fail_count=2,
            max_attempts=2,
        )
        assert not exhausted["completed"]
        assert exhausted["step_calls"]["collect_metrics"] == 1
        assert exhausted["step_calls"]["collect_logs"] == 2
        assert exhausted["step_calls"]["check_deployments"] == 0


def test_temporal_local_server() -> None:
    asyncio.run(exercise())
