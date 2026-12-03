"""Verify a disposable Compose deployment using .env.example, then remove its data."""
import httpx
import os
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
            print('PASS: Compose readiness, migrations, persistent storage, and offline reporting')
        finally:
            compose('down', '--volumes')  # Only this randomly named test project.


if __name__ == '__main__':
    main()
