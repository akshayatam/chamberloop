"""Evaluate structured RCA providers against held-out synthetic incident labels."""

from __future__ import annotations

import argparse
import asyncio
import json
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from chamberloop.agents.providers import investigate
from chamberloop.simulation.fixtures import load_scenario


def build_evidence(incident: Any, *, provider: str, model: str | None) -> dict[str, Any]:
    """Never send incident ground truth to a model provider."""
    return {
        "provider": provider,
        "model": model,
        "metrics": [asdict(item) for item in incident.metrics],
        "logs": [asdict(item) for item in incident.logs],
        "deployments": [asdict(item) for item in incident.deployments],
    }


async def evaluate_rca(
    paths: list[Path], *, provider: str = "mock", model: str | None = None
) -> list[dict[str, Any]]:
    if provider not in ("mock", "openai"):
        raise ValueError("Provider must be 'mock' or 'openai'")
    results = []
    for path in paths:
        incident = load_scenario(path)
        started = time.perf_counter_ns()
        try:
            diagnosis = await investigate(build_evidence(incident, provider=provider, model=model))
            elapsed = (time.perf_counter_ns() - started) / 1_000_000
            results.append(
                {
                    "incident_id": incident.incident_id,
                    "provider": provider,
                    "model": model,
                    "prediction": diagnosis.root_cause,
                    "correct": diagnosis.root_cause == incident.ground_truth,
                    "confidence_uncalibrated": diagnosis.confidence,
                    "evidence_count": len(diagnosis.evidence),
                    "elapsed_ms": round(elapsed, 3),
                    "valid_output": True,
                    "error": None,
                }
            )
        except Exception as exc:
            results.append(
                {
                    "incident_id": incident.incident_id,
                    "provider": provider,
                    "model": model,
                    "prediction": None,
                    "correct": False,
                    "confidence_uncalibrated": None,
                    "evidence_count": 0,
                    "elapsed_ms": round((time.perf_counter_ns() - started) / 1_000_000, 3),
                    "valid_output": False,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
    return results


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=Path("benchmarks/scenarios"))
    parser.add_argument("--provider", choices=("mock", "openai"), default="mock")
    parser.add_argument("--model", default=None)
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/rca-eval.json"))
    parser.add_argument("--allow-paid-api", action="store_true")
    args = parser.parse_args()
    if args.provider == "openai" and not args.allow_paid_api:
        parser.error("OpenAI evaluation requires explicit --allow-paid-api (may incur charges)")
    paths = sorted(args.scenarios.glob("*.json"))
    if not paths:
        parser.error(f"No scenarios found in {args.scenarios}")
    results = await evaluate_rca(paths, provider=args.provider, model=args.model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    total = len(results)
    print(
        json.dumps(
            {
                "provider": args.provider,
                "scenarios": total,
                "valid_outputs": sum(row["valid_output"] for row in results),
                "accuracy_all": sum(row["correct"] for row in results) / total,
                "output": str(args.output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
