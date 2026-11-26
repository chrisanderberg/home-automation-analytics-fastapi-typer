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
        typer.echo(f'{scenario.name} v{scenario.version}: {scenario.description} ' +
                   ('offline generation and service seed/verify.' if scenario.service_supported else 'CLI-only, offline-only.'))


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
                if len(variants) == 2:
                    typer.echo(shlex.join(['haa-report', 'compare', str(path), *variants, '--details']))
            for expectation in item.expectations:
                typer.echo(expectation)
    except OSError as error:
        typer.echo(f'Error: {error}', err=True)
        raise typer.Exit(1) from error


def service_operation(url: str, output: Path, scenario: str | None, all_scenarios: bool, seed: bool) -> None:
    from analytics.demo_service import Service, ServiceError, run_scenario

    if (scenario is None) == (not all_scenarios):
        raise typer.BadParameter('Select exactly one of --scenario NAME or --all')
    selected = [item for item in CATALOG if all_scenarios or item.name == scenario]
    if not selected:
        raise typer.BadParameter(f'Unknown scenario: {scenario}. Use haa-demo list.')
    completed: list[str] = []
    try:
        service = Service(url)
        for item in selected:
            if not item.service_supported:
                if not all_scenarios:
                    raise ServiceError(f'{item.name}: offline-only; use haa-demo generate')
                typer.echo(f'{item.name}: offline-only, skipped')
                continue
            typer.echo(f'{item.name} v{item.version}: {"seeding" if seed else "verifying"}')
            run_scenario(service, item, output, seed)
            completed.append(item.name)
    except (ServiceError, OSError, ValueError) as error:
        typer.echo(f'Error: {error}. Completed scenarios: {", ".join(completed) or "none"}', err=True)
        raise typer.Exit(1) from None


@app.command()
def seed(
    url: Annotated[str, typer.Option(help='Explicit target service URL.')],
    output: Annotated[Path, typer.Option()] = Path('demo-output'),
    scenario: Annotated[str | None, typer.Option()] = None,
    all_scenarios: Annotated[bool, typer.Option('--all')] = False,
) -> None:
    """Load or resume a scenario and verify its definitions, history and evidence."""
    service_operation(url, output, scenario, all_scenarios, True)


@app.command()
def verify(
    url: Annotated[str, typer.Option(help='Explicit target service URL.')],
    output: Annotated[Path, typer.Option()] = Path('demo-output'),
    scenario: Annotated[str | None, typer.Option()] = None,
    all_scenarios: Annotated[bool, typer.Option('--all')] = False,
) -> None:
    """Verify a complete scenario and export evidence without changing service data."""
    service_operation(url, output, scenario, all_scenarios, False)


@app.command()
def clean(
    url: Annotated[str, typer.Option(help='Explicit target service URL.')],
    scenario: Annotated[str | None, typer.Option()] = None,
    all_scenarios: Annotated[bool, typer.Option('--all')] = False,
) -> None:
    """Remove verified owned scenarios, including valid interrupted seeds."""
    from analytics.demo_service import Service, ServiceError

    if (scenario is None) == (not all_scenarios):
        raise typer.BadParameter('Select exactly one of --scenario NAME or --all')
    selected = [item for item in CATALOG if all_scenarios or item.name == scenario]
    if not selected:
        raise typer.BadParameter(f'Unknown scenario: {scenario}. Use haa-demo list.')
    completed: list[str] = []
    try:
        service = Service(url)
        for item in selected:
            if not item.service_supported:
                if not all_scenarios:
                    raise ServiceError(f'{item.name}: offline-only; use haa-demo generate')
                typer.echo(f'{item.name}: offline-only, skipped')
                continue
            service.request(f'/seeds/{item.name}/{item.version}', method='DELETE')
            typer.echo(f'{item.name} v{item.version}: cleaned')
            completed.append(item.name)
    except (ServiceError, ValueError) as error:
        typer.echo(f'Error: {error}. Completed scenarios: {", ".join(completed) or "none"}', err=True)
        raise typer.Exit(1) from None
