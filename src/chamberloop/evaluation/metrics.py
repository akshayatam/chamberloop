"""Per-trial metrics and aggregate statistics."""

from __future__ import annotations

from collections import defaultdict
from statistics import mean, median
from typing import Any


def score_trial(
    *,
    scenario: str,
    runtime: str,
    seed: int,
    failure_step: str | None,
    failure_count: int,
    elapsed_ms: float,
    outcome: dict[str, Any],
    ground_truth: str,
) -> dict[str, Any]:
    """Keep labels in the evaluator; never include them in execution payloads."""
    completed = bool(outcome["completed"])
    predicted = outcome.get("prediction")
    calls = {name: int(value) for name, value in outcome["step_calls"].items()}
    return {
        "scenario": scenario,
        "runtime": runtime,
        "seed": seed,
        "failure_step": failure_step,
        "failure_count": failure_count,
        "completed": completed,
        "prediction": predicted,
        "correct": completed and predicted == ground_truth,
        "elapsed_ms": round(elapsed_ms, 3),
        "total_step_calls": sum(calls.values()),
        "repeated_step_calls": sum(max(0, count - 1) for count in calls.values()),
        "step_calls": calls,
        "failure_messages": list(outcome.get("failures", [])),
    }


def summarize(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Summarize by runtime and injected-failure setting; no unsupported confidence claims."""
    groups: dict[tuple[str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = (row["runtime"], row["failure_step"] or "none", row["failure_count"])
        groups[key].append(row)
    output = []
    for (runtime, step, count), trials in sorted(groups.items()):
        times = sorted(row["elapsed_ms"] for row in trials)
        p95 = times[max(0, (95 * len(times) + 99) // 100 - 1)]
        output.append(
            {
                "runtime": runtime,
                "failure_step": step,
                "failure_count": count,
                "trials": len(trials),
                "completion_rate": round(mean(row["completed"] for row in trials), 4),
                "rca_accuracy_all": round(mean(row["correct"] for row in trials), 4),
                "mean_step_calls": round(mean(row["total_step_calls"] for row in trials), 4),
                "mean_repeated_calls": round(mean(row["repeated_step_calls"] for row in trials), 4),
                "median_elapsed_ms": round(median(times), 3),
                "p95_elapsed_ms": round(p95, 3),
            }
        )
    return output
