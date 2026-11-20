"""Paired comparison tables with exact, unsplit numeric cells."""
import textwrap

import typer

SCORES = (
    ('Rank', 'rank'),
    ('Stationary acceptability (%)', 'stationary_acceptability_pct'),
    ('Observed acceptability (%)', 'observed_acceptability_pct'),
)
EVIDENCE = (
    ('Acceptable holding duration (ms)', 'acceptable_holding_ms'),
    ('Unacceptable holding duration (ms)', 'unacceptable_holding_ms'),
    ('Acceptable to unacceptable transitions (count)', 'acceptable_to_unacceptable_transitions'),
    ('Unacceptable to acceptable transitions (count)', 'unacceptable_to_acceptable_transitions'),
)


def render_comparison_details(
    included: list[dict[str, str]], excluded: list[dict[str, str]],
    before: str, after: str, width: int,
) -> None:
    typer.echo('Details: Change (pp) is AFTER minus BEFORE in percentage points.')
    typer.echo('-- = unavailable: absent evidence or an uncomputable value.')
    for population, records in (('Shared population', included), ('Excluded combinations', excluded)):
        if not records:
            continue
        typer.echo(population)
        for section, metrics in (('Scores', SCORES), ('Evidence', EVIDENCE)):
            typer.echo(section)
            # Each metric is an indivisible group, including stationary change.
            for title, field in metrics:
                typer.echo(textwrap.fill(title, max(1, width)))
                headers = ['Model', 'Condition', before, after]
                stationary = field == 'stationary_acceptability_pct'
                if stationary:
                    headers.append('Change (pp)')
                rows = []
                for record in records:
                    values = [record['model'], record['condition'],
                              record[f'left_{field}'] or '--', record[f'right_{field}'] or '--']
                    if stationary:
                        change = record['stationary_change_pp']
                        values.append(('+' if change and not change.startswith('-') else '') + change if change else '--')
                    rows.append(values)
                widths = [max(len(row[i]) for row in rows) for i in range(len(headers))]
                # Numeric columns never wrap. Identifiers fold to the remaining space.
                for i in range(2, len(headers)):
                    widths[i] = max(widths[i], min(len(headers[i]), 12))
                available = max(2, width - sum(widths[2:]) - 3 * (len(headers) - 1))
                widths[0] = min(max(5, widths[0]), max(1, available // 2))
                widths[1] = min(max(9, widths[1]), max(1, available - widths[0]))

                def emit(values: list[str], heading: bool = False) -> None:
                    cells = [textwrap.wrap(value, widths[i], replace_whitespace=False,
                                           drop_whitespace=False) or ['']
                             if heading or i < 2 else [value]
                             for i, value in enumerate(values)]
                    for line in range(max(map(len, cells))):
                        typer.echo(' | '.join((cell[line] if line < len(cell) else '').ljust(widths[i])
                                              for i, cell in enumerate(cells)).rstrip())

                emit(headers, heading=True)
                typer.echo('-+-'.join('-' * size for size in widths))
                for values in rows:
                    emit(values)
    typer.echo('Diagnostics')
    for record in [*included, *excluded]:
        for side, variant in (('left', before), ('right', after)):
            reason = record[f'{side}_reasons']
            if reason:
                typer.echo(f"{record['model']} / {record['condition']} / {variant}: {reason}")
        if record['comparison_status'] == 'excluded':
            typer.echo(f"{record['model']} / {record['condition']} / {before} and {after}: "
                       'excluded from shared population; comparison ranks and change unavailable.')
