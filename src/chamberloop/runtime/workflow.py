"""Durable workflow: a successful step is never re-executed after activity failure."""

from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy
from temporalio.exceptions import ActivityError

STEPS = ("collect_metrics", "collect_logs", "check_deployments", "diagnose")


@workflow.defn
class InvestigationWorkflow:
    @workflow.run
    async def run(self, request: dict[str, Any]) -> dict[str, Any]:
        # Pure orchestration only. No I/O, wall-clock calls, or random values here.
        max_attempts = request["max_attempts"]
        policy = RetryPolicy(
            initial_interval=timedelta(milliseconds=100),
            backoff_coefficient=1.0,
            maximum_interval=timedelta(milliseconds=100),
            maximum_attempts=max_attempts,
        )
        calls = dict.fromkeys(STEPS, 0)
        failures: list[str] = []
        evidence: dict[str, list[dict[str, Any]]] = {}
        prediction = None
        rca = None
        completed = False

        for step in STEPS:
            args = {
                "evidence": request["evidence"],
                "fail_step": request["fail_step"],
                "fail_count": request["fail_count"],
            }
            if step == "diagnose":
                args.update(evidence)
                args["provider"] = request.get("provider", "heuristic")
                args["model"] = request.get("model")
            try:
                result = await workflow.execute_activity(
                    step,
                    args,
                    start_to_close_timeout=timedelta(seconds=45 if step == "diagnose" else 15),
                    retry_policy=policy,
                    result_type=dict,
                )
                calls[step] = result["attempts"]
                if request["fail_step"] == step:
                    failures.extend(
                        f"Injected failure in {step} (invocation {n})"
                        for n in range(1, calls[step])
                    )
                if step == "diagnose":
                    prediction = result["prediction"]
                    rca = result.get("rca")
                    completed = True
                else:
                    key = {
                        "collect_metrics": "metrics",
                        "collect_logs": "logs",
                        "check_deployments": "deployments",
                    }[step]
                    evidence[key] = result["observations"]
            except ActivityError:
                # This benchmark only injects transient activity errors; other
                # activity failures must remain visible rather than being silently
                # reported as expected injected failures.
                if request["fail_step"] != step:
                    raise
                calls[step] = max_attempts
                failures.extend(
                    f"Injected failure in {step} (invocation {n})"
                    for n in range(1, min(max_attempts, request["fail_count"]) + 1)
                )
                break

        return {
            "incident_id": request["incident_id"],
            "completed": completed,
            "prediction": prediction,
            "rca": rca,
            "total_step_calls": sum(calls.values()),
            "repeated_step_calls": sum(max(0, n - 1) for n in calls.values()),
            "step_calls": calls,
            "failures": failures,
        }
