"""Report formatting through the CLI, including a real terminal stream."""
import errno
import os
from pathlib import Path
import pty
import select
import time
import subprocess
import sys

import pytest


@pytest.mark.parametrize('command', ['view', 'compare'])
@pytest.mark.parametrize('details', [False, True])
@pytest.mark.parametrize('width', [48, 100])
def test_terminal_headers_and_boundaries(tmp_path: Path, command: str, details: bool, width: int) -> None:
    source = tmp_path / 'evidence.csv'
    source.write_text('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
                      'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n'
                      'A,c,L,1,1,1,3\nB,c,L,1,1,1,1\nA,c,R,1,1,1,3\nB,c,R,1,1,1,1\n')
    master, slave = pty.openpty()
    process = None
    slave_open = True
    deadline = time.monotonic() + 30
    try:
        process = subprocess.Popen([sys.executable, '-c', 'from analytics.reporting import app; app()',
                                    command, str(source), 'L', *(['R'] if command == 'compare' else []),
                                    *(['--details'] if details else [])], stdout=slave, stderr=slave,
                                   env=dict({key: value for key, value in os.environ.items() if key != 'NO_COLOR'},
                                            TERM='xterm-256color', COLORTERM='truecolor', COLUMNS=str(width)))
        os.close(slave)
        slave_open = False
        chunks = []
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not select.select([master], [], [], remaining)[0]:
                raise TimeoutError('Report terminal output timed out')
            try:
                chunk = os.read(master, 65536)
            except OSError as error:
                if error.errno != errno.EIO:
                    raise
                break
            if not chunk:
                break
            chunks.append(chunk)
        assert process.wait(timeout=max(0.001, deadline - time.monotonic())) == 0
    finally:
        if slave_open:
            os.close(slave)
        os.close(master)
        if process is not None and process.poll() is None:
            process.kill()
            process.wait(timeout=5)
    output = b''.join(chunks).decode().replace('\r\n', '\n')
    assert '\x1b[1m' in output
    if command == 'view':
        assert '\x1b[38;' in output
    import re
    plain = re.sub(r'\x1b\[[0-9;]*m', '', output)
    assert '\n\n\n' not in plain
    lines = plain.splitlines()
    footers = [index for index, line in enumerate(lines) if line.startswith(('┗', '└'))]
    assert footers
    for index in footers:
        assert index + 1 == len(lines) or lines[index + 1] == ''
    if details and command == 'compare':
        assert '\n\nShared population\n\nScores\n' in plain


def test_extremely_narrow_compact_tables_preserve_unicode(tmp_path: Path) -> None:
    from typer.testing import CliRunner
    from analytics.reporting import app
    source = tmp_path / 'narrow.csv'
    source.write_text('model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,'
                      'acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions\n' + '漢字,条件,before,1,1,1,1\n漢字,条件,after,1,1,1,1\n', encoding='utf-8')
    runner = CliRunner()
    for args, width in [(['view', str(source), 'before'], '10'),
                        (['compare', str(source), 'before', 'after'], '20')]:
        result = runner.invoke(app, args, env={'COLUMNS': width})
        assert result.exit_code == 0
        table = result.stdout.split('┏', 1)[1].split('┘', 1)[0]
        data_rows = [[cell.strip() for cell in line.split('│')[1:-1]]
                     for line in table.splitlines() if line.startswith('│')]
        header_rows = [[cell.strip() for cell in line.split('┃')[1:-1]]
                       for line in table.splitlines() if line.startswith('┃')]
        assert ''.join(row[0] for row in data_rows) == '漢字'
        condition_rows = header_rows if args[0] == 'view' else data_rows
        assert ''.join(row[1] for row in condition_rows) == '条件'
        if args[0] == 'compare':
            rows = [line for line in table.splitlines() if line.startswith('│')]
            assert any('=' in line for line in rows)
