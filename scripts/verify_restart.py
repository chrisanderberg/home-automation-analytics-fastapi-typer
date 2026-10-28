"""Run against a disposable PostgreSQL cluster: PG_BIN=/path/to/bin uv run python scripts/verify_restart.py."""
import csv
import io
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

import httpx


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
                with httpx.Client(base_url=f'http://127.0.0.1:{api_port}') as client:
                    assert client.post('/controls', json={'id': 'room'}).status_code == 201
                    for kind in ('models', 'conditions', 'variants'):
                        assert client.post(f'/controls/room/{kind}', json={'id': 'one'}).status_code == 201
                    body = dict(model='one', condition='one', variant='one', acceptable_holding_ms=900000,
                                unacceptable_holding_ms=100000, acceptable_to_unacceptable_transitions=9,
                                unacceptable_to_acceptable_transitions=1)
                    assert client.post('/controls/room/observations', json=body,
                                       headers={'Idempotency-Key': 'persist'}).status_code == 204
                    before = client.get('/controls/room/data.csv').text
                api.terminate()
                api.wait(timeout=10)
                api = None
                postgres('restart')
                api = start_api()
                with httpx.Client(base_url=f'http://127.0.0.1:{api_port}') as client:
                    assert client.get('/controls/room/data.csv').text == before
                    assert client.post('/controls/room/observations', json=body,
                                       headers={'Idempotency-Key': 'persist'}).status_code == 204
                    assert client.get('/controls/room/data.csv').text == before
                    body['acceptable_holding_ms'] = 1
                    assert client.post('/controls/room/observations', json=body,
                                       headers={'Idempotency-Key': 'persist'}).status_code == 409
                    assert client.get('/controls/room/data.csv').text == before
                    assert list(csv.DictReader(io.StringIO(before)))[0]['acceptable_holding_ms'] == '900000'
                print('PASS: evidence and deduplication survive real API and PostgreSQL restarts')
            finally:
                if api is not None:
                    api.terminate()
                    api.wait(timeout=10)
                postgres('stop')


if __name__ == '__main__':
    main()
