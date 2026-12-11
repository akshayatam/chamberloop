# ChamberLoop — Phase 2 patch

This is an overlay, not a full repository. Apply it on top of merged Phase 1.

## Branch

```bash
git switch main
git pull --ff-only origin main
git switch -c feat/durable-workflows
```

Copy the **source and docs files** from this archive into your repository.
`src/chamberloop/cli.py` is a full replacement based on Phase 1; keep any local
changes you made to it after Phase 1 and manually integrate the two commands if needed.

## Dependency

```bash
uv add 'temporalio>=1.33,<2'
uv sync
```

Do not replace your `pyproject.toml` or `uv.lock`; uv maintains both.

## Local execution

Install Temporal CLI on macOS if necessary:

```bash
brew install temporal
```

Terminal A:

```bash
temporal server start-dev
```

Terminal B:

```bash
uv run chamberloop worker
```

Terminal C:

```bash
uv run chamberloop baseline --scenario benchmarks/scenarios/db_pool_exhaustion.json --fail-step diagnose --fail-count 1 --max-attempts 2
uv run chamberloop durable --scenario benchmarks/scenarios/db_pool_exhaustion.json --fail-step diagnose --fail-count 1 --max-attempts 2
```

## Validation

```bash
uv run ruff check .
uv run ruff format .
uv run ruff format --check .
uv run pytest -v
CHAMBERLOOP_TEMPORAL_INTEGRATION=1 uv run pytest -v tests/test_temporal_integration.py
```

Important: The integration test runs its own worker and requires only the server,
not an additional `chamberloop worker` process.

Expected outcomes for `diagnose` failing once:

- Baseline: 8 total step attempts, 4 repeated.
- Durable: 5 total step attempts, 1 repeated.

These numbers describe the designed fault-injection experiment. Verify them from
actual output before claiming results in the README or resume.
