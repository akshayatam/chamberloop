# Phase 3 — AI investigation and API

## Scope

An HTTP service submits and inspects Temporal investigations. Each incident uses the
existing Phase 1 fixture, the Phase 2 activity workflow, and a structured RCA result.
Only the diagnosis activity calls the model provider. The workflow itself does not
perform network I/O.

## Local setup

Install dependencies through `uv add 'fastapi>=0.115,<1' 'uvicorn>=0.34,<1' 'pydantic>=2,<3' 'openai>=1.70,<3'` and
`uv add --dev 'httpx>=0.28,<1'`. Run `temporal server start-dev`,
`uv run chamberloop worker`, and `uv run uvicorn chamberloop.api.app:app --host 127.0.0.1 --port 8000`
in separate shells. Visit `/docs` for the automatically generated API reference.

POST `/v1/investigations` with JSON `{ "scenario_id": "db_pool_exhaustion", "provider": "mock" }`.
The API responds 202 with `workflow_id`. GET `/v1/investigations/{workflow_id}`
returns `running`, `completed`, or another Temporal execution status. POST
`/v1/investigations/{workflow_id}/cancel` requests cancellation.

The mock provider is deterministic and does not use AI. For live inference, supply
`provider: "openai"`, configure `OPENAI_API_KEY` in the **worker** environment, and
optionally set `CHAMBERLOOP_OPENAI_MODEL`. Do not commit credentials.

## Research boundaries

- Liveness at `/health` is not a Temporal readiness guarantee.
- The service is **local-development only**: there is no authentication, authorization,
  quotas, tenant isolation, or secrets/privacy review. Never expose it publicly.
- A model's self-reported confidence is not a calibrated probability.
- Ground-truth labels remain client/evaluation-only; never include them in prompts.
- Model outputs validate service names and evidence indices, but validation does not
  establish that the explanation is causally correct.
- The fixture contains one labeled incident. Multi-scenario evaluation, detailed token
  usage, p95 latency, and CI benchmark comparisons are Phase 4 work.
- The API checks Temporal for workflow state; it does not duplicate state in memory.
- Cancellation is a request, not proof of termination until status changes.
- The `openai` provider sends incident evidence to a third-party service. Use synthetic
  fixtures only until data-handling safeguards are implemented.
