"""Test HTTP contracts with an injected gateway; no Temporal server required."""

from fastapi.testclient import TestClient

from chamberloop.api.app import app, get_gateway
from chamberloop.api.schemas import InvestigationCreate


class FakeGateway:
    async def submit(self, data: InvestigationCreate) -> str:
        assert data.scenario_id == "db_pool_exhaustion"
        return "chamberloop-test-1"

    async def status(self, workflow_id: str) -> dict:
        return {
            "workflow_id": workflow_id,
            "status": "completed",
            "result": {"completed": True, "prediction": "database"},
        }

    async def cancel(self, workflow_id: str) -> None:
        assert workflow_id == "chamberloop-test-1"


def test_api_lifecycle() -> None:
    app.dependency_overrides[get_gateway] = lambda: FakeGateway()
    try:
        with TestClient(app) as client:
            assert client.get("/health").json() == {"status": "ok"}
            submitted = client.post(
                "/v1/investigations", json={"scenario_id": "db_pool_exhaustion"}
            )
            assert submitted.status_code == 202
            workflow_id = submitted.json()["workflow_id"]
            status = client.get(f"/v1/investigations/{workflow_id}")
            assert status.status_code == 200
            assert status.json()["result"]["prediction"] == "database"
            cancelled = client.post(f"/v1/investigations/{workflow_id}/cancel")
            assert cancelled.status_code == 202
    finally:
        app.dependency_overrides.clear()


def test_api_validates_scenario_and_attempts() -> None:
    with TestClient(app) as client:
        assert (
            client.post("/v1/investigations", json={"scenario_id": "../../private"}).status_code
            == 422
        )
        assert (
            client.post(
                "/v1/investigations",
                json={"scenario_id": "db_pool_exhaustion", "max_attempts": 0},
            ).status_code
            == 422
        )
