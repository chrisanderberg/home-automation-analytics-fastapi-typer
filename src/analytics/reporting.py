"""Offline evidence reports. This module has no service or database imports."""
import csv
import io
import re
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
    return f'{units // 1_000_000}.{units % 1_000_000:06d}'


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
def rank(input: Path, variant: Annotated[str, typer.Option()],
         format: Annotated[str, typer.Option()] = 'terminal') -> None:
    """Rank model-condition combinations for one evaluation variant."""
    try:
        if format not in ('terminal', 'csv'):
            raise ValueError('Format must be terminal or csv')
        rows = read_evidence(input)
        selected = [row for row in rows if row.variant == variant]
        if rows and not selected:
            raise ValueError(f'Unavailable variant: {variant}')
        result = ranking(selected)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        typer.echo(f'Error: {error}', err=True)
        raise typer.Exit(1) from error
    if format == 'csv':
        output = io.StringIO(newline='')
        writer = csv.writer(output)
        writer.writerow(REPORT_FIELDS)
        writer.writerows(result)
        typer.echo(output.getvalue(), nl=False)
    else:
        if not result:
            typer.echo('No observations.')
        for values in result:
            typer.echo('\n'.join(f'{field}: {value}' for field, value in zip(REPORT_FIELDS, values)))
            typer.echo()
