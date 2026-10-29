import csv
import io
from pathlib import Path
import pytest

from typer.testing import CliRunner
from analytics.reporting import app

HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n')
REPORT_HEADER = ['model', 'condition', 'variant', 'rank', 'stationary_acceptability_pct',
                 'observed_acceptability_pct', 'acceptable_holding_ms', 'unacceptable_holding_ms',
                 'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions',
                 'status', 'reasons']


def run_report(tmp_path: Path, data: str, *options: str) -> tuple[int, str, str]:
    source = tmp_path / 'evidence.csv'
    source.write_text(data)
    result = CliRunner().invoke(app, ['rank', str(source), '--variant', 'v', *options])
    return result.exit_code, result.stdout, result.stderr


def test_stationary_ranking_differs_from_observed(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + 'X,c,v,900000,100000,9,1\nY,c,v,100000,100000,1,3\n', '--format', 'csv')
    assert (code, error) == (0, '')
    reader = csv.DictReader(io.StringIO(output))
    assert reader.fieldnames == REPORT_HEADER
    assert list(reader) == [
        dict(zip(REPORT_HEADER, ['Y', 'c', 'v', '1', '75.000000', '50.000000', '100000', '100000', '1', '3', 'ranked', ''])),
        dict(zip(REPORT_HEADER, ['X', 'c', 'v', '2', '50.000000', '90.000000', '900000', '100000', '9', '1', 'ranked', ''])),
    ]


def test_unranked_and_one_direction_evidence(tmp_path: Path) -> None:
    data = HEADER + ('missing,c,v,0,0,0,0\nno-transitions,c,v,100,100,0,0\n'
                     'no-unacceptable,c,v,100,0,1,0\nno-acceptable,c,v,0,100,0,1\n'
                     'zero,c,v,100,100,2,0\nperfect,c,v,100,100,0,2\n')
    code, output, error = run_report(tmp_path, data, '--format', 'csv')
    assert (code, error) == (0, '')
    rows = list(csv.DictReader(io.StringIO(output)))
    assert [row['model'] for row in rows] == ['perfect', 'zero', 'missing', 'no-acceptable', 'no-transitions', 'no-unacceptable']
    assert [(row['rank'], row['stationary_acceptability_pct'], row['status']) for row in rows[:2]] == [
        ('1', '100.000000', 'one_direction_only'), ('2', '0.000000', 'one_direction_only')]
    assert all(row['reasons'] for row in rows)
    assert rows[2]['reasons'].split(';') == ['zero acceptable holding duration', 'zero unacceptable holding duration', 'no user-initiated transitions']
    assert rows[2]['observed_acceptability_pct'] == ''
    assert rows[3]['observed_acceptability_pct'] == '0.000000'
    assert rows[4]['observed_acceptability_pct'] == '50.000000'
    assert rows[5]['observed_acceptability_pct'] == '100.000000'
    assert all(row['rank'] == row['stationary_acceptability_pct'] == '' and row['status'] == 'unranked' for row in rows[2:])


def test_exact_competition_ties_and_shuffled_input(tmp_path: Path) -> None:
    lines = ['Z,c,v,100,100,1,1\n', 'B,c,v,100,100,2,6\n', 'A,c,v,100,100,1,3\n']
    code, output, error = run_report(tmp_path, HEADER + ''.join(lines), '--format', 'csv')
    assert (code, error) == (0, '')
    rows = list(csv.DictReader(io.StringIO(output)))
    assert [(row['model'], row['rank'], row['stationary_acceptability_pct']) for row in rows] == [
        ('A', '1', '75.000000'), ('B', '1', '75.000000'), ('Z', '3', '50.000000')]
    assert run_report(tmp_path, HEADER + ''.join(reversed(lines)), '--format', 'csv')[1] == output


def test_rounding_does_not_merge_scores_or_overflow(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + (
        'A,c,v,9223372036854775807,9223372036854775807,1000000000000,1000000000000\n'
        'Z,c,v,9223372036854775807,9223372036854775807,1000000000000,1000000000001\n'), '--format', 'csv')
    assert (code, error) == (0, '')
    rows = list(csv.DictReader(io.StringIO(output)))
    assert [(row['model'], row['rank'], row['stationary_acceptability_pct']) for row in rows] == [
        ('Z', '1', '50.000000'), ('A', '2', '50.000000')]
    assert all(row['acceptable_holding_ms'] == '9223372036854775807' for row in rows)


