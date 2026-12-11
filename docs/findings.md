# ChamberLoop: engineering findings

## Question

How much redundant logical work is eliminated by retrying just the failed incident-investigation step instead of restarting the entire investigation?

## Experimental setup

The Phase 4 experiment used five labeled synthetic incidents, four failure configurations, five repetitions, two runtimes, a fixed trial-order seed of 42 and a maximum of two attempts per failing unit of work. This produced **200 distinct runtime trials**. The baseline retries the whole investigation; the Temporal implementation retries individual activities. Both use the same deterministic diagnosis heuristic. The scenarios are simple and were written for this project, not sampled from production.

The dataset and run parameters are preserved in `docs/data/phase4-summary.json` and `docs/data/phase4-metadata.json`. Raw trials must be generated locally using the steps in `docs/reproducibility.md`.

## Main outcome

| Aggregate (100 trials per runtime) | Baseline | Durable |
|---|---:|---:|
| Total logical step attempts | 550 | 425 |
| Repeated logical step attempts | 200 | 75 |
| Completed | 75 | 75 |
| Correct completed diagnoses | 75 | 75 |

Reduction in repeated calls: `(200 - 75) / 200 = 62.5%`.

Reduction in all logical calls: `(550 - 425) / 550 = 22.73%`.

These results follow from the retry boundaries under the fixed fault model; repeated runs of deterministic scenarios do **not** constitute independent evidence that the effect generalizes to production.

## Per-case results

| Fault injection | Baseline total calls | Durable total calls | Baseline repeated | Durable repeated | Completion (both) |
|---|---:|---:|---:|---:|---:|
| No failure | 4 | 4 | 0 | 0 | 100% |
| Logs fail once | 6 | 5 | 2 | 1 | 100% |
| Logs fail twice | 4 | 3 | 2 | 1 | 0% |
| Diagnosis fails once | 8 | 5 | 4 | 1 | 100% |

Each cell summarizes 25 trials per runtime. Counts are mean logical attempts per trial. The twice-failing case exhausts the two-attempt cap, so completion is correctly zero for both runners. An incomplete run is counted as incorrect by `rca_accuracy_all` even though no actual diagnosis was emitted.

![Total logical step calls by injected failure](assets/total_step_calls.png)

![Repeated step calls by injected failure](assets/repeated_step_calls.png)

## Performance trade-off

| Scenario | Baseline median (ms) | Durable median (ms) |
|---|---:|---:|
| No failure | 0.015 | 31.950 |
| Logs fail once | 0.020 | 1048.492 |
| Logs fail twice | 0.011 | 1035.553 |
| Diagnosis fails once | 0.037 | 1044.659 |

The baseline is an in-process Python function; durable runs through a Temporal server and worker and incurs orchestration and retry-backoff latency. This benchmark therefore does **not** establish a latency or monetary-cost benefit. A production-like test with equally remote tools and variable task duration would be required for that comparison.

## Diagnosis evaluation is separate

The runtime experiment uses a **deterministic severity-based heuristic**, not an LLM. The mock RCA evaluation produced valid outputs for all five fixtures and classified all five correctly. That is a fixture sanity check, not an estimate of real incident diagnosis accuracy.

An opt-in `gpt-4.1-mini` evaluation reported **0 valid outputs / 5 scenarios**. Because the per-case error messages have not been reviewed here, the cause is unresolved. It may reflect API access, request compatibility, parsing or validation; it cannot be treated as an RCA model accuracy result. This is intentionally left as an open issue rather than reclassifying failed requests as wrong diagnoses.

## Limitations

- Five hand-authored synthetic cases only; the labels may favor the heuristic.
- Repetitions shuffle experiment order but do not introduce new independent faults.
- Counts are **logical activity/step attempts**, not measured external service requests, tokens, or money.
- No worker crash/restore demonstration, concurrency or resource saturation test.
- No real observability source or production incidents.
- Runtime timing is not a like-for-like infrastructure comparison.
- No statistical claim of improved completion rate: both runtimes complete exactly the same cases.

## Conclusions and next experiments

For the specified failure positions and retry limits, Temporal's smaller retry boundary reliably avoids re-running successful investigation steps. This is a **work-reduction result**, not a faster-runtime or higher-RCA-accuracy claim. The next useful experiments would replace the immediate mock tools with instrumented remote calls, add worker termination/restart recovery, and diagnose the live provider's invalid outputs before scoring model quality.
