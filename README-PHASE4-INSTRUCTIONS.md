# Phase 4 installation

1. Confirm Phase 3 is merged and create `feat/fault-evaluation` from main.
2. Unzip this patch **at your repository root**, preserving directories. No existing source files are overwritten.
3. Run `uv run ruff check --fix .` then `uv run ruff format .`.
4. Run `uv run pytest -v` (Temporal integration remains intentionally opt-in).
5. Run `uv run python -m chamberloop.evaluation.runner --runtime baseline --repetitions 5`.
6. For paired runs, start the Temporal dev server and ChamberLoop worker, then use `--runtime both`.
7. Review `docs/benchmark-methodology.md` before interpreting performance metrics.

**Important:** if your Python SDK, worker setup, or original package files have diverged, run the suite locally and adjust compatibility there; this patch was validated without a live Temporal SDK runtime.

Optional: `uv add --dev "matplotlib>=3.10,<4"` and `uv run python scripts/plot_phase4.py` for two reproducible charts.
Use `uv run python -m chamberloop.evaluation.rca_eval --provider mock` to score the deterministic Phase 3 mock provider separately.