def test_empty_file_and_variant_selection(tmp_path: Path) -> None:
    assert run_report(tmp_path, HEADER) == (0, 'No observations.\n', '')
    code, output, error = run_report(tmp_path, HEADER, '--format', 'csv')
    assert (code, error) == (0, '')
    assert list(csv.reader(io.StringIO(output))) == [REPORT_HEADER]
    code, output, error = run_report(tmp_path, HEADER + 'a,c,other,1,1,1,1\n', '--format', 'csv')
    assert code != 0 and output == '' and 'Unavailable variant' in error
    code, output, error = run_report(tmp_path, HEADER + 'a,c,other,1,1,1,1\nb,c,v,1,1,1,1\n', '--format', 'csv')
    assert code == 0 and error == ''
    assert [row['model'] for row in csv.DictReader(io.StringIO(output))] == ['b']


def test_terminal_contains_analytical_fields(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + 'X,c,v,900000,100000,9,1\n')
    assert (code, error) == (0, '')
    for field, value in [('model', 'X'), ('rank', '1'), ('stationary_acceptability_pct', '50.000000'),
                         ('observed_acceptability_pct', '90.000000'), ('acceptable_holding_ms', '900000'),
                         ('unacceptable_holding_ms', '100000'), ('acceptable_to_unacceptable_transitions', '9'),
                         ('unacceptable_to_acceptable_transitions', '1'), ('status', 'ranked')]:
        assert f'{field}: {value}' in output
    code, output, error = run_report(tmp_path, HEADER + 'X,c,v,0,0,0,0\n')
    assert code == 0 and error == ''
    for reason in ('zero acceptable holding duration', 'zero unacceptable holding duration', 'no user-initiated transitions'):
        assert reason in output


def test_invalid_input_never_produces_partial_report(tmp_path: Path) -> None:
    valid = 'good,c,v,1,1,1,1\n'
    invalid_files = ['', HEADER.replace('model,', 'wrong,'), HEADER + valid + valid,
                     HEADER + 'a,c,v,1,1,1\n', HEADER + 'a,c,v,1,1,1,1,extra\n',
                     HEADER + ',c,v,1,1,1,1\n', HEADER + 'a, ,v,1,1,1,1\n',
                     HEADER + '"unterminated,c,v,1,1,1,1\n', HEADER + '\n']
    for counter in ('-1', '1.1', 'true', '', '1e3', '+1', '9223372036854775808'):
        for index in range(4):
            counters = ['1'] * 4
            counters[index] = counter
            invalid_files.append(HEADER + valid + 'bad,c,other,' + ','.join(counters) + '\n')
    for data in invalid_files:
        code, output, error = run_report(tmp_path, data, '--format', 'csv')
        assert code != 0, data
        assert output == '', data
        assert 'Error:' in error, data


def test_file_and_option_errors_use_stderr(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ['rank', str(tmp_path / 'absent.csv'), '--variant', 'v'])
    assert result.exit_code != 0 and result.stdout == '' and 'Error:' in result.stderr
    code, output, error = run_report(tmp_path, HEADER, '--format', 'json')
    assert code != 0 and output == '' and 'Format must' in error


def test_cli_needs_no_database_or_network(tmp_path: Path, monkeypatch: 'pytest.MonkeyPatch') -> None:
    import socket
    from typing import NoReturn

    def forbid_network(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError('The reporting CLI attempted network access')

    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('TEST_DATABASE_URL', raising=False)
    monkeypatch.setattr(socket, 'socket', forbid_network)
    assert run_report(tmp_path, HEADER + 'X,c,v,1,1,1,1\n', '--format', 'csv')[0] == 0


def test_imported_identifiers_follow_csv_contract(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + 'external/model,custom context,v,1,1,1,1\n', '--format', 'csv')
    assert (code, error) == (0, '')
    row = list(csv.DictReader(io.StringIO(output)))[0]
    assert (row['model'], row['condition'], row['rank']) == ('external/model', 'custom context', '1')
