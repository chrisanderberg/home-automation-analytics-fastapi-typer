"""Run a disposable, seeded development app from this checkout."""
import argparse
import fcntl
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
from time import monotonic, sleep
from typing import Callable, TextIO
from urllib.parse import quote
from uuid import uuid4

import httpx
import psycopg

from analytics.demo_catalog import CATALOG, Scenario

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = Path('workflow-output/dev-app')
LOG = 'startup.log'
COMMAND = 'uv run --locked python scripts/dev_app.py'


def wait_for(description: str, ready: Callable[[], bool], timeout: int) -> None:
    deadline = monotonic() + timeout
    while monotonic() < deadline:
        if ready():
            return
        sleep(0.2)
    raise RuntimeError(f'Timed out waiting for {description}')


def docker(*args: str, log: TextIO, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(['docker', *args], text=True, capture_output=True, timeout=180, env=env)
    log.write(result.stdout + result.stderr)
    log.flush()
    result.check_returncode()
    return result.stdout.strip()


def api_ready(url: str, timeout: float = 3) -> bool:
    try:
        return httpx.get(url + '/controls', timeout=timeout, trust_env=False).status_code == 200
    except httpx.RequestError:
        return False


def api_running(output: Path) -> bool:
    try:
        with (output / 'api.lock').open() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    except FileNotFoundError:
        pass
    return False


def serve(output: Path, lock_fd: int, socket_fd: int) -> None:
    # The detached supervisor inherits the lock and signals only its own child.
    # Status and stop never rely on a PID saved by a previous invocation.
    with os.fdopen(lock_fd), socket.socket(fileno=socket_fd) as listener:
        with subprocess.Popen([
            sys.executable, '-m', 'uvicorn', 'analytics.app:create_app', '--factory',
            '--fd', str(socket_fd), '--reload', '--reload-dir', 'src/analytics',
            '--no-access-log', '--timeout-graceful-shutdown', '5',
        ], pass_fds=(socket_fd,), start_new_session=True) as server:
            listener.close()
            while server.poll() is None:
                if (output / 'stop-api').exists():
                    server.terminate()
                    try:
                        server.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        os.killpg(server.pid, signal.SIGKILL)
                    return
                sleep(0.2)
            raise SystemExit(server.returncode)


def stop(output: Path, log: TextIO) -> None:
    (output / 'stop-api').touch()
    wait_for('the API to stop', lambda: not api_running(output), 15)
    name = 'haa-dev-app-' + output.name
    try:
        docker('rm', '--force', '--volumes', name, log=log)
    except subprocess.CalledProcessError as error:
        if f'No such container: {name}' not in error.stderr:
            raise


def start(scenario: Scenario) -> None:
    output = OUTPUT / uuid4().hex
    output.mkdir(parents=True, mode=0o700)
    step = 'checking Docker'
    docker_attempted = False
    with (output / LOG).open('w', buffering=1) as log:
        try:
            if shutil.which('docker') is None:
                raise RuntimeError('Install Docker (on Debian/Ubuntu: sudo apt install docker.io) '
                                   'and start its daemon')
            try:
                docker('info', '--format', '{{.ServerVersion}}', log=log)
            except subprocess.CalledProcessError:
                raise RuntimeError('Start Docker (on Linux with systemd: sudo systemctl start docker) '
                                   'and verify access with docker info') from None

            step = 'starting PostgreSQL'
            print('Starting PostgreSQL. Docker may need to pull postgres:17.', flush=True)
            password = secrets.token_urlsafe(24)
            docker_attempted = True
            name = 'haa-dev-app-' + output.name
            docker('run', '--detach', '--name', name, '-p', '127.0.0.1::5432',
                   '-e', 'POSTGRES_USER=analytics', '-e', 'POSTGRES_DB=analytics',
                   '-e', 'POSTGRES_PASSWORD', 'postgres:17', log=log,
                   env=dict(os.environ, POSTGRES_PASSWORD=password))
            address = docker('port', name, '5432/tcp', log=log)
            url = f'postgresql://analytics:{password}@{address}/analytics'
            env = {key: value for key, value in os.environ.items() if not key.startswith('UVICORN_')}
            env['DATABASE_URL'] = url

            def database_ready() -> bool:
                try:
                    with psycopg.connect(url, connect_timeout=1):
                        return True
                except psycopg.OperationalError:
                    return False

            step = 'waiting for PostgreSQL'
            wait_for('PostgreSQL', database_ready, 60)
            step = 'applying migrations'
            subprocess.run([sys.executable, '-m', 'alembic', '-c', 'alembic.ini', 'upgrade', 'head'],
                           env=env, stdout=log, stderr=log, check=True, timeout=60)
            step = 'starting the API'
            with socket.socket() as listener, (output / 'api.lock').open('w') as lock:
                listener.bind(('127.0.0.1', 0))
                base_url = f'http://127.0.0.1:{listener.getsockname()[1]}'
                (output / 'url').write_text(base_url + '\n')
                fcntl.flock(lock, fcntl.LOCK_EX)
                supervisor = subprocess.Popen(
                    [sys.executable, __file__, '_serve', str(output),
                     str(lock.fileno()), str(listener.fileno())],
                    env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                    pass_fds=(lock.fileno(), listener.fileno()), start_new_session=True,
                )
            step = 'waiting for the API'

            def supervisor_ready() -> bool:
                if supervisor.poll() is not None:
                    raise RuntimeError('The API supervisor exited before readiness')
                return api_ready(base_url, timeout=1)

            wait_for('the API', supervisor_ready, 30)
            step = 'seeding and verifying the scenario'
            with (output / 'seed.txt').open('w') as seed_output:
                subprocess.run(
                    [str(Path(sys.executable).with_name('haa-demo')), 'seed', '--url', base_url,
                     '--scenario', scenario.name, '--output', str(output)],
                    stdout=seed_output, stderr=subprocess.STDOUT, check=True, timeout=120,
                    env=dict(env, NO_PROXY='*', no_proxy='*'),
                )
            print((output / 'seed.txt').read_text(), end='')
            print(f'Configuration: {base_url}/configuration\nSwagger: {base_url}/docs')
            for control in scenario.controls:
                print(f'Evidence CSV: {base_url}/controls/{quote(control.definition.id, safe="")}/data.csv')
            print(f'Output: {output}\nStatus: {COMMAND} status {output.name}'
                  f'\nStop: {COMMAND} stop {output.name}')
        except (Exception, KeyboardInterrupt) as error:
            if isinstance(error, subprocess.CalledProcessError):
                detail = f'Command exited with status {error.returncode}'
            elif isinstance(error, subprocess.TimeoutExpired):
                detail = f'Command timed out after {error.timeout} seconds'
            elif isinstance(error, KeyboardInterrupt):
                detail = 'Startup interrupted'
            else:
                detail = str(error)
            print(f'Failed while {step}. {detail}. See {output / LOG}.', file=sys.stderr)
            if step == 'seeding and verifying the scenario':
                print(f'Seed diagnostics: {output / "seed.txt"}', file=sys.stderr)
            if docker_attempted:
                try:
                    stop(output, log)
                except (OSError, RuntimeError, subprocess.SubprocessError) as cleanup_error:
                    print(f'Cleanup failed: {cleanup_error}. Retry with {COMMAND} stop {output.name}',
                          file=sys.stderr)
            raise SystemExit(1) from None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    startup = commands.add_parser('start', help='start, seed, and verify an instance')
    scenarios = {scenario.name: scenario for scenario in CATALOG if scenario.service_supported}
    startup.add_argument('--scenario', choices=scenarios, default='overview')
    commands.add_parser('status', help='check an instance').add_argument('instance')
    commands.add_parser('stop', help='remove an instance').add_argument('instance')
    args = parser.parse_args()
    if args.command == 'start':
        def interrupted(_signum: int, _frame: object) -> None:
            raise KeyboardInterrupt

        signal.signal(signal.SIGTERM, interrupted)
        start(scenarios[args.scenario])
        return
    output = OUTPUT / args.instance
    if not re.fullmatch(r'[0-9a-f]{32}', args.instance) or not (output / LOG).is_file():
        parser.error('Supply a known instance ID from this checkout')
    if args.command == 'status':
        if api_running(output):
            url = (output / 'url').read_text().strip()
            if api_ready(url):
                print(f'Ready: {url}')
                return
            print(f'API running but unavailable: {url}. See {output / LOG}.')
        else:
            print(f'API stopped. Output: {output}')
        raise SystemExit(1)
    try:
        with (output / LOG).open('a') as log:
            stop(output, log)
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Stop failed: {error}. See {output / LOG}.\n')
    print(f'Stopped. Output: {output}')


if __name__ == '__main__':
    os.chdir(ROOT)
    if sys.argv[1:2] == ['_serve']:
        serve(Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    else:
        main()
