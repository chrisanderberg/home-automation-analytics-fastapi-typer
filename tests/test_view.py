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
    assert '…' not in result.stdout


def test_redirect_ignores_force_color(tmp_path: Path) -> None:
    source = tmp_path / 'data.csv'
    source.write_text(HEADER + 'A,c,v,1,1,1,1\n')
    result = CliRunner().invoke(app, ['view', str(source), 'v'],
                                env={'FORCE_COLOR': '1', 'TERM': 'xterm-256color'}, color=True)
    assert result.exit_code == 0
    assert '\x1b' not in result.stdout
