import csv
import pytest
import io
import shlex
from pathlib import Path
from typing import Any

import httpx
from test_demo import command
from test_web_report import live_service  # Reuse the real Uvicorn fixture.


def test_installed_seed_verify_and_rerun(live_service: str, tmp_path: Path) -> None:
    args = ('--url', live_service, '--scenario', 'overview', '--output', str(tmp_path))
    result = command('haa-demo', 'seed', *args)
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'overview v1: verified' in result.stdout
    export = httpx.get(live_service + '/controls/overview-v1-control/data.csv').text
    rows = list(csv.reader(io.StringIO(export)))
    state = httpx.get(live_service + '/seeds/overview/1')
    assert state.status_code == 200 and state.json()['complete'] is True
    assert sorted(rows[1:]) == sorted([
        [model, 'occupied', variant, '100', '100', str(forward), str(backward)]
        for variant, values in [('before-v1', [('alpha', 1, 3), ('beta', 1, 1), ('gamma', 3, 1)]),
                                ('after-v1', [('alpha', 3, 1), ('beta', 1, 3), ('gamma', 1, 1)])]
        for model, forward, backward in values])
    assert len(rows) == 7
    for operation in ('verify', 'seed'):
        rerun = command('haa-demo', operation, *args)
        assert rerun.returncode == 0, rerun.stdout + rerun.stderr
        assert httpx.get(live_service + '/controls/overview-v1-control/data.csv').text == export
    generated = tmp_path / 'overview-v1' / 'overview-v1-control.csv'
    exported = tmp_path / 'overview-v1' / 'overview-v1-control.export.csv'
    assert sorted(csv.reader(io.StringIO(generated.read_text()))) == sorted(rows)
    assert exported.read_text() == export.replace('\r\n', '\n')
    commands = [shlex.split(line) for line in result.stdout.splitlines() if line.startswith('haa-report ')]
    assert len(commands) == 3
    for args_list in commands:
        report = command(*args_list)
        assert report.returncode == 0, report.stderr
        assert '75.000000' in report.stdout
    urls = [line for line in result.stdout.splitlines() if line.startswith(live_service)]
    assert len(urls) == 3
    assert all(httpx.get(url).status_code == 200 for url in urls)


def overview_manifest() -> dict[str, Any]:
    def definition(identifier: str, description: str) -> dict[str, str | None]:
        return dict(id=identifier, name=None, description=description)
    return {'scenario': 'overview', 'version': 1, 'controls': [{
        'definition': definition('overview-v1-control', 'Overview control'),
        'models': [definition('alpha', 'First strategy'), definition('beta', 'Second strategy'),
                   definition('gamma', 'Third strategy')],
        'conditions': [definition('occupied', 'Observed while occupied')],
        'variants': [definition('before-v1', 'Initial acceptability definition'),
                     definition('after-v1', 'Revised acceptability definition')],
        'submissions': [dict(key=f'overview-v1-{variant}-{model}', payload=dict(
            model=model, condition='occupied', variant=variant, acceptable_holding_ms=100,
            unacceptable_holding_ms=100, acceptable_to_unacceptable_transitions=down,
            unacceptable_to_acceptable_transitions=up)) for variant, model, down, up in (
                ('before-v1', 'alpha', 1, 3), ('before-v1', 'beta', 1, 1), ('before-v1', 'gamma', 3, 1),
                ('after-v1', 'alpha', 3, 1), ('after-v1', 'beta', 1, 3), ('after-v1', 'gamma', 1, 1))]}]}


