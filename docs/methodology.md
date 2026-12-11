# Phase 1: Baseline methodology

The scenario `benchmarks/scenarios/db_pool_exhaustion.json` is **synthetic**.
Its injected failure is a database connection-pool exhaustion. Events propagate
from the database through payment and checkout to frontend. A frontend deployment
is deliberately unrelated.

The runner performs four fixed steps: `collect_metrics`, `collect_logs`,
`check_deployments`, and `diagnose`. The current diagnosis is a simple heuristic:
select the service with the most severe log event, breaking ties by earliest
timestamp and service name. This is **not an LLM** and does not establish
causality. The investigation functions receive only observable evidence; the
`ground_truth` field is used solely in scoring.

`fail_step` and `fail_count` deterministically specify how many times a step
fails on entry. The baseline retries the **whole** investigation. Each step
invocation, including a failed invocation, counts as a tool call.
`repeated_step_calls` is the sum of calls beyond each step's first call;
it measures repeated **attempts**, not billing cost or solely successful work.

This initial example checks runner semantics, not statistically meaningful
RCA accuracy or latency. Phase 2 will use identical failures to compare Temporal
activity-level recovery. Subsequent phases will add varied incidents, realistic
measurements, and quantitative evaluation.
