"""Deterministic transient failures shared across runtime implementations."""

from dataclasses import dataclass, field

STEPS = ("collect_metrics", "collect_logs", "check_deployments", "diagnose")


class InjectedFailure(RuntimeError):
    """Failure intentionally triggered during a benchmark trial."""


@dataclass
class FailureInjector:
    fail_step: str | None = None
    fail_count: int = 0
    invocations: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.fail_step is not None and self.fail_step not in STEPS:
            raise ValueError(f"Invalid fail_step: {self.fail_step}")
        if self.fail_count < 0:
            raise ValueError("fail_count must be nonnegative")

    def before(self, step: str) -> None:
        count = self.invocations.get(step, 0) + 1
        self.invocations[step] = count
        if step == self.fail_step and count <= self.fail_count:
            raise InjectedFailure(f"Injected failure in {step} (invocation {count})")
