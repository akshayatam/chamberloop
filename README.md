<div align="center">

# ChamberLoop

**When an agent fails, the investigation should not start over.**

Fault-tolerant execution and evaluation for AI-powered incident investigations.

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Managed with uv](https://img.shields.io/badge/managed%20with-uv-DE5FE9)](https://docs.astral.sh/uv/)

</div>

## Research questions

1. Does step-level checkpointing improve investigation completion under failures?
2. How many redundant calls and how much recovery time can durable execution save?
3. Can we score AI root-cause investigations reliably on labeled incidents?

## Development status

**Phase 0 — Repository foundation.** No incident runner, Temporal runtime, model integration, or benchmark results yet.

## Getting started

Prerequisite: [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run chamberloop --help
uv run chamberloop doctor
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

`doctor` currently validates local configuration only; it does not connect to Temporal.

## Architecture and roadmap

See [docs/architecture.md](docs/architecture.md).

## Attribution

The name loosely references the test chambers and repeatable experiments in *Portal 2*. This is an independent engineering project, not affiliated with Valve or Traversal.

## Phase 1: Baseline investigation

Run a deterministic incident investigation with an optional injected failure:

```bash
uv run chamberloop baseline \
  --scenario benchmarks/scenarios/db_pool_exhaustion.json \
  --fail-step diagnose --fail-count 1 --max-attempts 2
```

The command prints structured JSON including completion status, retries,
per-step invocations and repeated attempts. For implementation details and
limitations, see [Baseline methodology](docs/methodology.md).