def test_partial_recovery_and_lost_response(live_service: str, tmp_path: Path) -> None:
    with httpx.Client(base_url=live_service) as client:
        assert client.post('/controls', json={'id': 'unrelated', 'description': 'keep'}).status_code == 201
        registration = client.post('/seeds', json=overview_manifest())
        assert registration.status_code == 200
        control = registration.json()['manifest']['controls'][0]
        for kind in ('models', 'conditions', 'variants'):
            assert client.post('/controls/unrelated/' + kind, json=control[kind][0]).status_code == 201
        assert client.post('/controls/unrelated/observations', json=control['submissions'][0]['payload'],
                           headers={'Idempotency-Key': 'unrelated'}).status_code == 204
        unrelated_evidence = client.get('/controls/unrelated/data.csv').text
        base = '/controls/overview-v1-control'
        # Stop after only some definitions, then resume through the installed command.
        for kind in ('models', 'conditions', 'variants'):
            for definition in control[kind][:1]:
                assert client.post(base + '/' + kind, json=definition).status_code == 201
        submission = control['submissions'][0]
        client.post(base + '/observations', json=submission['payload'],
                    headers={'Idempotency-Key': submission['key']})  # Discard the successful response.
        before = client.get(base + '/data.csv').text
        assert list(csv.reader(io.StringIO(before)))[1:] == [
            ['alpha', 'occupied', 'before-v1', '100', '100', '1', '3']]
        args = ('--url', live_service, '--scenario', 'overview', '--output', str(tmp_path))
        partial = command('haa-demo', 'verify', *args)
        assert partial.returncode != 0
        assert 'partial' in partial.stderr
        assert client.get(base + '/data.csv').text == before
        result = command('haa-demo', 'seed', *args)
        assert result.returncode == 0, result.stdout + result.stderr
        rows = list(csv.reader(io.StringIO(client.get(base + '/data.csv').text)))
        assert ['alpha', 'occupied', 'before-v1', '100', '100', '1', '3'] in rows
        assert len(rows) == 7
        assert client.get('/controls/unrelated').json()['description'] == 'keep'
        assert client.get('/controls/unrelated/data.csv').text == unrelated_evidence
        assert client.delete(base).status_code == 409
        changed = {**submission['payload'], 'acceptable_holding_ms': 101}
        assert client.post(base + '/observations', json=changed,
                           headers={'Idempotency-Key': submission['key']}).status_code == 204
        assert client.get('/seeds/overview/1').json()['complete'] is True


