import re
import pytest
from pathlib import Path

from typer.testing import CliRunner
from analytics.reporting import app

HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n')


def normalize(output: str) -> str:
    return re.sub(r' +\| +', ' | ', '\n'.join(
        line[1:-1].replace('│', '|').replace('┃', '|') if line.startswith(('┃', '│')) else line
        for line in output.splitlines())) + ('\n' if output else '')


def compare(tmp_path: Path, data: str, *options: str) -> tuple[int, str, str]:
    source = tmp_path / 'evidence.csv'
    source.write_text(data)
    result = CliRunner().invoke(app, ['compare', str(source), 'L', 'R', *options])
    return result.exit_code, normalize(result.stdout), result.stderr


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


def test_shared_population_details_and_exclusions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '80')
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
    for value in ('extra / c / R: absent', 'zero acceptable holding duration',
                  'zero unacceptable holding duration', 'no user-initiated transitions',
                  'A | c | 80.000000 | 80.000000 | +0.000000',
                  'missing | c | N/A | 50.000000 | N/A',
                  'missing | c | 0 | 1'):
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


def test_details_preserve_both_sides_and_signed_difference(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '60')
    data = HEADER + ('A,c,L,100,100,99,301\nA,c,R,100,100,1,1\n'
                     'B,c,L,100,100,1,1\nB,c,R,100,100,99,301\n'
                     'absent,c,R,10,20,1,2\nzero,c,L,100,100,2,0\nzero,c,R,100,100,0,2\n')
    code, output, error = compare(tmp_path, data, '--details')
    assert (code, error) == (0, '')
    for value in ('A | c | 75.250000 | 50.000000 | -25.250000',
                  'B | c | 50.000000 | 75.250000 | +25.250000',
                  'zero | c | 0.000000 | 100.000000 | +100.000000',
                  'absent | c | N/A | 33.333333', 'absent | c | N/A | 10',
                  'absent | c | N/A | 20', 'A | c | 99 | 1',
                  'A | c | 301 | 1', 'absent / c / L: absent'):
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
    assert normalize(colored.stdout) == output


def test_counter_validation_and_variant_selection(tmp_path: Path) -> None:
    valid = HEADER + 'A,c,L,1,1,1,1\nA,c,R,1,1,1,1\n'
    for value in ('-1', '1.1', 'true', '', '1e3', '+1', '9223372036854775808'):
        for index in range(4):
            counters = ['1'] * 4
            counters[index] = value
            code, output, error = compare(tmp_path, valid + 'bad,c,unused,' + ','.join(counters) + '\n')
            assert code != 0 and output == '' and 'Error:' in error
    (tmp_path / 'evidence.csv').write_text(valid)
    for before, after in (('L', 'L'), ('unknown', 'R'), ('L', 'unknown')):
        result = CliRunner().invoke(app, ['compare', str(tmp_path / 'evidence.csv'), before, after])
        assert result.exit_code != 0 and result.stdout == ''
        assert 'Error:' in result.stderr and 'variant' in result.stderr


def test_comparison_columns_align(tmp_path: Path) -> None:
    data = HEADER + ('short,c,L,1,1,1,3\nshort,c,R,1,1,1,3\n'
                     'longer-model,c,L,1,1,1,1\nlonger-model,c,R,1,1,1,1\n')
    compare(tmp_path, data)
    result = CliRunner().invoke(app, ['compare', str(tmp_path / 'evidence.csv'), 'L', 'R'])
    output = result.stdout
    assert result.exit_code == 0
    rows = [line for line in output.splitlines() if 'short' in line or 'longer-model' in line]
    assert len(rows) == 2
    assert [i for i, char in enumerate(rows[0]) if char in '│┃'] == [i for i, char in enumerate(rows[1]) if char in '│┃']


def test_detail_stationary_pairs(tmp_path: Path) -> None:
    data = HEADER + 'A,c,L,1,1,1,3\nA,c,R,1,1,1,1\n'
    code, output, error = compare(tmp_path, data, '--details')
    assert (code, error) == (0, '')
    assert 'Stationary acceptability (%)' in output
    assert 'A | c | 75.000000 | 50.000000 | -25.000000' in output
    assert 'Change (pp)' in output


def test_narrow_details_keep_numeric_pairs_and_plain_output(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '48')
    monkeypatch.setenv('FORCE_COLOR', '1')
    monkeypatch.setenv('CLICOLOR_FORCE', '1')
    data = HEADER + ('A,c,L,9223372036854775807,1,1,1\n'
                     'A,c,R,9223372036854775806,1,1,1\n')
    code, output, error = compare(tmp_path, data, '--details')
    assert (code, error) == (0, '')
    evidence = output.split('Evidence\n')[1].split('Diagnostics')[0]
    assert 'A | c | 9223372036854775807 | 9223372036854775806' in evidence
    assert evidence.count('A | c |') == 4
    assert '\x1b' not in output
    assert compare(tmp_path, data, '--details')[1] == output


