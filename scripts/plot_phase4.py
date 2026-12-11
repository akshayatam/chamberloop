"""Generate grouped comparisons from ChamberLoop runtime benchmark summary.csv."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

CASE_ORDER = [
    ("none", 0, "No failure"),
    ("collect_logs", 1, "Logs ×1"),
    ("collect_logs", 2, "Logs ×2"),
    ("diagnose", 1, "Diagnosis ×1"),
]


def load_summary(path: Path) -> dict[tuple[str, str, int], dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        records = list(csv.DictReader(handle))
    if not records:
        raise ValueError(f"No benchmark rows in {path}")
    indexed = {
        (row["runtime"], row["failure_step"], int(row["failure_count"])): row for row in records
    }
    expected = {
        (runtime, step, count)
        for runtime in ("baseline", "durable")
        for step, count, _ in CASE_ORDER
    }
    missing = expected - indexed.keys()
    if missing:
        raise ValueError(f"Missing benchmark configurations: {sorted(missing)}")
    return indexed


def plot(indexed: dict, output: Path) -> None:
    import matplotlib.pyplot as plt

    output.mkdir(parents=True, exist_ok=True)
    for metric, filename, ylabel in (
        ("mean_step_calls", "total_step_calls.png", "Mean logical step calls"),
        ("mean_repeated_calls", "repeated_step_calls.png", "Mean repeated step calls"),
    ):
        labels = [label for _, _, label in CASE_ORDER]
        baseline = [
            float(indexed[("baseline", step, count)][metric]) for step, count, _ in CASE_ORDER
        ]
        durable = [
            float(indexed[("durable", step, count)][metric]) for step, count, _ in CASE_ORDER
        ]
        x = list(range(len(CASE_ORDER)))
        fig, ax = plt.subplots(figsize=(9, 4.8))
        left = ax.bar([i - 0.19 for i in x], baseline, width=0.38, label="Whole-run retry")
        right = ax.bar([i + 0.19 for i in x], durable, width=0.38, label="Temporal activities")
        ax.bar_label(left, fmt="%.1f", padding=3, fontsize=9)
        ax.bar_label(right, fmt="%.1f", padding=3, fontsize=9)
        ax.set_xticks(x, labels)
        ax.set_ylabel(ylabel)
        ax.set_title("ChamberLoop | Synthetic fault-injection benchmark")
        ax.set_ylim(0, max(baseline + durable + [1]) * 1.23)
        ax.legend(frameon=False)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        fig.savefig(output / filename, dpi=180)
        plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("benchmarks/results/phase4/summary.csv"))
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/phase4"))
    args = parser.parse_args()
    plot(load_summary(args.input), args.output)
    print(f"Wrote two charts to {args.output}")


if __name__ == "__main__":
    main()
