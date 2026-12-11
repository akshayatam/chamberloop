"""Create two separate benchmark charts from Phase 4 CSV summary."""

import argparse
import csv
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("benchmarks/results/phase4/summary.csv"))
    parser.add_argument("--output", type=Path, default=Path("benchmarks/results/phase4"))
    args = parser.parse_args()

    import matplotlib.pyplot as plt

    with args.input.open(encoding="utf-8", newline="") as stream:
        records = list(csv.DictReader(stream))
    if not records:
        parser.error("Summary CSV has no rows")
    args.output.mkdir(parents=True, exist_ok=True)
    for field, filename, y_label in (
        ("mean_step_calls", "total_step_calls.png", "Mean logical step calls"),
        ("mean_repeated_calls", "repeated_step_calls.png", "Mean repeated step calls"),
    ):
        labels = [f"{r['runtime']}\n{r['failure_step']} ×{r['failure_count']}" for r in records]
        values = [float(r[field]) for r in records]
        fig, ax = plt.subplots(figsize=(max(9, len(labels)), 5))
        ax.bar(range(len(labels)), values)
        ax.set_xticks(range(len(labels)), labels, rotation=35, ha="right")
        ax.set_ylabel(y_label)
        ax.set_title("ChamberLoop — synthetic fault-injection benchmark")
        fig.tight_layout()
        fig.savefig(args.output / filename, dpi=150)
        plt.close(fig)
    print(f"Wrote two charts to {args.output}")


if __name__ == "__main__":
    main()
