import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time

import httpx


def test_complete_workflow_and_offline_reports(database_url: str, tmp_path: Path) -> None:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base_url = f'http://127.0.0.1:{port}'
    env = dict(os.environ, DATABASE_URL=database_url)

    def operator(step: str) -> None:
        arguments = [sys.executable, 'scripts/operator_workflow.py', step, '--output', str(tmp_path)]
        if step in ('seed', 'verify-restart'):
            arguments += ['--url', base_url]
        subprocess.run(arguments, check=True, timeout=120)

    with (tmp_path / 'api.log').open('w') as log:
        def start() -> subprocess.Popen[str]:
            process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'analytics.app:create_app',
                                        '--factory', '--port', str(port)], env=env, stdout=log, stderr=log, text=True)
            for _ in range(100):
                if process.poll() is not None:
                    raise AssertionError((tmp_path / 'api.log').read_text())
                try:
                    if httpx.get(base_url + '/controls', timeout=1).status_code == 200:
                        return process
                except httpx.ConnectError:
                    pass
                time.sleep(.1)
            process.terminate()
            process.wait(timeout=10)
            raise AssertionError('API startup timed out')

        process = start()
        try:
            operator('seed')
            operator('reports')
            process.terminate()
            process.wait(timeout=10)
            operator('offline')
            shutil.rmtree(tmp_path / 'catalog')
            process = start()
            operator('verify-restart')
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
