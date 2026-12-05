"""Exercise the operator scheduling command against disposable PostgreSQL."""
from datetime import datetime, timezone, timedelta
import os
from pathlib import Path
import subprocess
import shutil
import shlex
import sys
from uuid import uuid4


def test_daily_schedule(tmp_path: Path) -> None:
    import httpx
    env = dict(os.environ, COMPOSE_FILE=str(Path('compose.yaml').resolve()), COMPOSE_PROJECT_NAME='schedule-' + uuid4().hex,
               POSTGRES_PASSWORD='disposable', HAA_PORT='0', HAA_BIND_ADDRESS='127.0.0.1', HAA_BACKUP_DIRECTORY=str(tmp_path))
    def compose(*args: str, cleanup: bool = False) -> None:
        body_error = sys.exc_info()[1]
        try:
            result = subprocess.run(['docker', 'compose', *args], env=env, capture_output=True, text=True, timeout=180)
        except (subprocess.TimeoutExpired, OSError) as error:
            if cleanup and body_error is not None:
                body_error.add_note('Compose teardown failed for ' + env['COMPOSE_PROJECT_NAME'] + ': ' + str(error))
                return
            raise
        if result.returncode:
            message = env['COMPOSE_PROJECT_NAME'] + ': ' + result.stdout + result.stderr
            if cleanup and body_error is not None:
                body_error.add_note('Compose teardown failed: ' + message)
            else:
                raise AssertionError(message)
    def command(*args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, 'scripts/scheduled_backup.py', *args],
                              env=env, capture_output=True, text=True, timeout=120)
    try:
        compose('up', '-d', '--build', '--wait')
        address = subprocess.run(['docker', 'compose', 'port', 'api', '8000'], env=env,
                                 capture_output=True, text=True, check=True, timeout=30).stdout.strip()
        url = 'http://' + address + '/backup-status'
        assert 'No successful backup yet' in httpx.get(trust_env=False, url=url).text
        result = command('daily', '--at', '2020-01-01T00:00:00+00:00')
        assert result.returncode == 0, result.stderr
        assert len(list(tmp_path.glob('daily-*.dump'))) == 1
        assert command('daily', '--at', '2020-01-01T00:00:00+00:00').returncode == 0
        assert len(list(tmp_path.glob('daily-*.dump'))) == 1

        assert '2020-01-01T00:00:00+00:00' in httpx.get(trust_env=False, url=url).text
        assert 'Backup overdue' in httpx.get(trust_env=False, url=url).text
        assert command('pre-upgrade', '--at', '2020-01-01T01:00:00+00:00').returncode == 0
        protected = next(tmp_path.glob('pre-upgrade-*.dump'))
        original = protected.read_bytes()
        assert command('pre-upgrade', '--at', '2020-01-01T02:00:00+00:00').returncode != 0
        assert protected.read_bytes() == original
        for day in range(2, 10):
            assert command('daily', '--at', f'2020-01-{day:02}T00:00:00+00:00').returncode == 0
        assert sorted(path.name for path in tmp_path.glob('daily-*.dump')) == [
            f'daily-202001{day:02}T000000000000.dump' for day in range(3, 10)]
        assert protected.exists()
        env['HAA_BACKUP_DIRECTORY'] = str(tmp_path / 'missing')
        assert command('daily', '--at', '2020-01-10T00:00:00+00:00').returncode == 1
        page = httpx.get(trust_env=False, url=url).text
        assert 'Backup failed' in page
        assert '2020-01-09T00:00:00+00:00' in page
        assert protected.exists()
        compose('restart', 'db', 'api')
        compose('up', '-d', '--wait')
        address = subprocess.run(['docker', 'compose', 'port', 'api', '8000'], env=env,
                                 capture_output=True, text=True, check=True, timeout=30).stdout.strip()
        url = 'http://' + address + '/backup-status'
        assert 'Backup failed' in httpx.get(trust_env=False, url=url).text
        env['HAA_BACKUP_DIRECTORY'] = str(tmp_path)
        assert command('verify-upgrade').returncode == 0
        assert not protected.exists()
        # Real PostgreSQL commits, but the caller loses the success acknowledgement.
        docker = shutil.which('docker')
        assert docker is not None
        shim_directory = tmp_path / 'bin'
        shim_directory.mkdir()
        shim = shim_directory / 'docker'
        shim_code = shim_directory / 'docker.py'
        shim_code.write_text('import subprocess, sys\n'
                        f'result = subprocess.run([{docker!r}, *sys.argv[1:]])\n'
                        'lost = any("UPDATE backup_status SET last_success=" in arg and "protected=" in arg for arg in sys.argv)\n'
                        'sys.exit(1 if lost and result.returncode == 0 else result.returncode)\n')
        shim.write_text('#!/bin/sh\nexec ' + shlex.quote(sys.executable) + ' ' + shlex.quote(str(shim_code)) + ' \"$@\"\n')
        shim.chmod(0o755)
        env['PATH'] = str(shim_directory) + os.pathsep + os.environ['PATH']
        try:
            assert command('pre-upgrade', '--at', '2020-01-10T00:00:00+00:00').returncode == 1
        finally:
            env['PATH'] = os.environ['PATH']
        retained = next(tmp_path.glob('pre-upgrade-*.dump'))
        assert retained.stat().st_size > 0
        # Routine success must not erase unresolved pre-upgrade publication.
        assert command('daily', '--at', '2020-01-10T02:00:00+00:00').returncode == 0
        response = httpx.get(trust_env=False, url=url)
        assert response.status_code == 200 and 'Pre-upgrade backup requires recovery' in response.text
        saved = retained.read_bytes()
        retained.write_bytes(b'invalid archive')
        assert command('pre-upgrade').returncode == 1
        retained.write_bytes(saved)
        assert command('pre-upgrade').returncode == 0
        assert retained.read_bytes() == saved
        response = httpx.get(trust_env=False, url=url)
        assert response.status_code == 200 and 'Pre-upgrade backup requires recovery' not in response.text
        assert command('pre-upgrade').returncode == 1
        assert retained.exists()
        assert command('verify-upgrade').returncode == 0
        assert not retained.exists()
        for age, overdue in ((26 * 60 - 5, False), (26 * 60 + 5, True)):
            assert command('verify-upgrade').returncode == 0
            at = (datetime.now(timezone.utc) - timedelta(minutes=age)).isoformat()
            assert command('pre-upgrade', '--at', at).returncode == 0
            response = httpx.get(trust_env=False, url=url)
            assert response.status_code == 200
            page = response.text
            assert ('Backup overdue' in page) is overdue
            assert 'Backup failed' not in page
        result = subprocess.run([sys.executable, 'scripts/database_backup.py', 'backup'], env=env, capture_output=True, text=True, timeout=120)
        assert result.returncode == 0
        response = httpx.get(trust_env=False, url=url)
        assert response.status_code == 200
        assert 'Backup overdue' not in response.text
        assert 'No successful backup yet' not in response.text
        assert 'Backup failed' not in response.text
        env['HAA_BACKUP_DIRECTORY'] = str(tmp_path / 'missing')
        result = subprocess.run([sys.executable, 'scripts/database_backup.py', 'backup'], env=env, capture_output=True, text=True, timeout=120)
        assert result.returncode != 0
        assert 'Backup failed' in httpx.get(trust_env=False, url=url).text
        assert not list(tmp_path.glob('.incomplete-*'))
        env['HAA_BACKUP_DIRECTORY'] = str(tmp_path / 'missing')
        assert command('daily', '--at', '2020-01-09T12:00:00+00:00').returncode == 1
        env['HAA_BACKUP_DIRECTORY'] = str(tmp_path)
        assert command('daily', '--at', '2020-01-09T12:00:00+00:00').returncode == 0
        response = httpx.get(trust_env=False, url=url)
        assert response.status_code == 200 and 'Backup failed' not in response.text
    finally:
        compose('down', '-v', cleanup=True)


def test_missing_docker_reports_failure_without_traceback(tmp_path: Path) -> None:
    script = Path('scripts/scheduled_backup.py').resolve()
    result = subprocess.run([sys.executable, str(script), 'daily'], cwd=tmp_path,
                            env={**os.environ, 'PATH': str(tmp_path)},
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 1
    assert result.stderr == 'Backup failed. Check database and configured directory availability.\n'
