# ChamberLoop Phase 3 patch

Apply on `feat/ai-investigation-api` after updating from merged `main`.

The patch adds files in `src/chamberloop/agents`, `src/chamberloop/api`,
`tests/test_agents.py`, `tests/test_api.py`, `docs/ai-investigation-api.md`
and **replaces only** `src/chamberloop/runtime/activities.py` and
`src/chamberloop/runtime/workflow.py` to retain Phase 2 semantics while
allowing the diagnosis activity to use an AI provider.

Update dependencies with:

```bash
uv add 'fastapi>=0.115,<1' 'uvicorn>=0.34,<1' 'pydantic>=2,<3' 'openai>=1.70,<3'
uv add --dev 'httpx>=0.28,<1'
```

Run `uv run ruff format .`, `uv run ruff check .`, and `uv run pytest -v`.

Run Temporal dev server, ChamberLoop worker, and uvicorn on separate terminals.
See `docs/ai-investigation-api.md` for API commands. The default `mock` provider
is deterministic, and the `openai` provider requires credentials on the worker.

Do not commit this instruction file; keep the documentation under docs/.
