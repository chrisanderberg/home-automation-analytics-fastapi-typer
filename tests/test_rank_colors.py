"""Observe ANSI rank cells through the installed CLI in a real terminal."""
import os
import pty
import re
import select
import time
import subprocess
from pathlib import Path

import pytest

HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n')


def terminal(args: list[str], width: int) -> str:
    master, slave = pty.openpty()
    process = None
    chunks = []
    deadline = time.monotonic() + 30
    try:
        try:
            process = subprocess.Popen(['haa-report', *args], stdout=slave, stderr=slave,
                                       env={**os.environ, 'TERM': 'xterm-256color',
                                            'PYTHONIOENCODING': 'utf-8', 'NO_COLOR': '', 'COLORTERM': 'truecolor', 'COLUMNS': str(width)})
        finally:
            os.close(slave)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([master], [], [], remaining)[0]:
                raise TimeoutError('haa-report terminal output timed out')
            try:
                chunk = os.read(master, 65536)
            except OSError:
                break
            if not chunk:
                break
            chunks.append(chunk)
        assert process.wait(timeout=max(0.001, deadline - time.monotonic())) == 0
        return b''.join(chunks).decode()
    finally:
        os.close(master)
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=5)


def colored_rows(output: str, include_uncolored: bool = False) -> list[tuple[str, list[tuple[str, str]]]]:
    """Read logical data rows, joining wrapped model labels within box borders."""
    rows: list[tuple[str, list[tuple[str, str]]]] = []
    model = ''
    colors: list[tuple[str, str]] = []
    for line in output.splitlines():
        plain = re.sub(r'\x1b\[[0-9;]*m', '', line)
        if plain.startswith('│'):
            model += plain.split('│')[1].strip()
            colors.extend(re.findall(r'\x1b\[38;2;([\d;]+)m *(\d+) *\x1b\[0m', line))
        elif model:
            if colors or include_uncolored:
                rows.append((model, colors))
            model, colors = '', []
    return rows


@pytest.mark.parametrize(('scores', 'expected'), [
    ([4, 3, 2, 1], [('63;255;0', '1'), ('191;255;0', '2'), ('255;191;0', '3'), ('255;63;0', '4')]),
    ([4, 4, 1, 1], [('127;255;0', '1')] * 2 + [('255;127;0', '3')] * 2),
    ([4, 4, 4, 1], [('191;255;0', '1')] * 3 + [('255;63;0', '4')]),
    ([4, 1, 1, 1], [('63;255;0', '1')] + [('255;191;0', '2')] * 3),
    ([1, 1, 1, 1], [('255;255;0', '1')] * 4),
    ([1], [('255;255;0', '1')]),
])
@pytest.mark.parametrize('command', ['view', 'compare'])
@pytest.mark.parametrize('details', [False, True])
@pytest.mark.parametrize('width', [40, 240])
def test_view_rank_midpoints(tmp_path: Path, scores: list[int], expected: list[tuple[str, str]], width: int, details: bool, command: str) -> None:
    source = tmp_path / 'evidence.csv'
    source.write_text(HEADER + ''.join(f'M{i},condition{i},{variant},{score},1,1,1\n' for variant in ('v', 'w') for i, score in enumerate(scores)))
    output = terminal([command, str(source), 'v'] + (['w'] if command == 'compare' else []) + (['--details'] if details else []), width)
    observed = colored_rows(output)
    for index, value in enumerate(expected):
        occurrences = [colors for model, colors in observed if model == f'M{index}']
        assert occurrences == [[value] * (2 if command == 'compare' else 1)] * (2 if details else 1)
    assert len(observed) == len(expected) * (2 if details else 1)


@pytest.mark.parametrize('details', [False, True])
@pytest.mark.parametrize('width', [40, 240])
def test_comparison_independent_groups_and_exclusions(tmp_path: Path, width: int, details: bool) -> None:
    source = tmp_path / 'evidence.csv'
    source.write_text(HEADER + ''.join(
        f'M{i},c,{variant},{score},1,1,1\n'
        for variant, scores in [('before', [4, 4, 1, 1]), ('after', [4, 1, 1, 1])]
        for i, score in enumerate(scores)) + 'excluded,c,before,9,1,1,1\n')
    output = terminal(['compare', str(source), 'before', 'after'] + (['--details'] if details else []), width)
    expected_rows = {
        'M0': [('127;255;0', '1'), ('63;255;0', '1')],
        'M1': [('127;255;0', '1'), ('255;191;0', '2')],
        'M2': [('255;127;0', '3'), ('255;191;0', '2')],
        'M3': [('255;127;0', '3'), ('255;191;0', '2')],
    }
    observed = colored_rows(output)
    assert {identity for identity, _ in colored_rows(output.replace('\r\n', '\n').split('\nExcluded combinations\n', 1)[0], include_uncolored=True)} == set(expected_rows)
    for model, expected in expected_rows.items():
        assert [colors for identity, colors in observed if identity == model] == [expected] * (2 if details else 1)
    assert len(observed) == 4 * (2 if details else 1)



@pytest.mark.parametrize('command', ['view', 'compare'])
def test_empty_terminal_population(tmp_path: Path, command: str) -> None:
    source = tmp_path / 'empty.csv'
    source.write_text(HEADER)
    args = [command, str(source), 'before']
    if command == 'compare':
        args.append('after')
    output = terminal(args + ['--details'], 80)
    assert '38;2;' not in output
    assert ('No observations.' if command == 'view' else 'No common rankable') in output


@pytest.mark.parametrize('command', ['view', 'compare'])
def test_one_direction_rank_and_unrankable_are_distinct(tmp_path: Path, command: str) -> None:
    source = tmp_path / 'evidence.csv'
    source.write_text(HEADER + ''.join(
        f'eligible,c,{variant},10,10,0,1\nunrankable,c,{variant},10,10,0,0\n'
        for variant in ('before', 'after')))
    args = [command, str(source), 'before']
    if command == 'compare':
        args.append('after')
    output = terminal(args + ['--details'], 120)
    cells = re.findall(r'\x1b\[38;2;([\d;]+)m *(\d+)!? *\x1b\[0m', output)
    assert cells == [('255;255;0', '1')] * (2 if command == 'view' else 4)
    plain = re.sub(r'\x1b\[[0-9;]*m', '', output)
    assert any('unrankable' in line and 'no user-initiated transitions' in line
               for line in plain.splitlines())
    assert any('eligible' in line and 'only one transition direction observed' in line
               for line in plain.splitlines())