def test_detail_wrapping_preserves_identifier_associations(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '48')
    model, condition = 'long-model-' * 8, 'long-condition-' * 6
    data = HEADER + f'{model},{condition},L,1,1,0,1\n{model},{condition},R,1,1,0,1\n'
    code, output, error = compare(tmp_path, data, '--details')
    assert (code, error) == (0, '')
    rank = output.split('Scores\nRank\n')[1].split('Stationary')[0]
    body = rank.split('┡', 1)[1]
    lines = [line.split('|') for line in body.splitlines() if '|' in line]
    assert ''.join(line[0].strip() for line in lines) == model
    assert ''.join(line[1].strip() for line in lines) == condition
    assert lines[0][2].strip() == '1' and lines[0][3].strip() == '1'
    diagnostics = output.split('Diagnostics\n')[1]
    assert f'{model} / {condition} / L:' in diagnostics
    assert f'{model} / {condition} / R:' in diagnostics


def test_long_variant_headers_stay_with_their_values(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '48')
    before = 'active-only-measurement-definition'
    after = 'all-models-measurement-definition'
    source = tmp_path / 'evidence.csv'
    source.write_text(HEADER + f'A,c,{before},100,100,1,3\nA,c,{after},100,100,1,1\n')
    result = CliRunner().invoke(app, ['compare', str(source), before, after, '--details'])
    assert result.exit_code == 0
    stationary = result.stdout.split('Stationary acceptability (%)\n')[1].split('Observed acceptability')[0]
    heading, body = normalize(stationary).split('┡', 1)
    header_rows = [line.split('|') for line in heading.splitlines() if '|' in line]
    assert ''.join(row[2].strip() for row in header_rows) == before
    assert ''.join(row[3].strip() for row in header_rows) == after
    assert ''.join(row[4].strip() for row in header_rows) == 'Change (pp)'
    values = next(line.split('|') for line in body.splitlines() if '|' in line)
    assert [value.strip() for value in values] == ['A', 'c', '75.000000', '50.000000', '-25.000000']


def test_wide_details_group_score_and_evidence_metrics(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '240')
    code, output, error = compare(tmp_path, HEADER + 'A,c,L,1,1,1,3\nA,c,R,1,1,1,1\n', '--details')
    assert (code, error) == (0, '')
    details = output.split('Details:', 1)[1].split('Diagnostics', 1)[0]
    assert details.count('Model') == 2
    assert 'A | c | 1 | 1 | 75.000000 | 50.000000 | -25.000000 | 50.000000 | 50.000000' in details


def test_detail_unicode_columns_align(tmp_path: Path) -> None:
    from rich.cells import cell_len
    source = tmp_path / 'evidence.csv'
    source.write_text(HEADER + '模型,c,L,1,1,1,3\n模型,c,R,1,1,1,1\nX,c,L,1,1,1,1\nX,c,R,1,1,1,3\n')
    result = CliRunner().invoke(app, ['compare', str(source), 'L', 'R', '--details'])
    assert result.exit_code == 0
    details = result.stdout.split('Details:', 1)[1]
    rows = [line for line in details.splitlines() if line.startswith('│') and ('模型' in line or 'X ' in line)]
    assert rows
    for first, second in zip(rows[::2], rows[1::2]):
        assert [cell_len(first[:i]) for i, char in enumerate(first) if char in '│┃'] == [cell_len(second[:i]) for i, char in enumerate(second) if char in '│┃']


def test_boxed_comparison_boundaries(tmp_path: Path) -> None:
    source = tmp_path / 'boxed.csv'
    source.write_text(HEADER + 'A,c,L,1,1,1,3\nA,c,R,1,1,1,1\nB,c,L,1,1,1,1\nB,c,R,1,1,1,3\n')
    result = CliRunner().invoke(app, ['compare', str(source), 'L', 'R', '--details'])
    assert result.exit_code == 0
    assert '┏' in result.stdout and '└' in result.stdout
    assert '\n├' in result.stdout
    assert '\n\n\n' not in result.stdout
    lines = result.stdout.splitlines()
    for i, line in enumerate(lines):
        if line.startswith('└'):
            assert i + 1 == len(lines) or lines[i + 1] == ''


def test_exceptionally_narrow_unicode_identity(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('COLUMNS', '20')
    source = tmp_path / 'unicode.csv'
    source.write_text(HEADER + '模型,条件,L,9223372036854775807,1,1,1\n模型,条件,R,1,1,1,1\n')
    result = CliRunner().invoke(app, ['compare', str(source), 'L', 'R', '--details'])
    assert result.exit_code == 0
    evidence = result.stdout.split('Evidence\n')[1]
    first = evidence.split('└', 1)[0].split('┡', 1)[1]
    cells = [line[1:-1].split('│') for line in first.splitlines() if line.startswith('│')]
    assert ''.join(row[0].strip('│ ') for row in cells) == '模型'
    assert ''.join(row[1].strip() for row in cells) == '条件'
    assert '9223372036854775807' in first
