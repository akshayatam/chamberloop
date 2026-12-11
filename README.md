<div align="center">

# ChamberLoop

**When an agent fails, the investigation shouldn't start over.**

A reproducible experiment comparing whole-investigation retries with durable, activity-level retries in an incident-investigation workflow.

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![uv](https://img.shields.io/badge/managed_with-uv-DE5FE9)](https://docs.astral.sh/uv/)
[![Temporal](https://img.shields.io/badge/workflows-Temporal-141414)](https://temporal.io/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/tests-pytest-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)

</div>

## Why this exists

An incident-investigation agent may collect metrics, retrieve logs, inspect deployments, and produce a diagnosis. If diagnosis fails after the first three steps succeed, a coarse retry boundary needlessly repeats the completed work. ChamberLoop tests whether independently retryable Temporal activities avoid that waste and what overhead the orchestration layer introduces.

This is an **independent, synthetic engineering benchmark**, not a replication of Traversal's proprietary system or a demonstration of production-scale reliability. The project name is loosely inspired by the experimental test chambers of *Portal*; it is not affiliated with Valve or Traversal.

## Architecture

```text
                 Incident JSON / HTTP request
                           |
                +----------+----------+
                |                     |
        Whole-run baseline      Temporal workflow
         retries all steps      retries failed activity
                |                     |
                +----------+----------+
                           |
             collect_metrics -> collect_logs
                    -> check_deployments
                    -> diagnose
                           |
             structured result + call counts
                           |
               benchmark and RCA evaluation
```

The FastAPI service exposes asynchronous investigation endpoints backed by Temporal. A deterministic mock diagnosis is the default for infrastructure tests; an OpenAI provider is optional and scored separately. Model inference runs in activities, not inside deterministic workflow code.

## Results

The recorded Phase 4 run comprises **5 hand-authored incidents × 4 failure configurations × 5 repetitions × 2 runtimes = 200 trials** (seed 42, max attempts 2). Both runtimes use the same deterministic diagnosis heuristic.

| Metric across 100 trials per runtime | Whole-run baseline | Durable activities |
|---|---:|---:|
| Total logical step attempts | 550 | 425 |
| Repeated logical step attempts | 200 | 75 |
| Completed investigations | 75 | 75 |
| Correct completed diagnoses | 75 | 75 |

**22.7% fewer total step attempts**, and **62.5% fewer repeated step attempts** across the complete controlled suite. When diagnosis failed once, repeats dropped from 4 to 1 per investigation (**75% reduction**). Exhausted-retry cases failed in both implementations, as configured.

![Grouped comparison of total logical step calls](docs/assets/total_step_calls.png)

![Grouped comparison of repeated logical step calls](docs/assets/repeated_step_calls.png)

**Trade-off:** no-fault median wall-clock time was **0.015 ms** for the in-process baseline and **31.95 ms** for the Temporal runtime. A one-time failure typically took roughly **1.04 seconds** under Temporal's configured retry delay. These are not equivalent execution environments; the experiment does **not** demonstrate a latency improvement. Logical call counts are not physical network requests.

**Diagnosis caveat:** the five synthetic cases were correctly classified by the deterministic mock, but this is not a claim of 100% real-world RCA accuracy. An optional OpenAI run reported **0 valid outputs out of 5**; the failure cause has not yet been established, and that result must not be described as 0% model accuracy.

See [findings and limitations](docs/findings.md) and [benchmark methodology](docs/benchmark-methodology.md).

## Quick start

Requires [uv](https://docs.astral.sh/uv/), Python 3.12+, and the Temporal CLI for durable workflows. The published run was executed on Python 3.14.8 on macOS.

```bash
uv sync
uv run chamberloop --help
uv run pytest -v
uv run ruff check .
uv run ruff format --check .
```

Baseline-only (no Temporal required):

```bash
uv run python -m chamberloop.evaluation.runner --runtime baseline --seed 42 --repetitions 5
```

For a full paired run, start Temporal and a ChamberLoop worker in separate terminals:

```bash
temporal server start-dev
```

```bash
uv run chamberloop worker
```

Then in a third terminal:

```bash
uv run python -m chamberloop.evaluation.runner \
  --runtime both --seed 42 --repetitions 5 \
  --output benchmarks/results/phase4
uv run python scripts/verify_publication.py
uv run python scripts/plot_phase4.py
```

Generated outputs are in `benchmarks/results/phase4/`. The versioned benchmark summary is in `docs/data/`, with the figures in `docs/assets/`. A full reproduction requires a running local Temporal server and worker; results, particularly latency, can vary by machine and configuration.

## API

With Temporal and the worker running, start the API:

```bash
uv run uvicorn chamberloop.api.app:app --host 127.0.0.1 --port 8000
```

Browse `http://127.0.0.1:8000/docs` for endpoints to submit, inspect, and cancel investigations. This local developer API has no authentication or rate limiting; **do not expose it publicly**.

## RCA provider evaluation

```bash
uv run python -m chamberloop.evaluation.rca_eval --provider mock \
  --output benchmarks/results/rca-mock.json
```

The mock is a deterministic log-severity heuristic, **not** an LLM. The OpenAI provider is opt-in and may incur charges. Its results should be stored separately from mock results and inspected for per-case errors before reporting model accuracy. See [reproducibility instructions](docs/reproducibility.md).

## Repository guide

- `src/chamberloop/runtime/`: baseline runner, Temporal workflow, activities, worker.
- `src/chamberloop/agents/`: provider abstraction and validated RCA responses.
- `src/chamberloop/api/`: asynchronous investigation API.
- `src/chamberloop/evaluation/`: benchmark runner, scoring, reports.
- `benchmarks/scenarios/`: labeled synthetic incident fixtures.
- `docs/findings.md`: measured outcomes, trade-offs, and limits.
- `docs/architecture.md`: initial system-design notes.
- `docs/reproducibility.md`: experiment commands and verification.

## Research context

The work is motivated by [Traversal's engineering discussion of agent durability](https://www.traversal.com/blog/rebuilding-the-traversal-agent-runtime-on-temporal) and the separation between incident analysis and its execution infrastructure. ChamberLoop is an independent educational study and uses only synthetic incidents.
