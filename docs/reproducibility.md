# Reproducing ChamberLoop experiments

## Environment

The provided Phase 4 figures were produced on macOS with Python 3.14.8, five synthetic scenarios, Temporal locally, and seed 42. Results depend on the exact SDK, Temporal server, installed dependencies, local load, and retry settings. Use `uv.lock` in the repository when recreating the environment.

## Prepare

```bash
uv sync
uv run pytest -v
uv run ruff check .
uv run ruff format --check .
```

The default suite skips live Temporal integration tests unless `CHAMBERLOOP_TEMPORAL_INTEGRATION=1` is set.

Start local Temporal in terminal A:

```bash
temporal server start-dev
```

Start the worker in terminal B:

```bash
uv run chamberloop worker
```

In terminal C, run the benchmark:

```bash
uv run python -m chamberloop.evaluation.runner \
  --runtime both --repetitions 5 --seed 42 --max-attempts 2 \
  --output benchmarks/results/phase4
uv run python scripts/verify_publication.py \
  --trials benchmarks/results/phase4/trials.json \
  --summary benchmarks/results/phase4/summary.json
uv run python scripts/plot_phase4.py \
  --input benchmarks/results/phase4/summary.csv \
  --output benchmarks/results/phase4
```

The verification script explicitly expects the recorded Phase 4 dataset's exact cardinalities and aggregate counts; it is a **snapshot regression check**, not a generic tool for arbitrary benchmark configurations. If you deliberately change incident scenarios, fault cases or retry settings, update that check only after reviewing the new data.

For the integration tests:

```bash
CHAMBERLOOP_TEMPORAL_INTEGRATION=1 \
  uv run pytest -v tests/test_temporal_integration.py tests/test_ai_temporal_integration.py
```

## Generated data

- `trials.json`: individual trial records and actual logical attempt counts.
- `summary.json` and `summary.csv`: eight runtime/failure aggregate rows.
- `metadata.json`: scenario count, seed, failure cases, maximum attempts.
- `report.md`: generated summary and measurement caveats.
- `total_step_calls.png` and `repeated_step_calls.png`: grouped plots.

The version-controlled publication snapshots are in `docs/data/` and `docs/assets/`, so README images render without requiring readers to run the benchmark. Generated files should not be mistaken for production telemetry.

## RCA providers

Test the deterministic provider without external credentials:

```bash
uv run python -m chamberloop.evaluation.rca_eval \
  --provider mock --output benchmarks/results/rca-mock.json
```

To investigate the optional OpenAI provider (API cost and data egress possible):

```bash
uv run python -m chamberloop.evaluation.rca_eval \
  --provider openai --model gpt-4.1-mini --allow-paid-api \
  --output benchmarks/results/rca-openai.json
```

**Inspect per-case `error` strings** and distinguish unavailable responses from invalid JSON, schema failures, incorrect root causes, and evidence-reference failures. Never count a request/validation failure as an incorrect root-cause prediction in a model accuracy comparison. Keep the provider output files separate; `rca_eval.py` overwrites its `--output` target.

## Attribution and claims

Use language such as "reduced repeated logical step attempts by 62.5% across 200 synthetic benchmark trials" rather than "improved recovery time" or "increased production reliability." The run includes no external LLM in the runtime comparison, no production incidents and no worker-crash recovery trials.
