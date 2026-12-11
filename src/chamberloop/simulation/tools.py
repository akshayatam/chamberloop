"""Read-only simulated telemetry tools and a simple RCA heuristic."""

from chamberloop.models.incident import Incident, Observation


def collect_metrics(incident: Incident) -> tuple[Observation, ...]:
    return incident.metrics


def collect_logs(incident: Incident) -> tuple[Observation, ...]:
    return incident.logs


def check_deployments(incident: Incident) -> tuple[Observation, ...]:
    return incident.deployments


def diagnose(
    metrics: tuple[Observation, ...],
    logs: tuple[Observation, ...],
    deployments: tuple[Observation, ...],
) -> str | None:
    """Rank earliest high-severity log; never read the ground-truth label."""
    # This deliberately simple heuristic ignores metrics and deployments.
    del metrics, deployments
    if not logs:
        return None
    most_likely = min(
        logs, key=lambda obs: (-obs.severity, obs.timestamp_ms, obs.service)
    )
    return most_likely.service
