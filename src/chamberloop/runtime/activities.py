"""Activity boundaries: the only place simulated telemetry is read."""

from typing import Any

from temporalio import activity
from temporalio.exceptions import ApplicationError

from chamberloop.agents.providers import investigate
from chamberloop.simulation.tools import diagnose as rank_root_cause


def run_step(step: str, payload: dict[str, Any], attempt: int) -> dict[str, Any]:
    """Pure simulator adapter, independently testable without a Temporal server.

    Every invocation is a separate tool attempt. The retry policy belongs to Temporal.
    No ground-truth label is present in payload.
    """
    if attempt < 1:
        raise ValueError("attempt must be positive")
    if step == payload.get("fail_step") and attempt <= payload.get("fail_count", 0):
        raise ApplicationError(
            f"Injected failure in {step} (invocation {attempt})", type="InjectedFailure"
        )

    evidence = payload["evidence"]
    if step in ("collect_metrics", "collect_logs", "check_deployments"):
        key = {
            "collect_metrics": "metrics",
            "collect_logs": "logs",
            "check_deployments": "deployments",
        }[step]
        return {"attempts": attempt, "observations": evidence[key]}
    if step == "diagnose":
        from chamberloop.models.incident import Observation

        def items(key: str) -> tuple[Observation, ...]:
            return tuple(Observation(**observation) for observation in payload[key])

        prediction = rank_root_cause(items("metrics"), items("logs"), items("deployments"))
        return {"attempts": attempt, "prediction": prediction}
    raise ValueError(f"Unknown activity: {step}")


@activity.defn(name="collect_metrics")
async def collect_metrics(payload: dict[str, Any]) -> dict[str, Any]:
    return run_step("collect_metrics", payload, activity.info().attempt)


@activity.defn(name="collect_logs")
async def collect_logs(payload: dict[str, Any]) -> dict[str, Any]:
    return run_step("collect_logs", payload, activity.info().attempt)


@activity.defn(name="check_deployments")
async def check_deployments(payload: dict[str, Any]) -> dict[str, Any]:
    return run_step("check_deployments", payload, activity.info().attempt)


@activity.defn(name="diagnose")
async def diagnose(payload: dict[str, Any]) -> dict[str, Any]:
    # Keep failure injection and attempt counting consistent with Phase 2.
    attempt = activity.info().attempt
    if payload.get("provider", "heuristic") == "heuristic":
        return run_step("diagnose", payload, attempt)
    if payload.get("fail_step") == "diagnose" and attempt <= payload.get("fail_count", 0):
        raise ApplicationError(
            f"Injected failure in diagnose (invocation {attempt})", type="InjectedFailure"
        )
    result = await investigate(payload)
    return {
        "attempts": attempt,
        "prediction": result.root_cause,
        "rca": result.model_dump(),
    }


ACTIVITIES = [collect_metrics, collect_logs, check_deployments, diagnose]
