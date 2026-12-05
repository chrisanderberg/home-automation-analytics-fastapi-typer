"""Actual packaged commands against a disposable Compose PostgreSQL service."""
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4


def test_backup_restore(tmp_path: Path) -> None:
    env = dict(os.environ, COMPOSE_PROJECT_NAME='backup-test-' + uuid4().hex,
               POSTGRES_PASSWORD='disposable-test-password', HAA_BACKUP_DIRECTORY=str(tmp_path))
    def compose(*args: str, input: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(['docker', 'compose', *args], env=env, input=input, capture_output=True, check=True)
    def command(*args: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run([sys.executable, 'scripts/database_backup.py', *args], env=env, capture_output=True)
    def sql(statement: str) -> bytes:
        return compose('exec', '-T', 'db', 'psql', '-U', 'analytics', '-d', 'analytics', '-Atc', statement).stdout
    try:
        compose('up', '-d', '--wait', 'db')
        sql('CREATE TABLE backup_status (last_success timestamptz, failed boolean, daily_date date, protected text, protected_pending boolean DEFAULT false); INSERT INTO backup_status VALUES (NULL, false, NULL, NULL, false)')
        sql('CREATE TABLE recovery_probe (value integer); INSERT INTO recovery_probe VALUES (42)')
        result = command('backup')
        assert result.returncode == 0, result.stderr
        artifact = Path(result.stdout.decode().strip())
        assert artifact.is_file()
        assert command('restore', artifact.name).returncode != 0  # Never overwrite an existing deployment.
        sql('DROP TABLE recovery_probe, backup_status')
        for create, drop in [("CREATE FUNCTION public.probe() RETURNS int LANGUAGE sql AS 'SELECT 1'", 'DROP FUNCTION public.probe()'), ("CREATE TYPE public.probe AS ENUM ('x')", 'DROP TYPE public.probe'), ('CREATE SCHEMA pgextra', 'DROP SCHEMA pgextra')]:
            sql(create)
            assert command('restore', artifact.name).returncode != 0
            sql(drop)
        assert command('restore', artifact.name).returncode == 0
        assert sql('SELECT value FROM recovery_probe').strip() == b'42'
        before = artifact.read_bytes()
        env['HAA_BACKUP_DIRECTORY'] = str(artifact / 'unavailable')
        failure = command('backup')
        assert failure.returncode != 0
        assert b'disposable-test-password' not in failure.stderr
        assert artifact.read_bytes() == before
        assert list(tmp_path.iterdir()) == [artifact]
        env['HAA_BACKUP_DIRECTORY'] = str(tmp_path)
        compose('stop', 'db')
        assert command('backup').returncode != 0
        assert list(tmp_path.iterdir()) == [artifact]
        assert artifact.read_bytes() == before
    finally:
        compose('down', '-v')


def test_application_recovery(tmp_path: Path) -> None:
    import socket
    import httpx
    from test_demo import command as demo_command

    def port() -> str:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            return str(sock.getsockname()[1])

    project = 'recovery-' + uuid4().hex
    env = dict(os.environ, COMPOSE_PROJECT_NAME=project, POSTGRES_PASSWORD='disposable',
               HAA_BACKUP_DIRECTORY=str(tmp_path), HAA_PORT=port())
    projects = [project, project + '-target']
    def compose(*args: str) -> bytes:
        return subprocess.run(['docker', 'compose', *args], env=env, check=True, capture_output=True).stdout
    def backup(*args: str) -> bytes:
        return subprocess.run([sys.executable, 'scripts/database_backup.py', *args], env=env,
                              check=True, capture_output=True).stdout
    def demo(operation: str, url: str) -> None:
        result = demo_command('haa-demo', operation, '--url', url, '--scenario', 'overview', '--output', str(tmp_path / 'catalog'))
        assert result.returncode == 0, result.stderr
    try:
        compose('up', '-d', '--build', '--wait')
        url = 'http://127.0.0.1:' + env['HAA_PORT']
        demo('seed', url)
        with httpx.Client(base_url=url) as client:
            assert client.post('/controls', json={'id': 'reserved'}).status_code == 201
            assert client.delete('/controls/reserved').status_code == 204
            original = client.get('/controls/overview-v1-control/data.csv').text
            summary = client.get('/controls/overview-v1-control/ingestion-status').json()
            assert summary['accepted_new_count'] > 0
        artifact = Path(backup('backup').decode().strip())
        env.update(COMPOSE_PROJECT_NAME=projects[1], HAA_PORT=port())
        compose('up', '-d', '--wait', 'db')
        backup('restore', artifact.name)
        compose('up', '-d', '--wait', 'api')
        url = 'http://127.0.0.1:' + env['HAA_PORT']
        demo('verify', url)
        with httpx.Client(base_url=url) as client:
            assert client.get('/controls/overview-v1-control/ingestion-status').json() == summary
            assert client.get('/controls/overview-v1-control/data.csv').text == original
            assert client.post('/controls', json={'id': 'reserved'}).status_code == 409
            body = dict(model='alpha', condition='occupied', variant='before-v1', acceptable_holding_ms=10,
                        unacceptable_holding_ms=0, acceptable_to_unacceptable_transitions=0,
                        unacceptable_to_acceptable_transitions=0)
            endpoint = '/controls/overview-v1-control/observations'
            assert client.post(endpoint, json=body, headers={'Idempotency-Key': 'overview-v1-before-v1-alpha'}).status_code == 204
            assert client.get('/controls/overview-v1-control/data.csv').text == original
            assert client.post(endpoint, json=body, headers={'Idempotency-Key': 'continued'}).status_code == 204
            assert 'alpha,occupied,before-v1,110,100,1,3' in client.get('/controls/overview-v1-control/data.csv').text
        columns = compose('exec', '-T', 'db', 'psql', '-U', 'analytics', '-Atc',
                          "SELECT column_name FROM information_schema.columns WHERE table_name='submissions' ORDER BY ordinal_position")
        assert columns.decode().splitlines() == ['control_id', 'key', 'model', 'condition', 'variant']
    finally:
        for name in projects:
            env['COMPOSE_PROJECT_NAME'] = name
            compose('down', '-v')
