"""Client adapter for a live Temporal development server."""

from dataclasses import asdict
from datetime import timedelta
from uuid import uuid4

from temporalio.client import Client

from chamberloop.models.incident import Incident
from chamberloop.runtime.workflow import InvestigationWorkflow
from chamberloop.simulation.failures import FailureInjector

TASK_QUEUE = "chamberloop-investigations"


def make_request(
    incident: Incident, *, fail_step: str | None, fail_count: int, max_attempts: int
) -> dict:
    """Serialize public evidence only; labels stay in the client/evaluator."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be positive")
    FailureInjector(fail_step=fail_step, fail_count=fail_count)
    return {
        "incident_id": incident.incident_id,
        "evidence": {
            "metrics": [asdict(o) for o in incident.metrics],
            "logs": [asdict(o) for o in incident.logs],
            "deployments": [asdict(o) for o in incident.deployments],
        },
        "fail_step": fail_step,
        "fail_count": fail_count,
        "max_attempts": max_attempts,
    }


async def run_durable(
    incident: Incident,
    *,
    address: str = "localhost:7233",
    fail_step: str | None = None,
    fail_count: int = 0,
    max_attempts: int = 2,
) -> dict:
    request = make_request(
        incident, fail_step=fail_step, fail_count=fail_count, max_attempts=max_attempts
    )
    client = await Client.connect(address)
    # Unique id per trial avoids collisions on repeated benchmark runs.
    result = await client.execute_workflow(
        InvestigationWorkflow.run,
        request,
        id=f"chamberloop-{incident.incident_id}-{uuid4().hex}",
        task_queue=TASK_QUEUE,
        execution_timeout=timedelta(minutes=2),
    )
    result["correct"] = (
        result["prediction"] == incident.ground_truth
        if result["completed"] and result["prediction"]
        else None
    )
    return result
