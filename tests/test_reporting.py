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


def detail_rows(output: str) -> list[dict[str, str]]:
    if 'Details\n' not in output:
        return []
    details = output.split('Details\n', 1)[1]
    variant = details.splitlines()[0].removeprefix('Variant: ')
    scores, evidence = details.split('Evidence', 1)
    header = next(line for line in scores.splitlines() if line.startswith('┃'))
    assert [cell.strip() for cell in header.split('┃')[1:-1]] == [
        'Model', 'Condition', 'Rank', 'Stationary acceptability (%)', 'Observed acceptability (%)']
    header = next(line for line in evidence.splitlines() if line.startswith('┃'))
    assert [cell.strip() for cell in header.split('┃')[1:-1]] == [
        'Model', 'Condition', 'Acceptable holding (ms)', 'Unacceptable holding (ms)',
        'User-initiated transitions acceptable to unacceptable',
        'User-initiated transitions unacceptable to acceptable']
    def cells(text: str) -> list[list[str]]:
        return [[cell.strip() for cell in line.split('│')[1:-1]]
                for line in text.splitlines() if line.startswith('│')]
    records = []
    for score, counters in zip(cells(scores), cells(evidence), strict=True):
        model, condition, rank, stationary, observed = score
        assert counters[:2] == [model, condition]
        reasons = ''
        prefix = f'Model: {model} | Condition: {condition} | Variant: {variant} | '
        for line in details.splitlines():
            if line.startswith(prefix):
                reasons = line[len(prefix):]
        status = 'unranked' if rank == 'N/A' else 'one_direction_only' if reasons else 'ranked'
        values = [model, condition, variant, rank, stationary, observed, *counters[2:], status, reasons]
        records.append(dict(zip(REPORT_HEADER, values)))
    return records


def run_report(tmp_path: Path, data: str, *options: str) -> tuple[int, str, str]:
    source = tmp_path / 'evidence.csv'
    source.write_text(data)
    result = CliRunner().invoke(app, ['view', str(source), 'v', '--details', *options], env={'COLUMNS': '240'})
    return result.exit_code, result.stdout, result.stderr


def test_stationary_ranking_differs_from_observed(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + 'X,c,v,900000,100000,9,1\nY,c,v,100000,100000,1,3\n')
    assert (code, error) == (0, '')
    reader = detail_rows(output)
    assert reader
    assert list(reader) == [
        dict(zip(REPORT_HEADER, ['Y', 'c', 'v', '1', '75.000000', '50.000000', '100000', '100000', '1', '3', 'ranked', ''])),
        dict(zip(REPORT_HEADER, ['X', 'c', 'v', '2', '50.000000', '90.000000', '900000', '100000', '9', '1', 'ranked', ''])),
    ]


def test_unranked_and_one_direction_evidence(tmp_path: Path) -> None:
    data = HEADER + ('missing,c,v,0,0,0,0\nno-transitions,c,v,100,100,0,0\n'
                     'no-unacceptable,c,v,100,0,1,0\nno-acceptable,c,v,0,100,0,1\n'
                     'zero,c,v,100,100,2,0\nperfect,c,v,100,100,0,2\n')
    code, output, error = run_report(tmp_path, data)
    assert (code, error) == (0, '')
    rows = detail_rows(output)
    assert [row['model'] for row in rows] == ['perfect', 'zero', 'missing', 'no-acceptable', 'no-transitions', 'no-unacceptable']
    assert [(row['rank'], row['stationary_acceptability_pct'], row['status']) for row in rows[:2]] == [
        ('1', '100.000000', 'one_direction_only'), ('2', '0.000000', 'one_direction_only')]
    assert all(row['reasons'] for row in rows)
    assert rows[2]['reasons'].split(';') == ['zero acceptable holding duration', 'zero unacceptable holding duration', 'no user-initiated transitions']
    raw_scores = output.split('Details\n', 1)[1].split('Evidence', 1)[0]
    missing = next(line for line in raw_scores.splitlines() if line.startswith('│') and 'missing' in line)
    labels = [cell.strip() for cell in next(line for line in raw_scores.splitlines() if line.startswith('┃')).split('┃')[1:-1]]
    values = [cell.strip() for cell in missing.split('│')[1:-1]]
    assert values[labels.index('Rank')] == 'N/A'
    assert values[labels.index('Observed acceptability (%)')] == 'N/A'
    assert rows[2]['observed_acceptability_pct'] == 'N/A'
    assert rows[3]['observed_acceptability_pct'] == '0.000000'
    assert rows[4]['observed_acceptability_pct'] == '50.000000'
    assert rows[5]['observed_acceptability_pct'] == '100.000000'
    assert all(row['rank'] == row['stationary_acceptability_pct'] == 'N/A' and row['status'] == 'unranked' for row in rows[2:])


