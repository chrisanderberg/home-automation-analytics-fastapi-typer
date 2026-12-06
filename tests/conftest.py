import os
import secrets
import shutil
import subprocess
import time
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.engine import make_url


@pytest.fixture(scope='session')
def test_maintenance_url() -> Iterator[str]:
    configured_url = os.environ.get('TEST_DATABASE_URL')
    if configured_url:
        yield configured_url
        return

    if shutil.which('docker') is None:
        pytest.fail(
            'Install Docker (on Debian/Ubuntu: sudo apt install docker.io) '
            'or set TEST_DATABASE_URL to a PostgreSQL maintenance connection.',
            pytrace=False,
        )
    if subprocess.run(['docker', 'info'], capture_output=True).returncode != 0:
        pytest.fail(
            'Docker is unavailable. Start Docker (on Linux with systemd: '
            'sudo systemctl start docker) and verify access with docker info, '
            'or set TEST_DATABASE_URL.',
            pytrace=False,
        )

    password = secrets.token_urlsafe(24)
    container = subprocess.check_output(
        [
            'docker', 'create', '--publish', '127.0.0.1::5432',
            '--env', 'POSTGRES_PASSWORD', 'postgres:17',
        ],
        env={**os.environ, 'POSTGRES_PASSWORD': password},
        text=True,
    ).strip()
    try:
        subprocess.run(['docker', 'start', container], check=True, stdout=subprocess.DEVNULL)
        binding = subprocess.check_output(['docker', 'port', container, '5432/tcp'], text=True)
        port = binding.strip().rsplit(':', 1)[1]
        url = f'postgresql://postgres:{password}@127.0.0.1:{port}/postgres'
        deadline = time.monotonic() + 60
        while True:
            try:
                with psycopg.connect(url, connect_timeout=2):
                    break
            except psycopg.OperationalError:
                if time.monotonic() >= deadline:
                    subprocess.run(['docker', 'logs', container], check=False)
                    pytest.fail('Disposable PostgreSQL did not become ready within 60 seconds.', pytrace=False)
                time.sleep(0.25)
        yield url
    finally:
        subprocess.run(
            ['docker', 'rm', '--force', '--volumes', container],
            check=True,
            stdout=subprocess.DEVNULL,
        )


@pytest.fixture
def database_url(request: pytest.FixtureRequest, test_maintenance_url: str) -> Iterator[str]:
    # Create a separate database per test; never clear the supplied database.
    admin_url = test_maintenance_url
    name = 'analytics_test_' + uuid4().hex
    with psycopg.connect(admin_url, autocommit=True) as connection:
        create = sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name))
        if getattr(request, 'param', None) == 'icu':
            create += sql.SQL(" TEMPLATE template0 LOCALE_PROVIDER icu ICU_LOCALE 'en-US'")
        connection.execute(create)
        url = make_url(admin_url).set(database=name).render_as_string(hide_password=False)
        try:
            config = Config('alembic.ini')
            config.attributes['database_url'] = url
            command.upgrade(config, 'head')
            yield url
        finally:
            connection.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(name)))
