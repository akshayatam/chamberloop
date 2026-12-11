"""Temporal gateway: no process-local job registry or background tasks."""

from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from temporalio.client import Client, WorkflowFailureError

from chamberloop.api.schemas import InvestigationCreate
from chamberloop.config import Settings
from chamberloop.runtime.durable import TASK_QUEUE, make_request
from chamberloop.runtime.workflow import InvestigationWorkflow
from chamberloop.simulation.fixtures import load_scenario

SCENARIOS = {
    "db_pool_exhaustion": (
        Path(__file__).resolve().parents[3] / "benchmarks/scenarios/db_pool_exhaustion.json"
    )
}


class TemporalGateway:
    def __init__(self, address: str | None = None) -> None:
        self.address = address or Settings.from_env().temporal_address

    async def _connect(self) -> Client:
        return await Client.connect(self.address)

    async def submit(self, data: InvestigationCreate) -> str:
        incident = load_scenario(SCENARIOS[data.scenario_id])
        request = make_request(
            incident,
            fail_step=data.fail_step,
            fail_count=data.fail_count,
            max_attempts=data.max_attempts,
        )
        request["provider"] = data.provider
        request["model"] = data.model
        workflow_id = f"chamberloop-{incident.incident_id}-{uuid4().hex}"
        client = await self._connect()
        await client.start_workflow(
            InvestigationWorkflow.run,
            request,
            id=workflow_id,
            task_queue=TASK_QUEUE,
            execution_timeout=timedelta(minutes=2),
        )
        return workflow_id

    async def status(self, workflow_id: str) -> dict:
        client = await self._connect()
        handle = client.get_workflow_handle(workflow_id)
        info = await handle.describe()
        status = info.status.name.lower() if info.status is not None else "unknown"
        result = None
        if status == "completed":
            try:
                result = await handle.result()
            except WorkflowFailureError:
                status = "failed"
        return {"workflow_id": workflow_id, "status": status, "result": result}

    async def cancel(self, workflow_id: str) -> None:
        client = await self._connect()
        handle = client.get_workflow_handle(workflow_id)
        await handle.describe()  # Return 404 if the workflow does not exist.
        await handle.cancel()
