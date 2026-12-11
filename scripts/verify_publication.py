"""Verify Phase 4 summary, raw trials, and the published aggregate findings."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def verify(trials: list[dict], summary: list[dict]) -> dict[str, dict[str, int]]:
    if len(trials) != 200:
        raise ValueError(f"Expected 200 trials, found {len(trials)}")
    unique = {
        (r["scenario"], r["runtime"], r["seed"], r["failure_step"], r["failure_count"])
        for r in trials
    }
    if len(unique) != len(trials):
        raise ValueError("Trial identities are not unique")
    counts = Counter(r["runtime"] for r in trials)
    if counts != {"baseline": 100, "durable": 100}:
        raise ValueError(f"Unexpected runtime counts: {counts}")
    aggregate = defaultdict(lambda: {"total": 0, "repeated": 0, "completed": 0, "correct": 0})
    for row in trials:
        out = aggregate[row["runtime"]]
        out["total"] += row["total_step_calls"]
        out["repeated"] += row["repeated_step_calls"]
        out["completed"] += int(row["completed"])
        out["correct"] += int(row["correct"])
    expected = {
        "baseline": {"total": 550, "repeated": 200, "completed": 75, "correct": 75},
        "durable": {"total": 425, "repeated": 75, "completed": 75, "correct": 75},
    }
    if dict(aggregate) != expected:
        raise ValueError(f"Unexpected aggregate totals: {dict(aggregate)}")
    cases = {(r["runtime"], r["failure_step"], r["failure_count"]): r for r in summary}
    if len(cases) != 8:
        raise ValueError("Expected eight runtime/failure summary rows")
    for runtime in ("baseline", "durable"):
        for step, count in (("none", 0), ("collect_logs", 1), ("collect_logs", 2), ("diagnose", 1)):
            if cases[(runtime, step, count)]["trials"] != 25:
                raise ValueError(f"Expected 25 trials for {runtime}/{step}/{count}")
    return dict(aggregate)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--trials", type=Path, default=Path("benchmarks/results/phase4/trials.json")
    )
    parser.add_argument(
        "--summary", type=Path, default=Path("benchmarks/results/phase4/summary.json")
    )
    args = parser.parse_args()
    result = verify(json.loads(args.trials.read_text()), json.loads(args.summary.read_text()))
    print(json.dumps({"verified": True, "aggregates": result}, indent=2))


if __name__ == "__main__":
    main()
