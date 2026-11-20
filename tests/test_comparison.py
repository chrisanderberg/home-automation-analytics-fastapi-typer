import csv
import io
from pathlib import Path
import pytest

from typer.testing import CliRunner
from analytics.reporting import app

HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n')
SIDE_FIELDS = ['rank', 'stationary_acceptability_pct', 'observed_acceptability_pct',
               'acceptable_holding_ms', 'unacceptable_holding_ms',
               'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions', 'status', 'reasons']
FIELDS = ['model', 'condition', 'left_variant', 'right_variant'] + [
    side + '_' + field for side in ('left', 'right') for field in SIDE_FIELDS
] + ['rank_change', 'stationary_change_pp', 'comparison_status', 'exclusion_reasons']


def compare(tmp_path: Path, data: str, *options: str) -> tuple[int, str, str]:
    source = tmp_path / 'evidence.csv'
    source.write_text(data)
    result = CliRunner().invoke(app, ['compare', str(source), '--left', 'L', '--right', 'R', *options])
    return result.exit_code, result.stdout, result.stderr


def test_reranks_shared_population_without_changing_standalone(tmp_path: Path) -> None:
    data = HEADER + ('Z,c,L,1,1,1,9\nX,c,L,1,1,1,4\nY,c,L,1,1,2,3\n'
                     'X,c,R,1,1,1,4\nY,c,R,1,1,2,3\n')
    code, output, error = compare(tmp_path, data, '--format', 'csv')
    assert (code, error) == (0, '')
    reader = csv.DictReader(io.StringIO(output))
    assert reader.fieldnames == FIELDS
    rows = list(reader)
    assert [(r['model'], r['left_rank'], r['right_rank'], r['rank_change'], r['stationary_change_pp']) for r in rows] == [
        ('X', '1', '1', '0', '0.000000'), ('Y', '2', '2', '0', '0.000000'), ('Z', '', '', '', '')]
    assert rows[0]['left_stationary_acceptability_pct'] == rows[0]['right_stationary_acceptability_pct'] == '80.000000'
    assert rows[1]['left_stationary_acceptability_pct'] == '60.000000'
    assert rows[2]['left_stationary_acceptability_pct'] == '90.000000'
    assert rows[2]['right_status'] == 'absent'
    assert rows[2]['exclusion_reasons'] == 'right: absent'
    result = CliRunner().invoke(app, ['view', str(tmp_path / 'evidence.csv'), 'L', '--details'])
    assert 'model: Z\ncondition: c\nvariant: L\nrank: 1' in result.stdout
    assert 'model: X\ncondition: c\nvariant: L\nrank: 2' in result.stdout
    assert 'model: Y\ncondition: c\nvariant: L\nrank: 3' in result.stdout


def test_signed_changes_and_shared_ties(tmp_path: Path) -> None:
    data = HEADER + ('A,c,L,1,1,99,301\nA,c,R,1,1,1,1\n'
                     'B,c,L,1,1,1,1\nB,c,R,1,1,99,301\n'
                     'C,c,L,1,1,1,1\nC,c,R,1,1,99,301\n')
    code, output, error = compare(tmp_path, data, '--format', 'csv')
    assert (code, error) == (0, '')
    rows = list(csv.DictReader(io.StringIO(output)))
    assert [(r['model'], r['left_rank'], r['right_rank'], r['rank_change'], r['stationary_change_pp']) for r in rows] == [
        ('A', '1', '3', '2', '-25.250000'), ('B', '2', '1', '-1', '25.250000'), ('C', '2', '1', '-1', '25.250000')]
    shuffled = HEADER + '\n'.join(reversed(data.splitlines()[1:])) + '\n'
    assert compare(tmp_path, shuffled, '--format', 'csv')[1] == output


def test_exclusions_retain_available_evidence_and_all_reasons(tmp_path: Path) -> None:
    data = HEADER + ('eligible,c,L,100,100,0,2\neligible,c,R,100,100,2,0\n'
                     'absent-left,c,R,10,20,1,2\nabsent-right,c,L,20,10,2,1\n'
                     'missing,c,L,0,0,0,0\nmissing,c,R,100,100,1,1\n'
                     'no-transitions,c,L,100,100,1,1\nno-transitions,c,R,100,100,0,0\n'
                     'zero-exposure,c,L,100,0,1,0\nzero-exposure,c,R,0,100,0,1\n')
    code, output, error = compare(tmp_path, data, '--format', 'csv')
    assert (code, error) == (0, '')
    rows = list(csv.DictReader(io.StringIO(output)))
    assert [r['model'] for r in rows] == ['eligible', 'absent-left', 'absent-right', 'missing', 'no-transitions', 'zero-exposure']
    assert rows[0]['left_status'] == rows[0]['right_status'] == 'one_direction_only'
    assert rows[0]['stationary_change_pp'] == '-100.000000'
    assert rows[0]['comparison_status'] == 'compared'
    assert rows[0]['exclusion_reasons'] == ''
    assert rows[1]['left_status'] == 'absent'
    assert rows[1]['left_acceptable_holding_ms'] == ''
    assert rows[1]['right_acceptable_holding_ms'] == '10'
    assert rows[1]['right_unacceptable_holding_ms'] == '20'
    assert rows[1]['right_stationary_acceptability_pct'] == '50.000000'
    assert rows[1]['right_observed_acceptability_pct'] == '33.333333'
    assert rows[2]['exclusion_reasons'] == 'right: absent'
    assert rows[3]['exclusion_reasons'].split(';') == ['left: zero acceptable holding duration', 'left: zero unacceptable holding duration', 'left: no user-initiated transitions']
    assert rows[3]['left_acceptable_holding_ms'] == '0'
    assert rows[3]['left_observed_acceptability_pct'] == ''
    assert rows[3]['right_stationary_acceptability_pct'] == '50.000000'
    assert rows[4]['exclusion_reasons'] == 'right: no user-initiated transitions'
    assert rows[5]['exclusion_reasons'] == 'left: zero unacceptable holding duration;right: zero acceptable holding duration'
    for row in rows[1:]:
        assert row['comparison_status'] == 'excluded'
        assert row['left_rank'] == row['right_rank'] == row['rank_change'] == row['stationary_change_pp'] == ''


