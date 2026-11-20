"""Terminal presentation for the standalone variant view."""
from rich.console import Console
from rich.table import Table
from rich.text import Text


def render_view(variant: str, rows: list[list[str]], details: bool) -> None:
    from analytics.reporting import REPORT_FIELDS

    console = Console(highlight=False)
    console.print(Text(f'Variant: {variant}\nGlobal ranks cover all rankable model-condition combinations within this variant.'))
    if not rows:
        console.print('No observations.')
        return
    models = sorted({row[0] for row in rows})
    conditions = sorted({row[1] for row in rows})
    cells = {(row[0], row[1]): row for row in rows}
    model_width = min(max(5, max(map(len, models))), max(4, console.width // 3))
    column_width = min(max(4, max(map(len, conditions))), max(4, console.width // 3))
    group_size = max(1, (console.width - model_width - 4) // (column_width + 3))
    worst = max((int(row[3]) for row in rows if row[3]), default=1)
    for start in range(0, len(conditions), group_size):
        group = conditions[start:start + group_size]
        table = Table()
        table.add_column('Model', width=model_width, overflow='fold')
        for condition in group:
            table.add_column(Text(condition), width=column_width, overflow='fold')
        for model in models:
            values = []
            for condition in group:
                row = cells.get((model, condition))
                value = Text('—' if row is None else '?')
                if row is not None and row[3]:
                    rank = int(row[3])
                    fraction = (rank - 1) / max(1, worst - 1)
                    value = Text(row[3] + ('!' if row[10] == 'one_direction_only' else ''),
                                 style=f'rgb({int(255 * fraction)},{int(200 * (1 - fraction))},0)')
                values.append(value)
            table.add_row(Text(model), *values)
        console.print(table)
    console.print('Ranks: smaller is better; green to red shows relative order, not quality or confidence. '
                  '— absent; ? unrankable; ! only one transition direction observed.')
    for row in rows:
        if row[11]:
            console.print(Text(f'{row[0]} / {row[1]}: {row[11]}'))
    if details:
        console.print('Details')
        for row in rows:
            console.print(Text('\n'.join(f'{field}: {value or "unavailable"}'
                                         for field, value in zip(REPORT_FIELDS, row))))
            console.print()
