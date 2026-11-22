"""Score and evidence tables for a single evaluation variant."""
from analytics.rank_colors import rank_colors

from rich.cells import cell_len
from rich.console import Console
from rich.table import Table
from rich.text import Text

from analytics.detail_metrics import SCORES, EVIDENCE, UNAVAILABLE


def render_details(console: Console, variant: str, records: list[dict[str, str]]) -> None:
    colors = rank_colors(row['rank'] for row in records)
    console.print(Text(f'Details\nVariant: {variant}'))
    console.print()
    for title, metrics in [('Scores', SCORES), ('Evidence', EVIDENCE)]:
        console.print(title)
        identifiers = [('model', 'Model'), ('condition', 'Condition')]
        widths = [max(cell_len(label), *(cell_len(row[key]) for row in records)) for key, label in identifiers]
        metric_widths = [max(len(label), *(len(row[key] or UNAVAILABLE) for row in records))
                         for key, label in metrics]
        groups = [metrics] if sum(widths + metric_widths) + 3 * (2 + len(metrics)) + 1 <= console.width else [[metric] for metric in metrics]
        for index, group in enumerate(groups):
            if index:
                console.print()
            table = Table(show_lines=True)
            # A minimum numeric width keeps exact counters intact even when labels wrap.
            numeric_width = max(len(row[key] or UNAVAILABLE) for key, _ in group for row in records)
            identifier_width = max(1, min(max(widths), (console.width - numeric_width - 10) // 2))
            for key, label in identifiers:
                minimum = max(1, *(cell_len(character) for row in records for character in row[key]))
                table.add_column(label, width=max(minimum, identifier_width),
                                 min_width=minimum, overflow='fold')
            for key, label in group:
                table.add_column(label, min_width=max(len(row[key] or UNAVAILABLE) for row in records),
                                 overflow='fold', justify='right')
            for row in records:
                table.add_row(*(Text(row[key] or UNAVAILABLE, style=colors.get(row[key], '') if key == 'rank' else '') for key, _ in identifiers + group))
            # Extremely small terminals may need horizontal scrolling to retain numbers.
            console.print(table, crop=False, soft_wrap=True)
        console.print()
    console.print('N/A = unavailable; zero is a measured value.')
    if any(row['reasons'] for row in records):
        console.print()
    for row in records:
        if row['reasons']:
            console.print(Text(f'Model: {row["model"]} | Condition: {row["condition"]} | '
                               f'Variant: {variant} | {row["reasons"]}'))
