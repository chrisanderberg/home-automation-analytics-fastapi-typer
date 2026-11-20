import re
import pytest
from pathlib import Path

from typer.testing import CliRunner
from analytics.reporting import app

HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n')


def compare(tmp_path: Path, data: str, *options: str) -> tuple[int, str, str]:
    source = tmp_path / 'evidence.csv'
    source.write_text(data)
    result = CliRunner().invoke(app, ['compare', str(source), 'L', 'R', *options])
    return result.exit_code, re.sub(r' +\| +', ' | ', result.stdout), result.stderr


def test_shared_movement_and_ties(tmp_path: Path) -> None:
    lines = ['A,c,L,1,1,1,3', 'B,c,L,1,1,1,1', 'C,c,L,1,1,1,1',
             'A,c,R,1,1,1,1', 'B,c,R,1,1,1,3', 'C,c,R,1,1,1,3']
    code, output, error = compare(tmp_path, HEADER + '\n'.join(lines) + '\n')
    assert (code, error) == (0, '')
    assert 'B | c | 2 | 1 | ↑ 1' in output
    assert 'C | c | 2 | 1 | ↑ 1' in output
    assert 'A | c | 1 | 3 | ↓ 2' in output
    assert output.index('B |') < output.index('C |') < output.index('A |')
    assert 'stationary_acceptability' not in output
    assert '\x1b' not in output
    assert compare(tmp_path, HEADER + '\n'.join(reversed(lines)) + '\n')[1] == output


def test_shared_population_details_and_exclusions(tmp_path: Path) -> None:
    data = HEADER + ('extra,c,L,1,1,0,1\nA,c,L,1,1,1,4\nA,c,R,1,1,1,4\n'
                     'missing,c,L,0,0,0,0\nmissing,c,R,1,1,1,1\n')
    code, output, error = compare(tmp_path, data, '--details')
    assert (code, error) == (0, '')
    assert 'A | c | 1 | 1 | =' in output
    standalone = CliRunner().invoke(app, ['view', str(tmp_path / 'evidence.csv'), 'L', '--details'])
    assert standalone.exit_code == 0
    assert ['A', 'c', '2'] in [
        [cell.strip() for cell in line.split('│')[1:-1]]
        for line in standalone.stdout.split('Details', 1)[1].splitlines()
        if line.startswith('│')]
    for value in ('R: absent', 'zero acceptable holding duration', 'zero unacceptable holding duration',
                  'no user-initiated transitions', 'stationary_acceptability_pct: 80.000000',
                  'observed_acceptability_pct: 50.000000', 'rank: unavailable',
                  'acceptable_holding_ms: 0', 'stationary_change_pp: 0.000000'):
        assert value in output


def test_exact_scores_warnings_and_long_identifiers(tmp_path: Path) -> None:
    name = 'long-model-' * 20
    data = HEADER + (f'{name},c,L,1,1,0,1\n{name},c,R,1,1,0,1\n'
                     'A,c,L,1,1,1000000000000,1000000000000\n'
                     'A,c,R,1,1,1000000000000,1000000000001\n'
                     'B,c,L,1,1,1000000000000,1000000000001\n'
                     'B,c,R,1,1,1000000000000,1000000000000\n')
    code, output, error = compare(tmp_path, data)
    assert (code, error) == (0, '')
    assert name in ''.join(line.split('|')[0].strip() for line in output.splitlines())
    assert '…' not in output
    assert 'A | c | 3 | 2 | ↑ 1' in output
    assert 'B | c | 2 | 3 | ↓ 1' in output
    assert 'only one transition direction observed' in output


def test_empty_and_invalid_inputs(tmp_path: Path) -> None:
    assert 'No common rankable combinations' in compare(tmp_path, HEADER)[1]
    valid = HEADER + 'A,c,L,1,1,1,1\nA,c,R,1,1,1,1\n'
    for data in ('bad\n', valid + 'A,c,L,1,1,1,1\n', valid + 'B,c,L,-1,1,1,1\n',
                 HEADER + 'A,c,L,1,1,1,1\n', HEADER + '"unterminated'):
        code, output, error = compare(tmp_path, data)
        assert code != 0 and output == '' and 'Error:' in error
    for options in (('--left', 'L'), ('--right', 'R'), ('--format', 'csv')):
        assert compare(tmp_path, valid, *options)[0] != 0


def test_details_preserve_both_sides_and_signed_difference(tmp_path: Path) -> None:
    data = HEADER + ('A,c,L,100,100,99,301\nA,c,R,100,100,1,1\n'
                     'B,c,L,100,100,1,1\nB,c,R,100,100,99,301\n'
                     'absent,c,R,10,20,1,2\nzero,c,L,100,100,2,0\nzero,c,R,100,100,0,2\n')
    code, output, error = compare(tmp_path, data, '--details')
    assert (code, error) == (0, '')
    for value in ('stationary_change_pp: -25.250000', 'stationary_change_pp: 25.250000',
                  'stationary_change_pp: 100.000000', 'observed_acceptability_pct: 33.333333',
                  'acceptable_holding_ms: 10', 'unacceptable_holding_ms: 20',
                  'acceptable_to_unacceptable_transitions: 99',
                  'unacceptable_to_acceptable_transitions: 301', 'status: absent'):
        assert value in output


def test_offline_and_color_independence(tmp_path: Path, monkeypatch: 'pytest.MonkeyPatch') -> None:
    import socket
    from typing import NoReturn

    def forbid_network(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError('Comparison attempted network access')

    monkeypatch.setattr(socket, 'socket', forbid_network)
    monkeypatch.delenv('DATABASE_URL', raising=False)
    data = HEADER + 'A,c,L,1,1,1,1\nA,c,R,1,1,1,1\nOther,c,unused,1,1,1,1\n'
    code, output, error = compare(tmp_path, data)
    assert (code, error) == (0, '')
    assert 'Other' not in output
    source = tmp_path / 'evidence.csv'
    colored = CliRunner().invoke(app, ['compare', str(source), 'L', 'R'], color=True)
    assert re.sub(r' +\| +', ' | ', colored.stdout) == output


def test_counter_validation_and_variant_selection(tmp_path: Path) -> None:
    valid = HEADER + 'A,c,L,1,1,1,1\nA,c,R,1,1,1,1\n'
    for value in ('-1', '1.1', 'true', '', '1e3', '+1', '9223372036854775808'):
        for index in range(4):
            counters = ['1'] * 4
            counters[index] = value
            code, output, error = compare(tmp_path, valid + 'bad,c,unused,' + ','.join(counters) + '\n')
            assert code != 0 and output == '' and 'Error:' in error
    for before, after in (('L', 'L'), ('unknown', 'R'), ('L', 'unknown')):
        result = CliRunner().invoke(app, ['compare', str(tmp_path / 'evidence.csv'), before, after])
        assert result.exit_code != 0 and result.stdout == ''


def test_comparison_columns_align(tmp_path: Path) -> None:
    data = HEADER + ('short,c,L,1,1,1,3\nshort,c,R,1,1,1,3\n'
                     'longer-model,c,L,1,1,1,1\nlonger-model,c,R,1,1,1,1\n')
    compare(tmp_path, data)
    result = CliRunner().invoke(app, ['compare', str(tmp_path / 'evidence.csv'), 'L', 'R'])
    output = result.stdout
    assert result.exit_code == 0
    rows = [line for line in output.splitlines() if 'short' in line or 'longer-model' in line]
    assert len(rows) == 2
    assert [i for i, char in enumerate(rows[0]) if char == '|'] == [i for i, char in enumerate(rows[1]) if char == '|']
