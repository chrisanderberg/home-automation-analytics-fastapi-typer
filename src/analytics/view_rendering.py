"""Terminal presentation for the standalone variant view."""
import sys

from rich.console import Console
from rich.table import Table
from rich.text import Text


def render_view(variant: str, rows: list[list[str]], details: bool) -> None:
    from analytics.reporting import REPORT_FIELDS

    console = Console(highlight=False, force_terminal=None if sys.stdout.isatty() else False)
    console.print(Text(f'Variant: {variant}\nGlobal ranks cover all rankable model-condition combinations within this variant.'))
    if not rows:
        console.print('No observations.')
        return
    records = [dict(zip(REPORT_FIELDS, row)) for row in rows]
    models = sorted({row['model'] for row in records})
    conditions = sorted({row['condition'] for row in records})
    cells = {(row['model'], row['condition']): row for row in records}
    model_width = min(max(5, max(map(len, models))), max(4, console.width // 3))
    column_width = min(max(4, max(map(len, conditions))), max(4, console.width // 3))
    group_size = max(1, (console.width - model_width - 4) // (column_width + 3))
    worst = max((int(row['rank']) for row in records if row['rank']), default=1)
    console.print()
    for start in range(0, len(conditions), group_size):
        group = conditions[start:start + group_size]
        table = Table(show_lines=True)
        table.add_column('Model', width=model_width, overflow='fold')
        for condition in group:
            table.add_column(Text(condition), width=column_width, overflow='fold')
        for model in models:
            values = []
            for condition in group:
                row = cells.get((model, condition))
                value = Text('—' if row is None else '?')
                if row is not None and row['rank']:
                    rank = int(row['rank'])
                    fraction = (rank - 1) / max(1, worst - 1)
                    value = Text(row['rank'] + ('!' if row['status'] == 'one_direction_only' else ''),
                                 style=f'rgb({int(255 * fraction)},{int(200 * (1 - fraction))},0)')
                values.append(value)
            table.add_row(Text(model), *values)
        console.print(table)
        console.print()
    console.print('Ranks: smaller is better; green to red shows relative order, not quality or confidence. '
                  '— absent; ? unrankable; ! only one transition direction observed.')
    if details:
        from analytics.view_details import render_details
        console.print()
        render_details(console, variant, records)
    else:
        if any(record['reasons'] for record in records):
            console.print()
        for record in records:
            if record["reasons"]:
                console.print(Text(f'{record["model"]} / {record["condition"]}: {record["reasons"]}'))
