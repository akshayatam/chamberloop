"""Command-line interface for ChamberLoop."""

import typer

from chamberloop import __version__
from chamberloop.config import Settings

app = typer.Typer(
    help="Fault-tolerant AI incident investigation experiments.",
    no_args_is_help=True,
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
