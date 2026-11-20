"""Score and evidence tables for a single evaluation variant."""
from rich.console import Console
from rich.table import Table
from rich.text import Text

SCORES = [
    ('rank', 'Rank'),
    ('stationary_acceptability_pct', 'Stationary acceptability (%)'),
    ('observed_acceptability_pct', 'Observed acceptability (%)'),
]
EVIDENCE = [
    ('acceptable_holding_ms', 'Acceptable holding (ms)'),
    ('unacceptable_holding_ms', 'Unacceptable holding (ms)'),
    ('acceptable_to_unacceptable_transitions', 'User-initiated transitions acceptable to unacceptable'),
    ('unacceptable_to_acceptable_transitions', 'User-initiated transitions unacceptable to acceptable'),
]


def render_details(console: Console, variant: str, records: list[dict[str, str]]) -> None:
    console.print(Text(f'Details\nVariant: {variant}'))
    for title, metrics in [('Scores', SCORES), ('Evidence', EVIDENCE)]:
        console.print(title)
        identifiers = [('model', 'Model'), ('condition', 'Condition')]
        widths = [max(len(label), *(len(row[key]) for row in records)) for key, label in identifiers]
        metric_widths = [max(len(label), *(len(row[key] or 'N/A') for row in records))
                         for key, label in metrics]
        groups = [metrics] if sum(widths + metric_widths) + 3 * (2 + len(metrics)) + 1 <= console.width else [[metric] for metric in metrics]
        for group in groups:
            table = Table(show_lines=True)
            # A minimum numeric width keeps exact counters intact even when labels wrap.
            numeric_width = max(len(row[key] or 'N/A') for key, _ in group for row in records)
            identifier_width = max(1, min(max(widths), (console.width - numeric_width - 10) // 2))
            for _, label in identifiers:
                table.add_column(label, width=identifier_width, overflow='fold')
            for key, label in group:
                table.add_column(label, min_width=max(len(row[key] or 'N/A') for row in records),
                                 overflow='fold', justify='right')
            for row in records:
                table.add_row(*(Text(row[key] or 'N/A') for key, _ in identifiers + group))
            # Extremely small terminals may need horizontal scrolling to retain numbers.
            console.print(table, crop=False, soft_wrap=True)
    console.print('N/A = unavailable; zero is a measured value.')
    for row in records:
        if row['reasons']:
            console.print(Text(f'Model: {row["model"]} | Condition: {row["condition"]} | '
                               f'Variant: {variant} | {row["reasons"]}'))