def test_concurrent_installed_seeds(live_service: str, tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    def seed(index: int) -> int:
        result = command('haa-demo', 'seed', '--url', live_service, '--all', '--output', str(tmp_path / str(index)))
        assert result.returncode == 0, result.stdout + result.stderr
        return result.returncode
    with ThreadPoolExecutor(max_workers=4) as executor:
        assert list(executor.map(seed, range(4))) == [0, 0, 0, 0]
    rows = list(csv.reader(io.StringIO(httpx.get(live_service + '/controls/overview-v1-control/data.csv').text)))
    assert len(rows) == 7
    state = httpx.get(live_service + '/seeds/overview/1')
    assert state.status_code == 200 and state.json()['complete'] is True
    assert sorted(rows[1:]) == sorted([
        [model, 'occupied', variant, '100', '100', str(forward), str(backward)]
        for variant, values in [('before-v1', [('alpha', 1, 3), ('beta', 1, 1), ('gamma', 3, 1)]),
                                ('after-v1', [('alpha', 3, 1), ('beta', 1, 3), ('gamma', 1, 1)])]
        for model, forward, backward in values])


def test_browser_emitted_links(live_service: str, tmp_path: Path) -> None:
    from playwright.sync_api import sync_playwright
    result = command('haa-demo', 'seed', '--url', live_service, '--scenario', 'overview', '--output', str(tmp_path))
    assert result.returncode == 0, result.stderr
    urls = [line for line in result.stdout.splitlines() if line.startswith(live_service)]
    assert len(urls) == 3
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for url, variant, ranks in zip(urls[:2], ['before-v1', 'after-v1'], [['1', '2', '3'], ['3', '1', '2']]):
            page.goto(url)
            assert page.get_by_label('Control', exact=True).input_value() == 'overview-v1-control'
            assert page.get_by_label('Evaluation variant').input_value() == variant
            assert page.get_by_role('region', name='Ranking grid').locator('.rank').all_text_contents() == ranks
            page.get_by_text('Scores', exact=True).click()
            assert '75.000000' in page.inner_text('main')
        page.goto(urls[2])
        assert page.get_by_label('Before', exact=True).input_value() == 'before-v1'
        assert page.get_by_label('After', exact=True).input_value() == 'after-v1'
        assert page.get_by_role('table', name='Comparison ranks').locator('tbody tr').all_text_contents() == [
            'betaoccupied21↑1', 'gammaoccupied32↑1', 'alphaoccupied13↓2']
        page.get_by_text('Scores', exact=True).click()
        assert '-50.000000' in page.inner_text('main')
        assert '+25.000000' in page.inner_text('main')
        page.reload()
        assert page.get_by_label('Before', exact=True).input_value() == 'before-v1'
        browser.close()


def test_conflicts_are_non_mutating(live_service: str, tmp_path: Path) -> None:
    import copy
    args = ('--url', live_service, '--all', '--output', str(tmp_path))
    with httpx.Client(base_url=live_service) as client:
        assert command('haa-demo', 'seed', *args).returncode == 0
        baseline = client.get('/controls/overview-v1-control/data.csv').text
        manifest = client.get('/seeds/overview/1').json()['manifest']
        changed = copy.deepcopy(manifest)
        changed['controls'][0]['submissions'][0]['payload']['acceptable_holding_ms'] += 1
        assert client.post('/seeds', json=changed).status_code == 409
        changed = copy.deepcopy(manifest)
        changed['version'] = 2
        assert client.post('/seeds', json=changed).status_code == 409
        assert client.get('/seeds/overview/2').status_code == 404
        assert client.patch('/controls/overview-v1-control/models/alpha', json={'description': 'changed'}).status_code == 200
        for operation in ('seed', 'verify'):
            result = command('haa-demo', operation, *args)
            assert result.returncode != 0
            assert 'models definition conflict' in result.stderr
            assert 'overview' in result.stdout + result.stderr
        assert client.get('/controls/overview-v1-control/data.csv').text == baseline
        assert client.patch('/controls/overview-v1-control/models/alpha', json={'description': 'First strategy'}).status_code == 200
        assert client.post('/controls/overview-v1-control/models', json={'id': 'extra'}).status_code == 201
        assert command('haa-demo', 'seed', *args).returncode != 0
        assert client.delete('/controls/overview-v1-control/models/extra').status_code == 204
        payload = manifest['controls'][0]['submissions'][0]['payload']
        assert client.post('/controls/overview-v1-control/observations', json=payload,
                           headers={'Idempotency-Key': 'outside-manifest'}).status_code == 204
        altered = client.get('/controls/overview-v1-control/data.csv').text
        assert altered != baseline
        for operation in ('seed', 'verify'):
            result = command('haa-demo', operation, *args)
            assert result.returncode != 0
            assert 'submission' in result.stderr
            assert client.get('/controls/overview-v1-control/data.csv').text == altered


def test_cli_selection_and_unavailable_service(tmp_path: Path) -> None:
    for operation in ('seed', 'verify'):
        for selection in ([], ['--scenario', 'missing'], ['--scenario', 'overview', '--all']):
            result = command('haa-demo', operation, '--url', 'http://127.0.0.1:1', *selection,
                             '--output', str(tmp_path))
            assert result.returncode != 0
            expected = 'No such option' if '--force' in selection else 'Unknown scenario' if 'missing' in selection else 'Select exactly one'
            assert expected in result.stderr
        result = command('haa-demo', operation, '--url', 'http://127.0.0.1:1', '--all', '--output', str(tmp_path))
        assert result.returncode != 0
        assert 'resume' in result.stderr
        assert 'Completed scenarios: none' in result.stderr
    assert list(tmp_path.iterdir()) == []


def test_restart_without_local_receipts(database_url: str, tmp_path: Path) -> None:
    from collections.abc import Iterator
    from contextlib import contextmanager
    import os
    import shutil
    import socket
    import subprocess
    import sys
    import time

    @contextmanager
    def process() -> Iterator[str]:
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            sock.listen()
            url = f'http://127.0.0.1:{sock.getsockname()[1]}'
            server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'analytics.app:create_app',
                '--factory', '--fd', str(sock.fileno()), '--log-level', 'error'], pass_fds=(sock.fileno(),),
                env={**os.environ, 'DATABASE_URL': database_url})
            try:
                deadline = time.monotonic() + 10
                while True:
                    try:
                        if httpx.get(url + '/controls', timeout=0.2).status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    assert server.poll() is None and time.monotonic() < deadline, 'Service failed to start'
                    time.sleep(0.02)
                yield url
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
                    raise

    with process() as url:
        assert httpx.get(url + '/controls').json() == []  # Startup is passive.
        registration = httpx.post(url + '/seeds', json=overview_manifest())
        assert registration.status_code == 200
        assert registration.json()['complete'] is False
        partial = registration.json()
    with process() as url:
        assert httpx.get(url + '/seeds/overview/1').json() == partial
        result = command('haa-demo', 'seed', '--url', url, '--all', '--output', str(tmp_path / 'first'))
        assert result.returncode == 0, result.stderr
        state = httpx.get(url + '/seeds/overview/1').json()
        evidence = httpx.get(url + '/controls/overview-v1-control/data.csv').text
    shutil.rmtree(tmp_path / 'first')
    with process() as url:
        assert httpx.get(url + '/seeds/overview/1').json() == state
        assert httpx.get(url + '/controls/overview-v1-control/data.csv').text == evidence
        for operation in ('verify', 'seed'):
            result = command('haa-demo', operation, '--url', url, '--all', '--output', str(tmp_path / 'second'))
            assert result.returncode == 0, result.stderr
        assert httpx.get(url + '/controls/overview-v1-control/data.csv').text == evidence


