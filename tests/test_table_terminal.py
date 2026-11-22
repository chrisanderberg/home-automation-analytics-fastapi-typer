"""Report formatting through the CLI, including a real terminal stream."""
import errno
import os
from pathlib import Path
import pty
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
    try:
        process = subprocess.Popen([sys.executable, '-c', 'from analytics.reporting import app; app()',
                                    command, str(source), 'L', *(['R'] if command == 'compare' else []),
                                    *(['--details'] if details else [])], stdout=slave, stderr=slave,
                                   env=dict({key: value for key, value in os.environ.items() if key != 'NO_COLOR'},
                                            TERM='xterm-256color', COLORTERM='truecolor', COLUMNS=str(width)))
        os.close(slave)
        chunks = []
        while True:
            try:
                chunk = os.read(master, 65536)
            except OSError as error:
                if error.errno != errno.EIO:
                    raise
                break
            if not chunk:
                break
            chunks.append(chunk)
        assert process.wait(timeout=10) == 0
    finally:
        os.close(master)
    output = b''.join(chunks).decode().replace('\r\n', '\n')
    assert '\x1b[1m' in output
    if command == 'view':
        assert '\x1b[38;' in output
    import re
    plain = re.sub(r'\x1b\[[0-9;]*m', '', output)
    assert '\n\n\n' not in plain
    lines = plain.splitlines()
    for index, line in enumerate(lines):
        if line.startswith(('┗', '└')):
            assert index + 1 == len(lines) or lines[index + 1] == ''
    if details and command == 'compare':
        assert '\n\nShared population\n\nScores\n' in plain
