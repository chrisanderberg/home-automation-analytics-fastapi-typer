from pathlib import Path
from typer.testing import CliRunner
from analytics.reporting import app

HEADER = ('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
          'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n')


def test_global_grid(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    lines = ['A,c,v,1,1,1,3\n', 'B,d,v,1,1,2,6\n', 'B,c,v,1,1,1,1\n']
    source.write_text(HEADER + ''.join(lines))
    result = CliRunner().invoke(app, ['view', str(source), 'v'])
    assert result.exit_code == 0
    assert 'all rankable model-condition combinations' in result.stdout
    assert 'A' in result.stdout and 'B' in result.stdout
    cells = [[cell.strip() for cell in line.split('│')[1:-1]]
             for line in result.stdout.splitlines() if line.startswith('│')]
    assert cells == [['A', '1', '—'], ['B', '3', '1']]
    assert '75.000000' not in result.stdout
    assert '\x1b' not in result.stdout
    source.write_text(HEADER + ''.join(reversed(lines)))
    assert CliRunner().invoke(app, ['view', str(source), 'v']).stdout == result.stdout


def test_markers_details_and_obsolete_forms(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    source.write_text(HEADER + 'A,c,v,1,1,0,2\nB,d,v,0,0,0,0\nC,c,v,1,1,2,0\n')
    runner = CliRunner()
    result = runner.invoke(app, ['view', str(source), 'v'], env={'COLUMNS': '240'})
    assert result.exit_code == 0
    for text in ('1!', '2!', '?', '—', 'only one transition direction observed',
                 'zero acceptable holding duration', 'zero unacceptable holding duration',
                 'no user-initiated transitions'):
        assert text in result.stdout
    assert 'acceptable_holding_ms' not in result.stdout
    for args in (['rank', str(source), '--variant', 'v'],
                 ['view', str(source), '--variant', 'v'],
                 ['view', str(source), 'v', '--format', 'csv']):
        assert runner.invoke(app, args).exit_code != 0


def test_narrow_grid_preserves_long_identifiers(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    model = 'abcdefghijklmnopqrstuvwxyz'
    source.write_text(HEADER + ''.join(f'{model},{condition},v,1,1,1,1\n'
                                      for condition in ('conditionabcdefghijk', 'otherconditionabcdefghijk', 'third')))
    result = CliRunner().invoke(app, ['view', str(source), 'v'], env={'COLUMNS': '40'})
    assert result.exit_code == 0
    assert result.stdout.count('Model') == 3
    model_fragments = [line.split('│')[1].strip() for line in result.stdout.splitlines()
                       if line.startswith('│')]
    assert ''.join(model_fragments) == model * 3
    conditions = []
    for panel in result.stdout.split('┏')[1:]:
        fragments = [line.split('┃')[2].strip() for line in panel.splitlines()
                     if line.startswith('┃')]
        conditions.append(''.join(fragments))
    assert conditions == ['conditionabcdefghijk', 'otherconditionabcdefghijk', 'third']
    assert '…' not in result.stdout


def test_redirect_ignores_force_color(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    source.write_text(HEADER + 'A,c,v,1,1,1,1\n')
    result = CliRunner().invoke(app, ['view', str(source), 'v'],
                                env={'FORCE_COLOR': '1', 'TERM': 'xterm-256color'}, color=True)
    assert result.exit_code == 0
    assert '\x1b' not in result.stdout


def test_detail_tables_associate_scores_and_evidence(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    source.write_text(HEADER + 'X,c,v,900000,100000,9,1\nY,c,v,100000,100000,1,3\n')
    result = CliRunner().invoke(app, ['view', str(source), 'v', '--details'],
                                env={'COLUMNS': '240'})
    assert result.exit_code == 0
    details = result.stdout.split('Details', 1)[1]
    assert details.index('Scores') < details.index('Evidence')
    cells = [[cell.strip() for cell in line.split('│')[1:-1]]
             for line in details.splitlines() if line.startswith('│')]
    assert cells == [
        ['Y', 'c', '1', '75.000000', '50.000000'],
        ['X', 'c', '2', '50.000000', '90.000000'],
        ['Y', 'c', '100000', '100000', '1', '3'],
        ['X', 'c', '900000', '100000', '9', '1'],
    ]


def test_narrow_details_keep_wrapped_identity_and_exact_values(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    model = 'abcdefghijklmnopqrstuvwxyz'
    condition = 'conditionabcdefghijklmnopqrstuvwxyz'
    source.write_text(HEADER + f'{model},{condition},v,9223372036854775807,100,2,0\n')
    args = ['view', str(source), 'v', '--details']
    result = CliRunner().invoke(app, args, env={'COLUMNS': '40', 'FORCE_COLOR': '1'}, color=True)
    assert result.exit_code == 0
    details = result.stdout.split('Details\n')[1]
    tables = details.split('┏')[1:]
    expected = ['1', '0.000000', '100.000000', '9223372036854775807', '100', '2', '0']
    assert len(tables) == len(expected)
    for table, value in zip(tables, expected):
        rows = [[cell.strip() for cell in line.split('│')[1:-1]]
                for line in table.splitlines() if line.startswith('│')]
        assert [''.join(row[i] for row in rows) for i in range(3)] == [model, condition, value]
    assert '\x1b' not in result.stdout and '…' not in details
    assert 'N/A = unavailable' in details
    assert result.stdout == CliRunner().invoke(app, args, env={'COLUMNS': '40'}).stdout


def test_narrow_details_preserve_wide_unicode_identifiers(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    source.write_text(HEADER + '漢字,条件,v,9223372036854775807,100,2,0\n', encoding='utf-8')
    result = CliRunner().invoke(app, ['view', str(source), 'v', '--details'],
                                env={'COLUMNS': '32'})
    assert result.exit_code == 0
    details = result.stdout.split('Details\n')[1]
    tables = details.split('┏')[1:]
    expected = ['1', '0.000000', '100.000000', '9223372036854775807', '100', '2', '0']
    assert len(tables) == len(expected)
    for table, value in zip(tables, expected, strict=True):
        rows = [[cell.strip() for cell in line.split('│')[1:-1]]
                for line in table.splitlines() if line.startswith('│')]
        assert ''.join(row[0] for row in rows) == '漢字'
        assert ''.join(row[1] for row in rows) == '条件'
        assert ''.join(row[2] for row in rows) == value
    assert '9223372036854775807' in details
