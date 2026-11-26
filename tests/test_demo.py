import os
from pathlib import Path
import subprocess


def command(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, text=True, capture_output=True,
                          env={**os.environ, 'COLUMNS': '240'}, check=False)


def test_installed_catalog() -> None:
    result = command('haa-demo', 'list')
    assert result.returncode == 0, result.stderr
    assert 'overview v1' in result.stdout
    assert 'offline' in result.stdout
    assert 'seed' not in command('haa-demo', '--help').stdout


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
    assert source.read_text() == expected
    assert command('haa-demo', 'generate', '--all', '--output', str(destination)).returncode == 0
    assert source.read_text() == expected
    commands = [shlex.split(line) for line in result.stdout.splitlines()
                if line.startswith('haa-report ')]
    assert len(commands) == 3
    reports = [command(*args) for args in commands]
    assert all(report.returncode == 0 for report in reports)
    def cells(output: str) -> list[list[str]]:
        return [[cell.strip() for cell in line.split('│')[1:-1]]
                for line in output.splitlines() if line.startswith('│')]
    assert ['alpha', 'occupied', '1', '75.000000', '50.000000'] in cells(reports[0].stdout)
    assert ['beta', 'occupied', '1', '75.000000', '50.000000'] in cells(reports[1].stdout)
    compared = cells(reports[2].stdout)
    for row in (['alpha', 'occupied', '1', '3', '↓ 2'],
                ['beta', 'occupied', '2', '1', '↑ 1'],
                ['gamma', 'occupied', '3', '2', '↑ 1'],
                ['alpha', 'occupied', '75.000000', '25.000000', '-50.000000'],
                ['beta', 'occupied', '50.000000', '75.000000', '+25.000000'],
                ['gamma', 'occupied', '25.000000', '50.000000', '+25.000000']):
        assert row in compared or any(row == item[:2] + item[4:7] for item in compared)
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
