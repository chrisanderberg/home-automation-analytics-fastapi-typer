"""Offline scenario discovery and evidence generation."""
import csv
from pathlib import Path
import shlex
from typing import Annotated

import typer

from analytics.demo_catalog import CATALOG, Control
from analytics.calculations import EVIDENCE_FIELDS

app = typer.Typer()


@app.callback()
def main() -> None:
    """Discover and generate offline examples."""


@app.command('list')
def list_scenarios() -> None:
    """List available scenarios and their current availability."""
    for scenario in CATALOG:
        typer.echo(f'{scenario.name} v{scenario.version}: {scenario.description} '
                   'offline generation; service-compatible data, service loading not yet available.')


def write_evidence(path: Path, control: Control) -> None:
    totals: dict[tuple[str, str, str], list[int]] = {}
    for observation in control.observations:
        key = (observation.model, observation.condition, observation.variant)
        counters = totals.setdefault(key, [0, 0, 0, 0])
        for index, value in enumerate(observation.counters):
            counters[index] += value
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(EVIDENCE_FIELDS)
        for key, counters in totals.items():
            writer.writerow((*key, *counters))


@app.command()
def generate(
    output: Annotated[Path, typer.Option(help='Directory for per-control evidence CSV files.')],
    scenario: Annotated[str | None, typer.Option()] = None,
    all_scenarios: Annotated[bool, typer.Option('--all')] = False,
) -> None:
    """Generate a selected scenario or the complete catalog, without a service."""
    if (scenario is None) == (not all_scenarios):
        raise typer.BadParameter('Select exactly one of --scenario NAME or --all')
    selected = [item for item in CATALOG if all_scenarios or item.name == scenario]
    if not selected:
        raise typer.BadParameter(f'Unknown scenario: {scenario}. Use haa-demo list.')
    try:
        for item in selected:
            directory = output / f'{item.name}-v{item.version}'
            directory.mkdir(parents=True, exist_ok=True)
            for control in item.controls:
                path = directory / f'{control.definition.id}.csv'
                write_evidence(path, control)
                typer.echo(f'Evidence: {path}')
                variants = [variant.id for variant in control.variants]
                for variant in variants:
                    typer.echo(shlex.join(['haa-report', 'view', str(path), variant, '--details']))
                typer.echo(shlex.join(['haa-report', 'compare', str(path), *variants, '--details']))
            for expectation in item.expectations:
                typer.echo(expectation)
    except OSError as error:
        typer.echo(f'Error: {error}', err=True)
        raise typer.Exit(1) from error