@pytest.mark.parametrize('response_status', [200, 503])
def test_truncated_registration_response_can_be_retried(live_service: str, tmp_path: Path, response_status: int) -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    class InterruptedResponse(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            payload = self.rfile.read(int(self.headers['Content-Length']))
            response = httpx.post(live_service + self.path, content=payload,
                                  headers={'Content-Type': 'application/json'})
            assert response.status_code == 200
            self.send_response(response_status)
            self.send_header('Content-Length', str(len(response.content)))
            self.end_headers()
            self.wfile.write(response.content[:10])
            self.close_connection = True

        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), InterruptedResponse) as proxy:
        thread = threading.Thread(target=proxy.serve_forever)
        thread.start()
        try:
            result = command('haa-demo', 'seed', '--url', f'http://127.0.0.1:{proxy.server_port}',
                             '--all', '--output', str(tmp_path))
            assert result.returncode != 0
            assert 'Traceback' not in result.stderr
            assert 'response interrupted' in result.stderr
        finally:
            proxy.shutdown()
            thread.join(timeout=5)
    assert httpx.get(live_service + '/seeds/overview/1').json()['complete'] is False
    result = command('haa-demo', 'seed', '--url', live_service, '--all', '--output', str(tmp_path))
    assert result.returncode == 0, result.stderr
    rows = list(csv.reader(io.StringIO(httpx.get(live_service + '/controls/overview-v1-control/data.csv').text)))
    state = httpx.get(live_service + '/seeds/overview/1')
    assert state.status_code == 200 and state.json()['complete'] is True
    assert sorted(rows[1:]) == sorted([
        [model, 'occupied', variant, '100', '100', str(forward), str(backward)]
        for variant, values in [('before-v1', [('alpha', 1, 3), ('beta', 1, 1), ('gamma', 3, 1)]),
                                ('after-v1', [('alpha', 3, 1), ('beta', 1, 3), ('gamma', 1, 1)])]
        for model, forward, backward in values])


def test_verify_rejects_registered_content_with_different_fingerprint(live_service: str, tmp_path: Path) -> None:
    import json
    manifest = json.loads(json.dumps(overview_manifest()))
    manifest['controls'][0]['models'][0]['description'] = 'Different scenario content'
    registration = httpx.post(live_service + '/seeds', json=manifest)
    assert registration.status_code == 200
    for operation in ('verify', 'seed'):
        result = command('haa-demo', operation, '--url', live_service, '--all', '--output', str(tmp_path))
        assert result.returncode != 0
        assert 'fingerprint' in result.stderr or 'manifest conflict' in result.stderr
    assert httpx.get(live_service + '/seeds/overview/1').json() == registration.json()
    assert httpx.get(live_service + '/controls/overview-v1-control/models').json() == []


