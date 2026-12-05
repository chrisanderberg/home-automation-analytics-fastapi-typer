import os
from pathlib import Path
import subprocess


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, encoding='utf-8', capture_output=True, timeout=30,
                          env={**os.environ, 'COLUMNS': '240', 'PYTHONIOENCODING': 'utf-8'}, check=False)


def test_installed_catalog() -> None:
    result = command('haa-demo', 'list')
    assert result.returncode == 0, result.stderr
    assert 'overview v1' in result.stdout
    assert 'offline' in result.stdout
    assert 'seed' in command('haa-demo', '--help').stdout


def test_generate_and_run_emitted_reports(tmp_path: Path) -> None:
    import shlex

    destination = tmp_path / 'examples with spaces'
    result = command('haa-demo', 'generate', '--scenario', 'overview',
                     '--output', str(destination))
    assert result.returncode == 0, result.stderr
    source = destination / 'overview-v1' / 'overview-v1-control.csv'
    expected = (
        'model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
        'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n'
        'alpha,occupied,before-v1,100,100,1,3\n'
        'beta,occupied,before-v1,100,100,1,1\n'
        'gamma,occupied,before-v1,100,100,3,1\n'
        'alpha,occupied,after-v1,100,100,3,1\n'
        'beta,occupied,after-v1,100,100,1,3\n'
        'gamma,occupied,after-v1,100,100,1,1\n'
    )
    assert source.read_text(encoding='utf-8') == expected
    commands = [shlex.split(line) for line in result.stdout.splitlines()
                if line.startswith('haa-report ')]
    assert len(commands) == 3
    reports = [command(*args) for args in commands]
    assert all(report.returncode == 0 for report in reports)
    assert command('haa-demo', 'generate', '--all', '--output', str(destination)).returncode == 0
    assert source.read_text(encoding='utf-8') == expected
    def cells(output: str) -> list[list[str]]:
        return [[cell.strip() for cell in line.split('│')[1:-1]]
                for line in output.splitlines() if line.startswith('│')]
    assert ['alpha', 'occupied', '1', '75.000000', '50.000000'] in cells(reports[0].stdout)
    assert ['beta', 'occupied', '1', '75.000000', '50.000000'] in cells(reports[1].stdout)
    compact = reports[2].stdout.split('Details:', 1)[0]
    assert sorted(cells(compact)) == [
        ['alpha', 'occupied', '1', '3', '↓ 2'],
        ['beta', 'occupied', '2', '1', '↑ 1'],
        ['gamma', 'occupied', '3', '2', '↑ 1']]
    scores = reports[2].stdout.split('Shared population', 1)[1].split('Evidence', 1)[0]
    header_rows = [[cell.strip() for cell in line.split('┃')[1:-1]]
                   for line in scores.splitlines() if line.startswith('┃')]
    headers = [' '.join(row[index] for row in header_rows if row[index]) for index in range(9)]
    assert all(len(row) == 9 for row in header_rows)
    expected_headers = ['Model', 'Condition', 'Rank before-v1', 'Rank after-v1',
                       'Stationary acceptability (%) before-v1', 'Stationary acceptability (%) after-v1',
                       'Change (pp)', 'Observed acceptability (%) before-v1', 'Observed acceptability (%) after-v1']
    assert [''.join(value.split()) for value in headers] == [''.join(value.split()) for value in expected_headers]
    assert sorted(cells(scores)) == [
        ['alpha', 'occupied', '1', '3', '75.000000', '25.000000', '-50.000000', '50.000000', '50.000000'],
        ['beta', 'occupied', '2', '1', '50.000000', '75.000000', '+25.000000', '50.000000', '50.000000'],
        ['gamma', 'occupied', '3', '2', '25.000000', '50.000000', '+25.000000', '50.000000', '50.000000']]
    for value in ('rgb(85,255,0)', 'rgb(255,255,0)', 'rgb(255,84,0)',
                  'Diagnostics: none', '-50.000000', '+25.000000'):
        assert value in result.stdout


def test_selection_and_output_errors(tmp_path: Path) -> None:
    for selection in ([], ['--scenario', 'unknown'],
                      ['--scenario', 'overview', '--all']):
        result = command('haa-demo', 'generate', '--output', str(tmp_path), *selection)
        assert result.returncode != 0
        assert not list(tmp_path.iterdir())
    target = tmp_path / 'file'
    target.write_text('keep')
    result = command('haa-demo', 'generate', '--all', '--output', str(target))
    assert result.returncode == 1
    assert 'Error:' in result.stderr
    assert target.read_text() == 'keep'