def test_no_common_population_and_header_only_are_explained(tmp_path: Path) -> None:
    for data in (HEADER, HEADER + 'A,c,L,1,1,1,1\nB,c,R,1,1,1,1\n',
                 HEADER + 'A,c,L,0,1,1,1\nA,c,R,1,1,1,1\n'):
        code, output, error = compare(tmp_path, data)
        assert code == 0 and error == ''
        assert 'Shared-population ranks' in output
        assert 'No common rankable combinations' in output
        assert 'convergence' not in output.lower()
        code, output, error = compare(tmp_path, data, '--format', 'csv')
        assert code == 0 and 'No common rankable combinations' in error
        reader = csv.DictReader(io.StringIO(output))
        assert reader.fieldnames == FIELDS
        assert all(row['comparison_status'] == 'excluded' for row in reader)


def test_terminal_labels_changes_and_shared_population(tmp_path: Path) -> None:
    code, output, error = compare(tmp_path, HEADER + 'A,c,L,1,1,3,1\nA,c,R,1,1,1,3\n')
    assert (code, error) == (0, '')
    for text in ('Shared-population ranks', 'percentage points', 'left_rank: 1', 'right_rank: 1',
                 'left_stationary_acceptability_pct: 25.000000', 'right_stationary_acceptability_pct: 75.000000',
                 'stationary_change_pp: 50.000000', 'comparison_status: compared'):
        assert text in output


def test_invalid_inputs_variants_and_formats_fail_without_partial_output(tmp_path: Path) -> None:
    valid = HEADER + 'A,c,L,1,1,1,1\nA,c,R,1,1,1,1\n'
    for data, options in [(valid, ('--right', 'L')), (valid, ('--left', 'unknown')),
                          (valid, ('--right', 'unknown')), (valid, ('--format', 'json')),
                          (valid + 'bad,c,other,-1,1,1,1\n', ()),
                          (valid + 'A,c,L,1,1,1,1\n', ()), ('wrong,header\n', ())]:
        code, output, error = compare(tmp_path, data, *options)
        assert code != 0 and output == '' and 'Error:' in error
    result = CliRunner().invoke(app, ['compare', str(tmp_path / 'missing.csv'), '--left', 'L', '--right', 'R'])
    assert result.exit_code != 0 and result.stdout == '' and 'Error:' in result.stderr


def test_changes_use_unrounded_scores(tmp_path: Path) -> None:
    data = HEADER + ('A,c,L,1,1,100000000,99999999\nA,c,R,1,1,99999999,100000000\n'
                     'B,c,L,1,1,1,1\nB,c,R,1,1,1,1\n')
    code, output, error = compare(tmp_path, data, '--format', 'csv')
    assert (code, error) == (0, '')
    rows = list(csv.DictReader(io.StringIO(output)))
    assert [(r['model'], r['left_rank'], r['right_rank']) for r in rows] == [('B', '1', '2'), ('A', '2', '1')]
    assert rows[1]['left_stationary_acceptability_pct'] == rows[1]['right_stationary_acceptability_pct'] == '50.000000'
    assert rows[1]['stationary_change_pp'] == '0.000001'


def test_other_variants_are_not_included_and_comparison_is_offline(tmp_path: Path, monkeypatch: 'pytest.MonkeyPatch') -> None:
    import socket
    from typing import NoReturn

    def forbid_network(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError('Comparison attempted network access')

    monkeypatch.setattr(socket, 'socket', forbid_network)
    monkeypatch.delenv('DATABASE_URL', raising=False)
    data = HEADER + 'A,c,L,1,1,1,1\nA,c,R,1,1,1,1\nOther,c,unused,1,1,1,1\n'
    code, output, error = compare(tmp_path, data, '--format', 'csv')
    assert (code, error) == (0, '')
    assert [r['model'] for r in csv.DictReader(io.StringIO(output))] == ['A']
