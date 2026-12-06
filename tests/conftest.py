import json
import os
import re
import secrets
import shutil
import subprocess
import time
from collections.abc import Callable, Generator, Iterator
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from typing import Literal
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from playwright.sync_api import Error, Page, Request, Response, sync_playwright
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
    if subprocess.run(['docker', 'info'], capture_output=True, timeout=15).returncode != 0:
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
        text=True, timeout=180,
    ).strip()
    try:
        subprocess.run(['docker', 'start', container], check=True, stdout=subprocess.DEVNULL, timeout=30)
        binding = subprocess.check_output(['docker', 'port', container, '5432/tcp'], text=True, timeout=15)
        port = binding.strip().rsplit(':', 1)[1]
        url = f'postgresql://postgres:{password}@127.0.0.1:{port}/postgres'
        deadline = time.monotonic() + 60
        while True:
            try:
                with psycopg.connect(url, connect_timeout=2):
                    break
            except psycopg.OperationalError:
                if time.monotonic() >= deadline:
                    subprocess.run(['docker', 'logs', container], check=False, timeout=15)
                    pytest.fail('Disposable PostgreSQL did not become ready within 60 seconds.', pytrace=False)
                time.sleep(0.25)
        yield url
    finally:
        subprocess.run(
            ['docker', 'rm', '--force', '--volumes', container],
            check=True,
            stdout=subprocess.DEVNULL, timeout=30,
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


class BrowserRecording:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.events: list[dict[str, str | int | None]] = []
        page.on('pageerror', lambda error: self.events.append({
            'kind': 'page_error', 'url': page.url, 'message': str(error),
        }))
        page.context.on('requestfailed', self.record_request_failure)
        page.context.on('response', self.record_response)

    def record_request_failure(self, request: Request) -> None:
        self.events.append({
            'kind': 'request_failed', 'url': request.url,
            'method': request.method, 'failure': request.failure,
        })

    def record_response(self, response: Response) -> None:
        if response.status >= 400:
            self.events.append({
                'kind': 'http_error', 'url': response.url,
                'method': response.request.method, 'status': response.status,
            })

    def save(self, directory: Path, nodeid: str) -> list[str]:
        errors = []
        try:
            self.page.screenshot(path=directory / 'screenshot.png', timeout=5000)
        except (Error, OSError) as error:
            errors.append(f'Screenshot: {error}')
        try:
            self.page.context.tracing.stop(path=directory / 'trace.zip')
        except (Error, OSError) as error:
            errors.append(f'Trace: {error}')
        try:
            (directory / 'diagnostics.json').write_text(json.dumps({
                'test': nodeid,
                'url': self.page.url,
                'viewport': self.page.viewport_size,
                'events': self.events,
                'capture_errors': errors,
            }, indent=2) + '\n', encoding='utf-8')
        except OSError as error:
            errors.append(f'Diagnostics: {error}')
        return errors


browser_recordings = pytest.StashKey[list[BrowserRecording]]()
staged_recordings = pytest.StashKey[tuple[Path, list[str]]]()


def save_recordings(
    recordings: list[BrowserRecording], directory: Path, nodeid: str,
) -> list[str]:
    errors = []
    for index, recording in enumerate(recordings, start=1):
        page_directory = directory
        if len(recordings) > 1:
            page_directory = directory / f'page-{index}'
            page_directory.mkdir()
        errors.extend(recording.save(page_directory, nodeid))
    return errors


@pytest.fixture
def browser_page(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Callable[..., Page]]:
    recordings: list[BrowserRecording] = []
    request.node.stash[browser_recordings] = recordings
    with TemporaryDirectory(prefix='haa-browser-') as traces, sync_playwright() as playwright:
        browser = playwright.chromium.launch(traces_dir=traces)

        def new_page(
            *,
            permissions: list[str] | None = None,
            java_script_enabled: bool = True,
            reduced_motion: Literal['no-preference', 'reduce'] = 'no-preference',
        ) -> Page:
            context = browser.new_context(
                permissions=permissions,
                java_script_enabled=java_script_enabled,
                reduced_motion=reduced_motion,
            )
            context.tracing.start(screenshots=True, snapshots=True, sources=True)
            page = context.new_page()
            recordings.append(BrowserRecording(page))
            return page

        try:
            yield new_page
        finally:
            if recordings:
                # The teardown report arrives after the browser closes.
                staged = tmp_path / 'browser-recordings'
                staged.mkdir()
                errors = save_recordings(recordings, staged, request.node.nodeid)
                request.node.stash[staged_recordings] = (staged, errors)
                recordings.clear()
            browser.close()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None],
) -> Generator[None, pytest.TestReport, pytest.TestReport]:
    report = yield
    recordings = item.stash.get(browser_recordings, [])
    staged = item.stash.get(staged_recordings, None)
    if report.failed and (recordings or staged):
        root = item.config.rootpath / 'browser-failures'
        name = re.sub(r'[^a-zA-Z0-9_-]+', '-', item.name)[:80]
        try:
            root.mkdir(exist_ok=True)
            directory = Path(mkdtemp(prefix=f'{name}-', dir=root))
            details = [f'Browser artifacts: {directory}']
            if staged:
                staged_directory, errors = staged
                shutil.move(str(staged_directory), directory / 'capture')
                details = [f'Browser artifacts: {directory / "capture"}', *errors]
            else:
                details.extend(save_recordings(recordings, directory, report.nodeid))
        except OSError as error:
            details = [f'Browser artifact capture failed: {error}']
        report.sections.append(('Browser failure evidence', '\n'.join(details)))
        recordings.clear()
    elif staged and report.when == 'teardown':
        shutil.rmtree(staged[0])
    return report
