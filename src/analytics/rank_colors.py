"""Presentation colors for competition ranks over a complete population."""
from collections import Counter
from collections.abc import Iterable

LEGEND = ('Rank colors use tied-group midpoints: green at 0%, yellow at 50%, red at 100%. '
          'Color describes relative position, not quality or confidence.')


def rank_colors(ranks: Iterable[str]) -> dict[str, str]:
    groups = Counter(rank for rank in ranks if rank)
    population = sum(groups.values())
    colors = {}
    for rank, size in groups.items():
        position = (int(rank) - 1 + size / 2) / population
        red = int(255 * min(1, position * 2))
        green = int(255 * min(1, (1 - position) * 2))
        colors[rank] = f'rgb({red},{green},0)'
    return colors
