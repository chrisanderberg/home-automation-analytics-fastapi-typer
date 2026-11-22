"""Paired comparison tables with exact, unsplit numeric cells."""
import textwrap
import sys

from analytics.rank_colors import rank_colors

import typer
from rich.cells import cell_len
from rich.console import Console
from rich.text import Text

from analytics.detail_metrics import SCORES, EVIDENCE, UNAVAILABLE


def render_comparison_details(
    included: list[dict[str, str]], excluded: list[dict[str, str]],
    before: str, after: str, width: int,
) -> None:
    console = Console(highlight=False, force_terminal=None if sys.stdout.isatty() else False)
    colors = {side: rank_colors(row[f'{side}_rank'] for row in included) for side in ('left', 'right')}
    typer.echo('\nDetails: Change (pp) is AFTER minus BEFORE in percentage points.')
    typer.echo(f'{UNAVAILABLE} = unavailable: absent evidence or an uncomputable value.')
    for population, records in (('Shared population', included), ('Excluded combinations', excluded)):
        if not records:
            continue
        typer.echo(f'\n{population}\n' if population == 'Shared population' else f'{population}\n')
        for section, metrics in (('Scores', SCORES), ('Evidence', EVIDENCE)):
            typer.echo(section)
            groups: list[list[tuple[str, str]]] = []
            for metric in metrics:
                candidate = (groups[-1] if groups else []) + [metric]
                # Allow readable, wrapped headings while keeping numeric values whole.
                needed = 24 + sum(2 * max(12, *(len(r[f'{side}_{field}'] or UNAVAILABLE)
                                  for r in records for side in ('left', 'right'))) + 6
                                  + (15 if field == 'stationary_acceptability_pct' else 0)
                                  for field, _ in candidate)
                if groups and needed <= width:
                    groups[-1] = candidate
                else:
                    groups.append([metric])
            for group_index, group in enumerate(groups):
                if group_index:
                    typer.echo()
                headers = ['Model', 'Condition']
                for field, title in group:
                    if len(group) == 1:
                        typer.echo(textwrap.fill(title, max(1, width)))
                    headers.extend([before if len(group) == 1 else f'{title}\n{before}',
                                    after if len(group) == 1 else f'{title}\n{after}'])
                    if field == 'stationary_acceptability_pct':
                        headers.append('Change (pp)')
                rows = []
                for record in records:
                    values = [record['model'], record['condition']]
                    for field, _ in group:
                        values.extend([record[f'left_{field}'] or UNAVAILABLE, record[f'right_{field}'] or UNAVAILABLE])
                        if field == 'stationary_acceptability_pct':
                            change = record['stationary_change_pp']
                            values.append(('+' if change and not change.startswith('-') else '') + change if change else UNAVAILABLE)
                    rows.append(values)
                widths = [max(cell_len(row[i]) for row in rows) for i in range(len(headers))]
                for i in range(2, len(headers)):
                    widths[i] = max(widths[i], min(cell_len(headers[i]), 12))
                available = max(2, width - sum(widths[2:]) - 3 * len(headers) - 1)
                widths[0] = min(max(5, widths[0]), max(1, available // 2))
                widths[1] = min(max(9, widths[1]), max(1, available - widths[0]))
                for i in (0, 1):
                    widths[i] = max(widths[i], *(cell_len(char) for row in rows for char in row[i]))

                def emit(values: list[str], heading: bool = False) -> None:
                    cells = [[line.plain for line in Text(value).wrap(console, widths[i], overflow='fold', no_wrap=False)] or ['']
                             if heading or i < 2 else [value]
                             for i, value in enumerate(values)]
                    for line in range(max(map(len, cells))):
                        parts = [cell[line] if line < len(cell) else '' for cell in cells]
                        edge = "┃" if heading else "│"
                        output = Text(edge + " ", style="bold" if heading else "")
                        fields = ['model', 'condition']
                        for field, _ in group:
                            fields.extend([f'left_{field}', f'right_{field}'])
                            if field == 'stationary_acceptability_pct':
                                fields.append('stationary_change_pp')
                        for i, part in enumerate(parts):
                            if i:
                                output.append(f' {edge} ')
                            style = ''
                            if not heading and fields[i] in ('left_rank', 'right_rank'):
                                style = colors[fields[i].split('_')[0]].get(part, '')
                            output.append(part, style=style)
                            output.append(' ' * max(0, widths[i] - cell_len(part)))
                        output.append(" " + edge)
                        console.print(output, crop=False, soft_wrap=True)

                def border(left: str, join: str, right: str, stroke: str) -> None:
                    typer.echo(left + join.join(stroke * (size + 2) for size in widths) + right)

                border('┏', '┳', '┓', '━')
                emit(headers, heading=True)
                border('┡', '╇', '┩', '━')
                for index, values in enumerate(rows):
                    if index:
                        border('├', '┼', '┤', '─')
                    emit(values)
                border('└', '┴', '┘', '─')
            typer.echo()
    typer.echo('Diagnostics')
    for record in [*included, *excluded]:
        for side, variant in (('left', before), ('right', after)):
            reason = record[f'{side}_reasons']
            if reason:
                typer.echo(f"{record['model']} / {record['condition']} / {variant}: {reason}")
        if record['comparison_status'] == 'excluded':
            typer.echo(f"{record['model']} / {record['condition']} / {before} and {after}: "
                       'excluded from shared population; comparison ranks and change unavailable.')
