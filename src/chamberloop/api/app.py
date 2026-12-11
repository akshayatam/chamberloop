"""Asynchronous investigation API. Temporal owns execution and its state."""

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, status
from temporalio.service import RPCError

from chamberloop.api.gateway import TemporalGateway
from chamberloop.api.schemas import (
    InvestigationAccepted,
    InvestigationCreate,
    InvestigationStatus,
)


def get_gateway() -> TemporalGateway:
    return TemporalGateway()


app = FastAPI(title="ChamberLoop", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}  # Process liveness only; Temporal may be unavailable.


@app.post(
    "/v1/investigations",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=InvestigationAccepted,
)
async def submit(
    body: InvestigationCreate, gateway: Annotated[TemporalGateway, Depends(get_gateway)]
) -> InvestigationAccepted:
    try:
        workflow_id = await gateway.submit(body)
    except (RPCError, OSError) as error:
        raise HTTPException(status_code=503, detail="Temporal unavailable") from error
    return InvestigationAccepted(workflow_id=workflow_id)


@app.get("/v1/investigations/{workflow_id}", response_model=InvestigationStatus)
async def inspect(
    workflow_id: str, gateway: Annotated[TemporalGateway, Depends(get_gateway)]
) -> InvestigationStatus:
    try:
        return InvestigationStatus(**(await gateway.status(workflow_id)))
    except RPCError as error:
        if "not found" in str(error).lower():
            raise HTTPException(status_code=404, detail="Investigation not found") from error
        raise HTTPException(status_code=503, detail="Temporal unavailable") from error


@app.post("/v1/investigations/{workflow_id}/cancel", status_code=202)
async def cancel(
    workflow_id: str, gateway: Annotated[TemporalGateway, Depends(get_gateway)]
) -> dict[str, str]:
    try:
        await gateway.cancel(workflow_id)
    except RPCError as error:
        if "not found" in str(error).lower():
            raise HTTPException(status_code=404, detail="Investigation not found") from error
        raise HTTPException(status_code=503, detail="Temporal unavailable") from error
    return {"workflow_id": workflow_id, "status": "cancellation_requested"}
