# Phase 4 benchmark methodology

## Hypothesis

Step-level retries reduce redundant logical work when a failure happens after successful steps. Whether they improve wall-clock latency is **not assumed**: Temporal incurs network, persistence and scheduling overhead.

## Dataset and scenarios

Five labeled, synthetic incidents are distributed in `benchmarks/scenarios/`. Each describes services, metrics, logs, deployments and a held-out root-cause label. The same scenarios and deterministic heuristic are used for both runtime variants; no ground-truth field enters the Temporal workflow or the simulator diagnosis function. These fixtures are intentionally simple and should not be presented as real production incidents.

## Experimental factors

- Runtime: baseline (whole-run retries) or durable (Temporal activity-level retries).
- Fault case: no failure; one diagnosis failure; one log-collection failure; two log-collection failures (exhaustion at a two-attempt limit).
- Five repeated executions of each scenario × fault case × runtime by default.
- Fixed seed 42 shuffles trial ordering; deterministic faults are attempt-index based, not random.
- Runtime order alternates by case; runs are serial, not concurrent.

## Collected metrics

- Completion rate: successful outcomes / trials.
- RCA accuracy (all): root cause matches label AND investigation completes / all trials; incomplete cases are counted as incorrect.
- Repeated logical step calls: sum of `max(0, attempts_per_step - 1)`.
- Total logical step calls: sum of reported attempt counts across four steps.
- Elapsed wall-clock time: measured around the public invocation in each runtime, including Temporal client connection and workflow scheduling, but excluding server/worker startup. Median and nearest-rank p95 are reported.

**Important fairness limitation:** the baseline calls in-process Python functions; durable execution uses a running Temporal service. Therefore durations reflect distinct infrastructures and are not an isolated measure of retry overhead. The retry-count comparison is more directly attributable to the retry boundary. Also, the baseline and durable implementations may account for timeouts differently; the current suite injects `ApplicationError` only.

## Run

For a fast baseline-only run, no Temporal server is necessary:

```bash
uv run python -m chamberloop.evaluation.runner --runtime baseline --repetitions 5
```

To compare both runtimes, first run `temporal server start-dev`, then in another terminal run `uv run chamberloop worker`; finally:

```bash
uv run python -m chamberloop.evaluation.runner --runtime both --repetitions 5 --seed 42 --output benchmarks/results/phase4
```

Outputs: `trials.json`, `summary.json`, `summary.csv`, `metadata.json`, `report.md`. Results should be regenerated locally and not committed as if they came from a production system.

## Known limitations and future work

No statistical generalization is claimed from five synthetic scenarios. This version does not benchmark real model providers or token consumption, enforce real service-call workloads, measure resource costs, test concurrency, or simulate worker restarts. Such tests require additional isolated experiments; do not substitute the deterministic mock with live model calls without controlling cost and output variance.

## Independent RCA-provider evaluation

The Phase 3 model-provider interface is evaluated separately from execution-runtime performance:

```bash
uv run python -m chamberloop.evaluation.rca_eval --provider mock
```

This scores validated, structured predictions against the held-out incident labels and writes `benchmarks/results/rca-eval.json`. The default `mock` provider uses the deterministic Phase 1 log-severity heuristic; it is **not an LLM performance result**. Output validity, accuracy, self-reported confidence, and diagnosis elapsed time are recorded.

A real provider can be evaluated **only by explicit opt-in** (may incur costs and send synthetic incident data to the configured provider):

```bash
uv run python -m chamberloop.evaluation.rca_eval \
  --provider openai --model gpt-4.1-mini --allow-paid-api
```

Do not interpret accuracy on five hand-authored incidents as generalizable. Structured-output validity is separate from RCA accuracy, and `confidence_uncalibrated` is not a measured probability of correctness.

## Plots

After generating the paired runtime summary, install the plotting dependency as a development dependency:

```bash
uv add --dev "matplotlib>=3.10,<4"
uv run python scripts/plot_phase4.py
```

The script writes `total_step_calls.png` and `repeated_step_calls.png` to the results directory. Plots compare logical counts; no graphical claim about latency or costs is made.
