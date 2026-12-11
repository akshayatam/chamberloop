"""Opt-in full stack test. Requires a local Temporal dev server."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from temporalio.client import Client
from temporalio.worker import Worker

from chamberloop.runtime.activities import ACTIVITIES
from chamberloop.runtime.durable import TASK_QUEUE, make_request
from chamberloop.runtime.workflow import InvestigationWorkflow
from chamberloop.simulation.fixtures import load_scenario

pytestmark = pytest.mark.skipif(
    os.getenv("CHAMBERLOOP_TEMPORAL_INTEGRATION") != "1",
    reason="Requires CHAMBERLOOP_TEMPORAL_INTEGRATION=1 and Temporal dev server",
)
SCENARIO = Path(__file__).resolve().parents[1] / "benchmarks/scenarios/db_pool_exhaustion.json"


def test_mock_model_inside_durable_workflow() -> None:
    async def run() -> None:
        incident = load_scenario(SCENARIO)
        request = make_request(incident, fail_step="diagnose", fail_count=1, max_attempts=2)
        request["provider"] = "mock"
        client = await Client.connect(os.getenv("CHAMBERLOOP_TEMPORAL_ADDRESS", "localhost:7233"))
        async with Worker(
            client,
            task_queue=TASK_QUEUE,
            workflows=[InvestigationWorkflow],
            activities=ACTIVITIES,
        ):
            result = await client.execute_workflow(
                InvestigationWorkflow.run,
                request,
                id=f"chamberloop-ai-test-{uuid4().hex}",
                task_queue=TASK_QUEUE,
            )
        assert result["completed"] is True
        assert result["rca"]["root_cause"] == "database"
        assert result["step_calls"]["diagnose"] == 2
        assert result["total_step_calls"] == 5

    asyncio.run(run())
