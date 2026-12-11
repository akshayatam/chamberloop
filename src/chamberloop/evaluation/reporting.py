"""Write benchmark artifacts without requiring external data-frame libraries."""

import csv
import json
from pathlib import Path
from typing import Any


def write_reports(
    output_dir: Path,
    rows: list[dict[str, Any]],
    summary: list[dict[str, Any]],
    metadata: dict[str, Any],
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "trials.json").write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    (output_dir / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    if summary:
        with (output_dir / "summary.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(summary[0]))
            writer.writeheader()
            writer.writerows(summary)
    markdown = [
        "# ChamberLoop fault-injection benchmark",
        "",
        f"- Runtimes: {', '.join(metadata['runtimes'])}",
        f"- Scenarios: {metadata['scenario_count']}",
        f"- Replications per case: {metadata['repetitions']}",
        f"- Attempt limit: {metadata['max_attempts']}",
        "",
        (
            "| Runtime | Failure | Trials | Completion | RCA accuracy | "
            "Mean calls | Repeated | Median ms | p95 ms |"
        ),
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for item in summary:
        failure = f"{item['failure_step']} ×{item['failure_count']}"
        markdown.append(
            f"| {item['runtime']} | {failure} | {item['trials']} | "
            f"{item['completion_rate']:.1%} | {item['rca_accuracy_all']:.1%} | "
            f"{item['mean_step_calls']:.2f} | {item['mean_repeated_calls']:.2f} | "
            f"{item['median_elapsed_ms']:.1f} | {item['p95_elapsed_ms']:.1f} |"
        )
    markdown.extend(
        [
            "",
            "## Interpretation cautions",
            "",
            "- Synthetic, labeled incidents only. Accuracy is not production RCA accuracy.",
            "- Durations include orchestration overhead and are not directly comparable.",
            "- Step-call counts are logical attempts, not physical network requests.",
            "- `rca_accuracy_all` counts incomplete investigations as incorrect.",
            "- Live LLM costs, concurrency and worker-crash recovery are not measured.",
            "",
        ]
    )
    (output_dir / "report.md").write_text("\n".join(markdown), encoding="utf-8")
