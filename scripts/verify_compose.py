"""Verify a disposable Compose deployment using .env.example, then remove its data."""
import httpx
import os
import re

import httpx
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
from uuid import uuid4

from operator_workflow import reports, seed, verify_restart


def main() -> None:
    # A unique project isolates containers and the named volume from operator data.
    project = 'haa-acceptance-' + uuid4().hex[:12]
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    env = dict(os.environ, HAA_BIND_ADDRESS='127.0.0.1', HAA_PORT=str(port))
    # Load only example credentials for this disposable cluster, never a real .env.
    env.pop('POSTGRES_PASSWORD', None)
    env.pop('COMPOSE_FILE', None)
    command = ['docker', 'compose', '-f', 'compose.yaml', '--env-file', '.env.example', '-p', project]

    def compose(*arguments: str) -> None:
        subprocess.run([*command, *arguments], env=env, check=True)

    subprocess.run(['docker', 'info'], check=True, stdout=subprocess.DEVNULL)
    with tempfile.TemporaryDirectory(prefix='haa-compose-') as temporary:
        output = Path(temporary)
        base_url = f'http://127.0.0.1:{port}'
        try:
            compose('up', '--build', '--wait', '--wait-timeout', '180')
            marker = 'synthetic-private-payload'
            with httpx.Client(base_url=base_url, headers={'Connection': 'close'}) as client:
                assert client.post('/controls', json={'id': marker, 'description': marker}).status_code == 201
                assert client.post('/controls', json={'id': marker}).status_code == 409
                assert client.post('/controls', json={'id': '!', 'description': marker}).status_code == 422
                assert client.get('/controls/missing-' + marker).status_code == 404
                assert client.delete('/controls/' + marker).status_code == 204
                assert client.post('/controls', json={'id': marker + '-error', 'description': marker + chr(0)}).status_code == 500
            logs = subprocess.check_output([*command, 'logs', '--no-color', 'api'], env=env, text=True)
            assert 'Application startup complete' in logs
            assert 'Application failure; check deployment and database schema.' in logs
            assert 'Traceback' not in logs
            assert marker not in logs
            assert not re.search(r'"(?:GET|POST|PATCH|DELETE) .* HTTP/', logs), logs
            seed(base_url, output)
            reports(output)
            summaries = {control['id']: httpx.get(
                base_url + '/controls/' + control['id'] + '/ingestion-status').json()
                for control in httpx.get(base_url + '/controls').json()}
            assert any(summary['accepted_new_count'] > 0 for summary in summaries.values())
            compose('down')  # Deliberately retain the named PostgreSQL volume.
            reports(output, verify_saved=True)
            shutil.rmtree(output / 'catalog')
            compose('up', '--wait', '--wait-timeout', '180')
            for control, summary in summaries.items():
                assert httpx.get(base_url + '/controls/' + control + '/ingestion-status').json() == summary
            verify_restart(base_url, output)
            compose('stop', 'db')
            with httpx.Client(base_url=base_url, headers={'Connection': 'close'}) as client:
                for _ in range(2):
                    assert client.post('/controls', json={'id': marker, 'description': marker}).status_code == 500
            logs = subprocess.check_output([*command, 'logs', '--no-color', 'api'], env=env, text=True)
            assert marker not in logs
            assert 'Traceback' not in logs
            assert logs.count('Database unavailable; check database health.') == 1
            print('PASS: Compose readiness, migrations, persistent storage, and offline reporting')
        finally:
            compose('down', '--volumes')  # Only this randomly named test project.


if __name__ == '__main__':
    main()
