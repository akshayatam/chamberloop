# ChamberLoop architecture

## Goal

Compare whole-investigation retries against step-level durable execution for AI-powered incident investigations, under repeatable fault injection.

## Planned stages

- **Phase 0:** typed Python package, CLI, configuration, and testing.
- **Phase 1:** labeled incident scenarios, simulated telemetry tools, baseline runner.
- **Phase 2:** Temporal workflows, retryable activities, resume and cancellation.
- **Phase 3:** incident investigation model adapter, structured RCA, FastAPI service.
- **Phase 4:** seeded fault injection, correctness scoring, recovery and execution benchmarks.
- **Phase 5:** plots, comparisons, limitations, and technical report.

## Evaluation boundary

Baseline and durable implementations must receive the same incident, operations, fault schedule, timeout budget, and retry limit. Models must not receive ground-truth root-cause labels. Report work avoided separately from overall runtime, because workflow durability has overhead when there are no failures.

## Implementation principles

- Keep orchestration separate from model calls and telemetry tooling.
- Use deterministic fixtures and seeded fault schedules.
- Avoid claiming production-scale guarantees from simulation.
- Record execution-level metrics and RCA correctness separately.
