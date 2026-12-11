# Phase 2 — Durable activity execution

The incident evidence and deterministic diagnosis heuristic are unchanged from Phase 1.

## Semantics

- Four sequential **remote Temporal activities**: `collect_metrics`, `collect_logs`,
  `check_deployments`, `diagnose`. Temporal persists each completed activity result.
- A failed activity is retried in place (`maximum_attempts` is **per activity**, not
  per investigation). Successful upstream activities are not repeated.
- Each failed invocation is synthetic and determined by Temporal's activity attempt
  number. The first `fail_count` attempts of `fail_step` raise a retryable error.
- `step_calls` counts **activity attempts**, successful or failed. `repeated_step_calls`
  is `sum(max(0, count - 1))`. This matches the Phase 1 metric definition.
- The workflow **does not receive the ground-truth label**. The client calculates
  correctness after the investigation completes.
- The simulated operations are read-only and deterministic. In a real deployment,
  side-effecting activities must use idempotency keys and tolerate at-least-once execution.
- `attempts` in the baseline result means whole-run attempts; Temporal's attempt
  counts are scoped to individual activities and must not be conflated.

## Run locally (three terminals)

1. Install CLI (`brew install temporal`) and start `temporal server start-dev`.
2. `uv run chamberloop worker`.
3. Run the comparison commands documented in README.

For integration tests: while the dev server is running, set
`CHAMBERLOOP_TEMPORAL_INTEGRATION=1 uv run pytest -v tests/test_temporal_integration.py`.
The test starts its own worker and does not need the separately started worker.

## Limits

This phase tests SDK-level activity retries on a small simulated incident. It does
not yet implement worker-crash injection, cancellation, external persistence of
benchmark results, production telemetry ingestion, or an LLM investigator.