def test_exact_competition_ties_and_shuffled_input(tmp_path: Path) -> None:
    lines = ['Z,c,v,100,100,1,1\n', 'B,c,v,100,100,2,6\n', 'A,c,v,100,100,1,3\n']
    code, output, error = run_report(tmp_path, HEADER + ''.join(lines))
    assert (code, error) == (0, '')
    rows = detail_rows(output)
    assert [(row['model'], row['rank'], row['stationary_acceptability_pct']) for row in rows] == [
        ('A', '1', '75.000000'), ('B', '1', '75.000000'), ('Z', '3', '50.000000')]
    assert run_report(tmp_path, HEADER + ''.join(reversed(lines)))[1] == output


def test_rounding_does_not_merge_scores_or_overflow(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + (
        'A,c,v,9223372036854775807,9223372036854775807,1000000000000,1000000000000\n'
        'Z,c,v,9223372036854775807,9223372036854775807,1000000000000,1000000000001\n'))
    assert (code, error) == (0, '')
    rows = detail_rows(output)
    assert [(row['model'], row['rank'], row['stationary_acceptability_pct']) for row in rows] == [
        ('Z', '1', '50.000000'), ('A', '2', '50.000000')]
    assert all(row['acceptable_holding_ms'] == '9223372036854775807' for row in rows)


def test_empty_file_and_variant_selection(tmp_path: Path) -> None:
    assert 'No observations.' in run_report(tmp_path, HEADER)[1]
    code, output, error = run_report(tmp_path, HEADER)
    assert (code, error) == (0, '')
    assert detail_rows(output) == []
    code, output, error = run_report(tmp_path, HEADER + 'a,c,other,1,1,1,1\n')
    assert code != 0 and output == '' and 'Unavailable variant' in error
    code, output, error = run_report(tmp_path, HEADER + 'a,c,other,1,1,1,1\nb,c,v,1,1,1,1\n')
    assert code == 0 and error == ''
    assert [row['model'] for row in detail_rows(output)] == ['b']


def test_terminal_contains_analytical_fields(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + 'X,c,v,900000,100000,9,1\n')
    assert (code, error) == (0, '')
    row = detail_rows(output)[0]
    assert [row[key] for key in REPORT_HEADER[3:10]] == [
        '1', '50.000000', '90.000000', '900000', '100000', '9', '1']
    code, output, error = run_report(tmp_path, HEADER + 'X,c,v,0,0,0,0\n')
    assert code == 0 and error == ''
    for reason in ('zero acceptable holding duration', 'zero unacceptable holding duration', 'no user-initiated transitions'):
        assert reason in output


def test_invalid_input_never_produces_partial_report(tmp_path: Path) -> None:
    valid = 'good,c,v,1,1,1,1\n'
    invalid_files = ['', HEADER.replace('model,', 'wrong,'), HEADER + valid + valid,
                     HEADER + valid + 'a,c,v,1,1,1\n', HEADER + valid + 'a,c,v,1,1,1,1,extra\n',
                     HEADER + valid + ',c,v,1,1,1,1\n', HEADER + valid + 'a, ,v,1,1,1,1\n',
                     HEADER + valid + '"unterminated,c,v,1,1,1,1\n', HEADER + valid + '\n']
    for counter in ('-1', '1.1', 'true', '', '1e3', '+1', '9223372036854775808'):
        for index in range(4):
            counters = ['1'] * 4
            counters[index] = counter
            invalid_files.append(HEADER + valid + 'bad,c,other,' + ','.join(counters) + '\n')
    for data in invalid_files:
        code, output, error = run_report(tmp_path, data)
        assert code != 0, data
        assert output == '', data
        assert 'Error:' in error and 'Unavailable variant' not in error, data


def test_file_and_option_errors_use_stderr(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ['view', str(tmp_path / 'absent.csv'), 'v'])
    assert result.exit_code != 0 and result.stdout == '' and 'Error:' in result.stderr
    code, output, error = run_report(tmp_path, HEADER, '--format', 'json')
    assert code != 0 and output == '' and 'No such option' in error


def test_cli_needs_no_database_or_network(tmp_path: Path, monkeypatch: 'pytest.MonkeyPatch') -> None:
    import socket
    from typing import NoReturn

    def forbid_network(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError('The reporting CLI attempted network access')

    monkeypatch.delenv('DATABASE_URL', raising=False)
    monkeypatch.delenv('TEST_DATABASE_URL', raising=False)
    monkeypatch.setattr(socket, 'socket', forbid_network)
    assert run_report(tmp_path, HEADER + 'X,c,v,1,1,1,1\n')[0] == 0


def test_imported_identifiers_follow_csv_contract(tmp_path: Path) -> None:
    code, output, error = run_report(tmp_path, HEADER + 'external/model,custom context,v,1,1,1,1\n')
    assert (code, error) == (0, '')
    row = detail_rows(output)[0]
    assert (row['model'], row['condition'], row['rank']) == ('external/model', 'custom context', '1')
