"""CLI benchmark runner: python -m chamberloop.evaluation.runner --help."""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import time
from pathlib import Path
from typing import Any

from chamberloop.runtime.baseline import run_baseline
from chamberloop.simulation.fixtures import load_scenario

from .metrics import score_trial, summarize
from .reporting import write_reports

DEFAULT_SCENARIOS = Path("benchmarks/scenarios")
DEFAULT_OUTPUT = Path("benchmarks/results/phase4")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--repetitions", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-attempts", type=int, default=2)
    parser.add_argument("--runtime", choices=("baseline", "durable", "both"), default="baseline")
    parser.add_argument("--temporal-address", default="localhost:7233")
    return parser.parse_args()


def scenario_paths(root: Path) -> list[Path]:
    if not root.is_dir():
        raise ValueError(f"Scenario directory not found: {root}")
    paths = sorted(root.glob("*.json"))
    if not paths:
        raise ValueError(f"No scenario JSON files found in: {root}")
    return paths


async def execute_suite(
    *,
    paths: list[Path],
    runtimes: tuple[str, ...],
    repetitions: int,
    seed: int,
    max_attempts: int,
    temporal_address: str = "localhost:7233",
) -> list[dict[str, Any]]:
    """Use identical cases across runtimes and alternate runtime order to limit drift."""
    if repetitions < 1 or max_attempts < 1:
        raise ValueError("repetitions and max_attempts must be positive")
    incidents = [load_scenario(path) for path in paths]
    names = [incident.incident_id for incident in incidents]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate incident IDs in scenario directory")

    # No randomness inside failure injection itself. This shuffle changes trial order only.
    cases = [
        (incident, fail_step, fail_count, rep)
        for incident in incidents
        for fail_step, fail_count in (
            (None, 0),
            ("diagnose", 1),
            ("collect_logs", 1),
            ("collect_logs", 2),
        )
        for rep in range(repetitions)
    ]
    random.Random(seed).shuffle(cases)
    rows: list[dict[str, Any]] = []
    for idx, (incident, step, failure_count, rep) in enumerate(cases):
        ordered = runtimes if idx % 2 == 0 else tuple(reversed(runtimes))
        for runtime in ordered:
            start = time.perf_counter_ns()
            if runtime == "baseline":
                result = run_baseline(
                    incident,
                    fail_step=step,
                    fail_count=failure_count,
                    max_attempts=max_attempts,
                ).to_dict()
            elif runtime == "durable":
                # Import only when needed; baseline mode works without a Temporal server.
                from chamberloop.runtime.durable import run_durable

                result = await run_durable(
                    incident,
                    address=temporal_address,
                    fail_step=step,
                    fail_count=failure_count,
                    max_attempts=max_attempts,
                )
            else:
                raise ValueError(f"Unknown runtime: {runtime}")
            elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
            rows.append(
                score_trial(
                    scenario=incident.incident_id,
                    runtime=runtime,
                    seed=seed + rep,
                    failure_step=step,
                    failure_count=failure_count,
                    elapsed_ms=elapsed_ms,
                    outcome=result,
                    ground_truth=incident.ground_truth,
                )
            )
    return rows


async def main() -> None:
    args = parse_args()
    paths = scenario_paths(args.scenarios)
    runtimes = ("baseline", "durable") if args.runtime == "both" else (args.runtime,)
    rows = await execute_suite(
        paths=paths,
        runtimes=runtimes,
        repetitions=args.repetitions,
        seed=args.seed,
        max_attempts=args.max_attempts,
        temporal_address=args.temporal_address,
    )
    summary = summarize(rows)
    metadata = {
        "runtimes": list(runtimes),
        "scenario_count": len(paths),
        "repetitions": args.repetitions,
        "seed": args.seed,
        "max_attempts": args.max_attempts,
        "failure_cases": ["none", "diagnose:1", "collect_logs:1", "collect_logs:2"],
        "note": (
            "Both runtimes use the deterministic heuristic, not the API LLM. "
            "Use the separate RCA evaluator for provider scoring."
        ),
    }
    write_reports(args.output, rows, summary, metadata)
    print(
        json.dumps(
            {"trials": len(rows), "output": str(args.output), "summary": summary},
            indent=2,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
