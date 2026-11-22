"""Offline evidence reports. This module has no service or database imports."""
import sys
import csv
import io
import re

from rich.cells import cell_len
from rich.console import Console
from rich.table import Table
from rich.text import Text
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Annotated

import typer

EVIDENCE_FIELDS = ('model', 'condition', 'variant', 'acceptable_holding_ms', 'unacceptable_holding_ms',
                   'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions')
REPORT_FIELDS = (*EVIDENCE_FIELDS[:3], 'rank', 'stationary_acceptability_pct',
                 'observed_acceptability_pct', *EVIDENCE_FIELDS[3:], 'status', 'reasons')
app = typer.Typer(no_args_is_help=True)


@app.callback()
def main() -> None:
    """Report on one control's saved evidence without a running service."""


@dataclass(frozen=True)
class Evidence:
    model: str
    condition: str
    variant: str
    acceptable: int
    unacceptable: int
    au: int
    ua: int

    @property
    def score(self) -> Fraction:
        return Fraction(self.ua * self.acceptable,
                        self.au * self.unacceptable + self.ua * self.acceptable)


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


def percentage(value: Fraction) -> str:
    # Round the exact ratio to six decimal percentage places, ties to even.
    units = round(value * 100_000_000)
    sign = '-' if units < 0 else ''
    units = abs(units)
    return f'{sign}{units // 1_000_000}.{units % 1_000_000:06d}'


def unranked_reasons(row: Evidence) -> list[str]:
    reasons = []
    if row.acceptable == 0:
        reasons.append('zero acceptable holding duration')
    if row.unacceptable == 0:
        reasons.append('zero unacceptable holding duration')
    if row.au == row.ua == 0:
        reasons.append('no user-initiated transitions')
    return reasons


def ranking(rows: list[Evidence]) -> list[list[str]]:
    rankable = [row for row in rows if not unranked_reasons(row)]
    unranked = [row for row in rows if unranked_reasons(row)]
    ordered = sorted(rankable, key=lambda row: (-row.score, row.model, row.condition))
    ordered += sorted(unranked, key=lambda row: (row.model, row.condition))
    output = []
    previous = None
    position = 0
    for index, row in enumerate(ordered, start=1):
        reasons = unranked_reasons(row)
        rank_value = stationary = ''
        status = 'unranked'
        if not reasons:
            score = row.score
            if score != previous:
                position = index
            previous = score
            rank_value, stationary = str(position), percentage(score)
            status = 'ranked'
            if row.au == 0 or row.ua == 0:
                status = 'one_direction_only'
                reasons.append('only one transition direction observed')
        duration = row.acceptable + row.unacceptable
        observed = percentage(Fraction(row.acceptable, duration)) if duration else ''
        output.append([row.model, row.condition, row.variant, rank_value, stationary, observed,
                       str(row.acceptable), str(row.unacceptable), str(row.au), str(row.ua),
                       status, ';'.join(reasons)])
    return output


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


SIDE_FIELDS = REPORT_FIELDS[3:]
COMPARISON_FIELDS = ('model', 'condition', 'left_variant', 'right_variant',
                     *(f'{side}_{field}' for side in ('left', 'right') for field in SIDE_FIELDS),
                     'rank_change', 'stationary_change_pp', 'comparison_status', 'exclusion_reasons')


def comparison(rows: list[Evidence], left: str, right: str) -> list[dict[str, str]]:
    sides = [{(row.model, row.condition): row for row in rows if row.variant == variant}
             for variant in (left, right)]
    common = {key for key in sides[0].keys() & sides[1].keys()
              if not unranked_reasons(sides[0][key]) and not unranked_reasons(sides[1][key])}
    shared_reports = []
    for side in sides:
        shared_reports.append({(values[0], values[1]): dict(zip(REPORT_FIELDS, values))
                               for values in ranking([side[key] for key in common])})
    ordered = sorted(common, key=lambda key: (int(shared_reports[0][key]['rank']), *key))
    ordered += sorted((sides[0].keys() | sides[1].keys()) - common)
    output = []
    for key in ordered:
        result = dict.fromkeys(COMPARISON_FIELDS, '')
        result.update(model=key[0], condition=key[1], left_variant=left, right_variant=right,
                      comparison_status='compared' if key in common else 'excluded')
        exclusions = []
        for index, label in enumerate(('left', 'right')):
            evidence = sides[index].get(key)
            if evidence is None:
                report = dict.fromkeys(SIDE_FIELDS, '')
                report.update(status='absent', reasons='absent')
                exclusions.append(f'{label}: absent')
            else:
                report = (shared_reports[index][key] if key in common
                          else dict(zip(REPORT_FIELDS, ranking([evidence])[0])))
                if key not in common:
                    report['rank'] = ''
                    exclusions.extend(f'{label}: {reason}' for reason in unranked_reasons(evidence))
            result.update({f'{label}_{field}': report[field] for field in SIDE_FIELDS})
        if key in common:
            result['rank_change'] = str(int(result['right_rank']) - int(result['left_rank']))
            result['stationary_change_pp'] = percentage(sides[1][key].score - sides[0][key].score)
        result['exclusion_reasons'] = ';'.join(exclusions)
        output.append(result)
    return output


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
