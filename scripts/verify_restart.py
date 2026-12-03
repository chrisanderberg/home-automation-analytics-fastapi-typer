"""Run against a disposable PostgreSQL cluster: PG_BIN=/path/to/bin uv run python scripts/verify_restart.py."""
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time

import httpx
from operator_workflow import seed, reports, verify_restart


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def main() -> None:
    pg_bin = Path(os.environ['PG_BIN'])
    with tempfile.TemporaryDirectory(prefix='analytics-restart-') as temporary:
        root = Path(temporary)
        data = root / 'data'
        pg_port, api_port = free_port(), free_port()
        env = dict(os.environ, DATABASE_URL=f'postgresql://postgres@127.0.0.1:{pg_port}/postgres')
        subprocess.run([str(pg_bin / 'initdb'), '-D', str(data), '-A', 'trust', '-U', 'postgres'], check=True, stdout=subprocess.DEVNULL)

        def postgres(action: str) -> None:
            subprocess.run([str(pg_bin / 'pg_ctl'), '-D', str(data), '-l', str(root / 'postgres.log'),
                            '-o', f'-h 127.0.0.1 -p {pg_port} -k {root}', '-w', action], check=True,
                           stdout=subprocess.DEVNULL)

        with open(root / 'api.log', 'w') as log:
            def start_api() -> subprocess.Popen[str]:
                process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'analytics.app:create_app',
                                            '--factory', '--port', str(api_port)], env=env,
                                           stdout=log, stderr=log, text=True)
                for _ in range(100):
                    try:
                        if httpx.get(f'http://127.0.0.1:{api_port}/openapi.json').status_code == 200:
                            return process
                    except httpx.ConnectError:
                        pass
                    if process.poll() is not None:
                        raise RuntimeError((root / 'api.log').read_text())
                    time.sleep(.1)
                process.terminate()
                process.wait(timeout=10)
                raise RuntimeError('API startup timed out')

            postgres('start')
            api = None
            try:
                subprocess.run([sys.executable, '-m', 'alembic', 'upgrade', 'head'], env=env, check=True)
                api = start_api()
                base_url = f'http://127.0.0.1:{api_port}'
                seed(base_url, root)
                reports(root)
                controls = httpx.get(base_url + '/controls').json()
                summaries = {control['id']: httpx.get(
                    base_url + '/controls/' + control['id'] + '/ingestion-status').json()
                    for control in controls}
                assert any(summary['accepted_new_count'] > 0 for summary in summaries.values())
                api.terminate()
                api.wait(timeout=10)
                api = None
                postgres('stop')
                try:
                    reports(root, verify_saved=True)
                    shutil.rmtree(root / 'catalog')
                finally:
                    postgres('start')
                api = start_api()
                for control, summary in summaries.items():
                    assert httpx.get(base_url + '/controls/' + control + '/ingestion-status').json() == summary
                verify_restart(base_url, root)
                print('PASS: complete workflow survives real API and PostgreSQL restarts')
            finally:
                if api is not None:
                    api.terminate()
                    api.wait(timeout=10)
                postgres('stop')


if __name__ == '__main__':
    main()
