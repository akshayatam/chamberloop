"""Dedicated worker for ChamberLoop investigation activities."""

import asyncio

from temporalio.client import Client
from temporalio.worker import Worker

from chamberloop.config import Settings
from chamberloop.runtime.activities import ACTIVITIES
from chamberloop.runtime.durable import TASK_QUEUE
from chamberloop.runtime.workflow import InvestigationWorkflow


async def serve(address: str | None = None) -> None:
    target = address or Settings.from_env().temporal_address
    client = await Client.connect(target)
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[InvestigationWorkflow],
        activities=ACTIVITIES,
    )
    print(f"ChamberLoop worker connected to {target}; queue={TASK_QUEUE}")
    await worker.run()


def main() -> None:
    asyncio.run(serve())
