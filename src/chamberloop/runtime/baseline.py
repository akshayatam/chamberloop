"""Whole-run retry baseline: completed steps are repeated after a failure."""

from dataclasses import dataclass

from chamberloop.models.incident import Incident
from chamberloop.simulation import tools
from chamberloop.simulation.failures import STEPS, FailureInjector, InjectedFailure


@dataclass(frozen=True)
class BaselineResult:
    incident_id: str
    completed: bool
    attempts: int
    prediction: str | None
    correct: bool | None
    total_step_calls: int
    repeated_step_calls: int
    failures: tuple[str, ...]
    step_calls: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "incident_id": self.incident_id,
            "completed": self.completed,
            "attempts": self.attempts,
            "prediction": self.prediction,
            "correct": self.correct,
            "total_step_calls": self.total_step_calls,
            "repeated_step_calls": self.repeated_step_calls,
            "failures": list(self.failures),
            "step_calls": dict(self.step_calls),
        }


def run_baseline(
    incident: Incident,
    *,
    fail_step: str | None = None,
    fail_count: int = 0,
    max_attempts: int = 2,
) -> BaselineResult:
    """Retry the entire four-step investigation, including completed reads."""
    if max_attempts < 1:
        raise ValueError("max_attempts must be positive")
    injector = FailureInjector(fail_step=fail_step, fail_count=fail_count)
    failures: list[str] = []
    prediction: str | None = None
    completed = False
    attempts = 0

    for attempt in range(1, max_attempts + 1):
        attempts = attempt
        try:
            injector.before(STEPS[0])
            metrics = tools.collect_metrics(incident)
            injector.before(STEPS[1])
            logs = tools.collect_logs(incident)
            injector.before(STEPS[2])
            deployments = tools.check_deployments(incident)
            injector.before(STEPS[3])
            prediction = tools.diagnose(metrics, logs, deployments)
            completed = True
            break
        except InjectedFailure as exc:
            failures.append(str(exc))

    calls = {step: injector.invocations.get(step, 0) for step in STEPS}
    return BaselineResult(
        incident_id=incident.incident_id,
        completed=completed,
        attempts=attempts,
        prediction=prediction,
        correct=(prediction == incident.ground_truth)
        if completed and prediction
        else None,
        total_step_calls=sum(calls.values()),
        repeated_step_calls=sum(max(0, count - 1) for count in calls.values()),
        failures=tuple(failures),
        step_calls=calls,
    )
