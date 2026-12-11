# ChamberLoop fault-injection benchmark

- Runtimes: baseline, durable
- Scenarios: 5
- Replications per case: 5
- Attempt limit: 2

| Runtime | Failure | Trials | Completion | RCA accuracy | Mean calls | Repeated | Median ms | p95 ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| baseline | collect_logs ×1 | 25 | 100.0% | 100.0% | 6.00 | 2.00 | 0.0 | 0.0 |
| baseline | collect_logs ×2 | 25 | 0.0% | 0.0% | 4.00 | 2.00 | 0.0 | 0.0 |
| baseline | diagnose ×1 | 25 | 100.0% | 100.0% | 8.00 | 4.00 | 0.0 | 0.1 |
| baseline | none ×0 | 25 | 100.0% | 100.0% | 4.00 | 0.00 | 0.0 | 0.0 |
| durable | collect_logs ×1 | 25 | 100.0% | 100.0% | 5.00 | 1.00 | 1048.5 | 1059.2 |
| durable | collect_logs ×2 | 25 | 0.0% | 0.0% | 3.00 | 1.00 | 1035.6 | 1043.8 |
| durable | diagnose ×1 | 25 | 100.0% | 100.0% | 5.00 | 1.00 | 1044.7 | 1063.2 |
| durable | none ×0 | 25 | 100.0% | 100.0% | 4.00 | 0.00 | 31.9 | 42.9 |

## Interpretation cautions

- Synthetic, labeled incidents only. Accuracy is not production RCA accuracy.
- Durations include orchestration overhead and are not directly comparable.
- Step-call counts are logical attempts, not physical network requests.
- `rca_accuracy_all` counts incomplete investigations as incorrect.
- Live LLM costs, concurrency and worker-crash recovery are not measured.
