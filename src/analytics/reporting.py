"""Offline evidence reports. This module has no service or database imports."""
import sys
import csv
import io
import re

from rich.cells import cell_len
from rich.console import Console
from rich.table import Table
from rich.text import Text
from pathlib import Path
from typing import Annotated

import typer

from analytics.calculations import EVIDENCE_FIELDS, Evidence, comparison, ranking

app = typer.Typer(no_args_is_help=True)


@app.callback()
def main() -> None:
    """Report on one control's saved evidence without a running service."""


def read_evidence(path: Path) -> list[Evidence]:
    with path.open(encoding='utf-8', newline='') as source:
        reader = csv.reader(source, strict=True)
        if next(reader, None) != list(EVIDENCE_FIELDS):
            raise ValueError('Expected the exact seven-column evidence header')
        rows = []
        seen: set[tuple[str, str, str]] = set()
        for line, fields in enumerate(reader, start=2):
            if len(fields) != 7 or any(not value.strip() for value in fields[:3]):
                raise ValueError(f'Row {line}: expected three nonempty identifiers and four counters')
            identity = (fields[0], fields[1], fields[2])
            if identity in seen:
                raise ValueError(f'Row {line}: duplicate model-condition-variant combination')
            seen.add(identity)
            counters = []
            for value in fields[3:]:
                if not re.fullmatch(r'[0-9]+', value):
                    raise ValueError(f'Row {line}: counters must be nonnegative decimal integers')
                counter = int(value)
                if counter > 9223372036854775807:
                    raise ValueError(f'Row {line}: counter exceeds 9223372036854775807')
                counters.append(counter)
            rows.append(Evidence(*identity, *counters))
        return rows


@app.command()
def view(input: Path, variant: str, details: bool = False) -> None:
    """View global ranks. Use --details for score and evidence tables with diagnostics."""
    try:
        rows = read_evidence(input)
        selected = [row for row in rows if row.variant == variant]
        if rows and not selected:
            raise ValueError(f'Unavailable variant: {variant}')
        result = ranking(selected)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        typer.echo(f'Error: {error}', err=True)
        raise typer.Exit(1) from error
    from analytics.view_rendering import render_view
    render_view(variant, result, details)


@app.command()
def compare(input: Path, before: str, after: str,
            details: Annotated[bool, typer.Option()] = False) -> None:
    """Compare INPUT BEFORE AFTER. Use --details for paired score and evidence tables."""
    left, right = before, after
    try:
        if left == right:
            raise ValueError('Select two distinct variants')
        rows = read_evidence(input)
        variants = {row.variant for row in rows}
        for variant in (left, right):
            if rows and variant not in variants:
                raise ValueError(f'Unavailable variant: {variant}')
        result = comparison(rows, left, right)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        typer.echo(f'Error: {error}', err=True)
        raise typer.Exit(1) from error
    typer.echo(f'BEFORE: {before}\nAFTER: {after}')
    typer.echo('BEFORE and AFTER indicate direction, not observation chronology.')
    typer.echo('Shared-population ranks: combinations rankable in both variants.')
    console = Console(highlight=False, force_terminal=None if sys.stdout.isatty() else False)
    included = sorted((r for r in result if r['comparison_status'] == 'compared'),
                      key=lambda r: (int(r['right_rank']), r['model'], r['condition']))
    table = Table(show_lines=True)
    for label, field in (('Model', 'model'), ('Condition', 'condition'),
                         ('BEFORE rank', 'left_rank'), ('AFTER rank', 'right_rank')):
        minimum = max([1] + [cell_len(char) for row in included for char in row[field]])
        if field.endswith('_rank'):
            minimum = max([minimum] + [cell_len(row[field]) for row in included])
        table.add_column(label, min_width=minimum, overflow='fold')
    table.add_column('Movement', min_width=max([1] + [len(str(abs(int(row['rank_change'])))) + 2
                                                     for row in included]), overflow='fold')
    from analytics.rank_colors import LEGEND, rank_colors
    colors = {side: rank_colors(row[f'{side}_rank'] for row in included) for side in ('left', 'right')}
    for row in included:
        change = int(row['rank_change'])
        movement = f'↑ {-change}' if change < 0 else f'↓ {change}' if change else '='
        table.add_row(Text(row['model']), Text(row['condition']), Text(row['left_rank'], style=colors['left'][row['left_rank']]), Text(row['right_rank'], style=colors['right'][row['right_rank']]), movement)
    console.print()
    console.print(table, crop=False, soft_wrap=True)
    console.print()
    console.print(LEGEND)
    for row in included:
        for side, variant in (('left', before), ('right', after)):
            if not details and row[f'{side}_reasons']:
                typer.echo(f"  {row['model']} / {row['condition']} / {variant}: {row[f'{side}_reasons']}")
    if not details and any(row[f'{side}_reasons'] for row in included for side in ('left', 'right')):
        typer.echo()
    typer.echo('↑ places gained; ↓ places lost; = unchanged. Movement uses competition ranks.')
    if not included:
        typer.echo('No common rankable combinations. No comparison ranks or changes are available.')
    excluded = [r for r in result if r['comparison_status'] == 'excluded']
    if excluded:
        typer.echo('\nExcluded combinations:')
    for row in excluded:
        typer.echo(f"{row['model']} | {row['condition']}")
        for side, variant in (('left', before), ('right', after)):
            if not details and row[f'{side}_reasons']:
                typer.echo(f"  {variant}: {row[f'{side}_reasons']}")
    if details:
        from analytics.comparison_rendering import render_comparison_details

        render_comparison_details(included, excluded, before, after, console.width)