def test_catalog_cases(tmp_path: Path) -> None:
    import shlex

    listed = command('haa-demo', 'list')
    for name in ('ties', 'diagnostics', 'comparison', 'precision', 'empty', 'cli-only'):
        assert f'{name} v1' in listed.stdout
    result = command('haa-demo', 'generate', '--all', '--output', str(tmp_path))
    assert result.returncode == 0, result.stderr
    emitted = [shlex.split(line) for line in result.stdout.splitlines() if line.startswith('haa-report ')]
    expected = {
        (control + '-v1-control', mode, variants)
        for control in ('overview', 'comparison', 'comparison-disjoint', 'empty')
        for mode, variants in (('view', ('before-v1',)), ('view', ('after-v1',)),
                               ('compare', ('before-v1', 'after-v1')))
    } | {(control + '-v1-control', 'view', ('sample-v1',)) for control in (
        'ties-groups', 'ties-top', 'ties-bottom', 'ties-all', 'ties-singleton',
        'diagnostics', 'precision', 'cli-only')}
    assert {(Path(args[2]).stem, args[1], tuple(args[3:-1])) for args in emitted} == expected
    assert len(emitted) == len(expected)
    for line in result.stdout.splitlines():
        if line.startswith('haa-report '):
            report = command(*shlex.split(line))
            assert report.returncode == 0, report.stderr
    snapshots = {path.relative_to(tmp_path): path.read_bytes() for path in tmp_path.rglob('*.csv')}
    for name in ('overview', 'ties', 'diagnostics', 'comparison', 'precision', 'empty', 'cli-only'):
        destination = tmp_path / 'individual' / name
        generated = command('haa-demo', 'generate', '--scenario', name, '--output', str(destination))
        assert generated.returncode == 0, generated.stderr
        assert {path.relative_to(destination): path.read_bytes() for path in destination.rglob('*.csv')} == {
            path: content for path, content in snapshots.items() if path.parts[0] == name + '-v1'}
    assert 'CLI-only' in listed.stdout
    rejected = command('haa-demo', 'seed', '--scenario', 'cli-only', '--url', 'http://127.0.0.1:1')
    assert rejected.returncode != 0
    assert 'offline-only' in rejected.stderr
    rejected = command('haa-demo', 'verify', '--scenario', 'cli-only', '--url', 'http://127.0.0.1:1')
    assert rejected.returncode == 1 and 'offline-only' in rejected.stderr


def test_catalog_literal_report_expectations(tmp_path: Path) -> None:
    result = command('haa-demo', 'generate', '--all', '--output', str(tmp_path))
    assert result.returncode == 0
    cases = {
        'ties-groups': [('a', '1', '75.000000'), ('b', '1', '75.000000'),
                        ('c', '3', '25.000000'), ('d', '3', '25.000000')],
        'ties-top': [('a', '1', '75.000000'), ('b', '1', '75.000000'),
                     ('c', '1', '75.000000'), ('d', '4', '25.000000')],
        'ties-bottom': [('a', '1', '75.000000'), ('b', '2', '25.000000'),
                        ('c', '2', '25.000000'), ('d', '2', '25.000000')],
        'ties-all': [('a', '1', '50.000000'), ('b', '1', '50.000000'), ('c', '1', '50.000000')],
        'ties-singleton': [('a', '1', '50.000000')],
    }
    for control, expected in cases.items():
        source = tmp_path / 'ties-v1' / f'{control}-v1-control.csv'
        report = command('haa-report', 'view', str(source), 'sample-v1', '--details')
        assert report.returncode == 0, report.stderr
        rows = [[cell.strip() for cell in line.split('│')[1:-1]]
                for line in report.stdout.splitlines() if line.startswith('│')]
        for model, rank, score in expected:
            assert [model, 'occupied', rank, score, '50.000000'] in rows
    source = tmp_path / 'diagnostics-v1/diagnostics-v1-control.csv'
    report = command('haa-report', 'view', str(source), 'sample-v1', '--details')
    assert report.returncode == 0, report.stderr
    for reason in ('zero acceptable holding duration', 'zero unacceptable holding duration',
                   'no user-initiated transitions', 'only one transition direction observed'):
        assert reason in report.stdout
    source = tmp_path / 'precision-v1/precision-v1-control.csv'
    assert '9007199254740993,9007199254740992,1,1' in source.read_text(encoding='utf-8')
    source = tmp_path / 'empty-v1/empty-v1-control.csv'
    assert len(source.read_text(encoding='utf-8').splitlines()) == 1
    source = tmp_path / 'cli-only-v1/cli-only-v1-control.csv'
    assert '灯,occupied,sample-v1,0,0,0,0' in source.read_text(encoding='utf-8')