def test_complete_catalog_browser(live_service: str, tmp_path: Path) -> None:
    from urllib.parse import parse_qs, urlsplit
    from playwright.sync_api import sync_playwright

    args = ('--url', live_service, '--all', '--output', str(tmp_path))
    result = command('haa-demo', 'seed', *args)
    assert result.returncode == 0, result.stderr
    assert 'cli-only: offline-only, skipped' in result.stdout
    snapshots = {item['id']: httpx.get(live_service + '/controls/' + item['id'] + '/data.csv').text
                 for item in httpx.get(live_service + '/controls').json()}
    for operation in ('verify', 'seed'):
        checked = command('haa-demo', operation, *args)
        assert checked.returncode == 0, checked.stderr
        for identifier, evidence in snapshots.items():
            assert httpx.get(live_service + '/controls/' + identifier + '/data.csv').text == evidence
    expected = {
        'ties-groups-v1-control': [('1', '127, 255, 0')] * 2 + [('3', '255, 127, 0')] * 2,
        'ties-top-v1-control': [('1', '191, 255, 0')] * 3 + [('4', '255, 63, 0')],
        'ties-bottom-v1-control': [('1', '63, 255, 0')] + [('2', '255, 191, 0')] * 3,
        'ties-all-v1-control': [('1', '255, 255, 0')] * 3,
        'ties-singleton-v1-control': [('1', '255, 255, 0')],
        'precision-v1-control': [('1', '127, 255, 0'), ('2', '255, 127, 0')],
    }
    urls = [line for line in result.stdout.splitlines() if line.startswith(live_service)]
    targets = []
    for url in urls:
        query = parse_qs(urlsplit(url).query)
        targets.append((query['control'][0], query.get('mode', ['view'])[0],
                        tuple(query.get('variant', query.get('before', [])) + query.get('after', []))))
    expected_targets = {
        (control + '-v1-control', mode, variants)
        for control in ('overview', 'comparison', 'comparison-disjoint', 'empty')
        for mode, variants in (('view', ('before-v1',)), ('view', ('after-v1',)),
                               ('compare', ('before-v1', 'after-v1')))
    } | {(control + '-v1-control', 'view', ('sample-v1',)) for control in (
        'ties-groups', 'ties-top', 'ties-bottom', 'ties-all', 'ties-singleton',
        'diagnostics', 'precision')}
    assert set(targets) == expected_targets
    assert len(targets) == len(expected_targets)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        for url in [line for line in result.stdout.splitlines() if line.startswith(live_service)]:
            query = parse_qs(urlsplit(url).query)
            control = query['control'][0]
            assert page.goto(url).status == 200  # type: ignore[union-attr]
            assert page.get_by_label('Control', exact=True).input_value() == control
            if 'variant' in query:
                assert page.get_by_label('Evaluation variant').input_value() == query['variant'][0]
            else:
                assert page.get_by_label('Before', exact=True).input_value() == query['before'][0]
                assert page.get_by_label('After', exact=True).input_value() == query['after'][0]
            if control == 'comparison-v1-control':
                if query.get('mode', ['view']) == ['compare']:
                    assert page.get_by_role('table', name='Comparison ranks').locator('tbody tr').all_text_contents() == [
                        'boccupied21↑1', 'aoccupied12↓1']
                    assert 'excluded / occupied / After after-v1: absent' in page.inner_text('main')
                    page.get_by_text('Scores', exact=True).click()
                    assert '-50.000000' in page.inner_text('main')
                    assert '+25.000000' in page.inner_text('main')
                elif query['variant'] == ['before-v1']:
                    assert page.get_by_role('region', name='Ranking grid').locator('.rank').all_text_contents() == ['2', '3', '1']
            if control == 'comparison-disjoint-v1-control' and query.get('mode', ['view']) == ['compare']:
                assert 'No common rankable population' in page.inner_text('main')
            if control in expected:
                ranks = page.get_by_role('region', name='Ranking grid').locator('.rank')
                assert ranks.all_text_contents() == [rank for rank, _ in expected[control]]
                for cell, (_, color) in zip(ranks.all(), expected[control]):
                    assert cell.evaluate('(e) => getComputedStyle(e).backgroundColor') == f'rgb({color})'
            if control == 'empty-v1-control':
                assert 'No observations' in page.inner_text('main') or 'No evidence' in page.inner_text('main')
            if control == 'diagnostics-v1-control':
                grid = page.get_by_role('region', name='Ranking grid')
                assert grid.get_by_role('row').filter(has=page.get_by_role('rowheader', name='absent', exact=True)).get_by_role('cell').all_text_contents() == ['?', '—']
                assert grid.get_by_role('row').filter(has=page.get_by_role('rowheader', name='multiple', exact=True)).get_by_role('cell').all_text_contents() == ['—', '?']
                page.get_by_text('Scores', exact=True).click()
                assert '100.000000' in page.inner_text('main')
                page.get_by_text('Evidence', exact=True).click()
                for reason in ('zero acceptable holding duration', 'zero unacceptable holding duration',
                               'no user-initiated transitions', 'only one transition direction observed'):
                    assert reason in page.inner_text('main')
            if control == 'precision-v1-control':
                page.get_by_text('Scores', exact=True).click()
                assert '50.000000' in page.inner_text('main')
                page.get_by_text('Evidence', exact=True).click()
                assert '9007199254740993' in page.inner_text('main')
        browser.close()


