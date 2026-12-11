"""Command-line interface for ChamberLoop."""

import asyncio
import json
from pathlib import Path

import typer

from chamberloop import __version__
from chamberloop.config import Settings
from chamberloop.runtime.baseline import run_baseline
from chamberloop.runtime.durable import run_durable
from chamberloop.runtime.worker import serve
from chamberloop.simulation.fixtures import load_scenario

app = typer.Typer(
    help="Fault-tolerant AI incident investigation experiments.", no_args_is_help=True
)


@app.callback()
def main() -> None:
    """ChamberLoop command-line interface."""


@app.command()
def doctor() -> None:
    """Print local configuration without contacting external services."""
    settings = Settings.from_env()
    typer.echo(f"ChamberLoop {__version__}")
    typer.echo(f"Temporal address: {settings.temporal_address}")
    typer.echo(f"Log level: {settings.log_level}")
    typer.echo("Status: configuration OK (external services not checked)")


@app.command()
def baseline(
    scenario: Path = typer.Option(
        ..., exists=True, dir_okay=False, help="Scenario JSON file"
    ),
    fail_step: str | None = typer.Option(None, help="Activity to fail initially"),
    fail_count: int = typer.Option(1, min=0, help="Number of injected failures"),
    max_attempts: int = typer.Option(2, min=1, help="Whole-run retry limit"),
) -> None:
    """Run a deterministic whole-investigation retry experiment."""
    incident = load_scenario(scenario)
    result = run_baseline(
        incident, fail_step=fail_step, fail_count=fail_count, max_attempts=max_attempts
    )
    typer.echo(json.dumps(result.to_dict(), indent=2))
    if not result.completed:
        raise typer.Exit(code=1)


@app.command()
def worker() -> None:
    """Run the Temporal activity worker (requires Temporal server)."""
    asyncio.run(serve())


@app.command()
def durable(
    scenario: Path = typer.Option(
        ..., exists=True, dir_okay=False, help="Scenario JSON file"
    ),
    fail_step: str | None = typer.Option(None, help="Activity to fail initially"),
    fail_count: int = typer.Option(0, min=0, help="Number of injected failures"),
    max_attempts: int = typer.Option(2, min=1, help="Per-activity attempt limit"),
) -> None:
    """Execute an incident with durable, independently retryable activities."""
    incident = load_scenario(scenario)
    result = asyncio.run(
        run_durable(
            incident,
            address=Settings.from_env().temporal_address,
            fail_step=fail_step,
            fail_count=fail_count,
            max_attempts=max_attempts,
        )
    )
    typer.echo(json.dumps(result, indent=2))
    if not result["completed"]:
        raise typer.Exit(code=1)