def test_catalog_resume_and_individual_selection(live_service: str, tmp_path: Path) -> None:
    collision = live_service + '/controls/ties-groups-v1-control'
    collision_manifest = {'scenario': 'collision', 'version': 1, 'controls': [{'definition': {'id': 'ties-groups-v1-control'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []}]}
    assert httpx.post(live_service + '/seeds', json=collision_manifest).status_code == 200
    args = ('--url', live_service, '--output', str(tmp_path))
    interrupted = command('haa-demo', 'seed', *args, '--all')
    assert interrupted.returncode == 1
    assert 'Completed scenarios: overview' in interrupted.stderr
    overview = httpx.get(live_service + '/controls/overview-v1-control/data.csv').text
    assert httpx.delete(live_service + '/seeds/collision/1').status_code == 204
    resumed = command('haa-demo', 'seed', *args, '--all')
    assert resumed.returncode == 0, resumed.stderr
    assert httpx.get(live_service + '/controls/overview-v1-control/data.csv').text == overview
    for name in ('ties', 'diagnostics', 'comparison', 'precision', 'empty'):
        for operation in ('seed', 'verify'):
            result = command('haa-demo', operation, *args, '--scenario', name)
            assert result.returncode == 0, result.stderr
            assert f'{name} v1: verified' in result.stdout


def test_manifest_key_replays_through_observation_http(live_service: str) -> None:
    manifest = overview_manifest()
    submission = manifest['controls'][0]['submissions'][0]
    submission['key'] = 'visible !~ interior\tspace café'
    with httpx.Client(base_url=live_service) as client:
        registered = client.post('/seeds', json=manifest)
        assert registered.status_code == 200
        control = registered.json()['manifest']['controls'][0]
        base = '/controls/overview-v1-control'
        for kind in ('models', 'conditions', 'variants'):
            for definition in control[kind]:
                assert client.post(base + '/' + kind, json=definition).status_code == 201
        for _ in range(2):
            assert client.post(base + '/observations', json=submission['payload'],
                               headers={b'Idempotency-Key': submission['key'].encode('latin-1')}).status_code == 204
        assert list(csv.reader(io.StringIO(client.get(base + '/data.csv').text)))[1:] == [
            ['alpha', 'occupied', 'before-v1', '100', '100', '1', '3']]
        assert client.post('/seeds', json=manifest).status_code == 200


def test_definition_failure_preserves_original_error(live_service: str, tmp_path: Path) -> None:
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    class FailedDefinition(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            payload = self.rfile.read(int(self.headers['Content-Length']))
            if self.path.endswith('/models'):
                self.send_response(503)
                self.end_headers()
                self.wfile.write(b'{"detail":"Synthetic definition failure"}')
            else:
                self.forward('POST', payload)

        def do_GET(self) -> None:
            self.forward('GET')

        def forward(self, method: str, payload: bytes | None = None) -> None:
            response = httpx.request(method, live_service + self.path, content=payload,
                                     headers={'Content-Type': 'application/json'})
            self.send_response(response.status_code)
            self.end_headers()
            self.wfile.write(response.content)

        def log_message(self, format: str, *args: object) -> None:
            pass

    with ThreadingHTTPServer(('127.0.0.1', 0), FailedDefinition) as proxy:
        thread = threading.Thread(target=proxy.serve_forever)
        thread.start()
        try:
            result = command('haa-demo', 'seed', '--url', f'http://127.0.0.1:{proxy.server_port}',
                             '--all', '--output', str(tmp_path))
            assert result.returncode != 0
            assert 'HTTP 503: Synthetic definition failure' in result.stderr
            assert 'HTTP 404' not in result.stderr
        finally:
            proxy.shutdown()
            thread.join(timeout=5)
