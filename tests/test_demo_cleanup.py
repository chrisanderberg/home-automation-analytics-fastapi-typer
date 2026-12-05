from pathlib import Path

import httpx
import pytest
from test_demo import command
from test_demo_service import overview_manifest
from test_web_report import live_service


def test_clean_partial_registration(live_service: str) -> None:
    assert httpx.post(live_service + '/seeds', json=overview_manifest()).status_code == 200
    assert httpx.delete(live_service + '/seeds/overview/1').status_code == 204
    assert httpx.get(live_service + '/seeds/overview/1').status_code == 404
    assert httpx.get(live_service + '/controls/overview-v1-control').status_code == 404


def test_installed_clean_and_reseed(live_service: str, tmp_path: Path) -> None:
    import shutil
    args = ('--url', live_service, '--scenario', 'overview')
    assert httpx.post(live_service + '/controls', json={'id': 'overview-unowned', 'description': 'keep'}).status_code == 201
    assert command('haa-demo', 'seed', *args, '--output', str(tmp_path / 'artifacts')).returncode == 0
    shutil.rmtree(tmp_path / 'artifacts')
    result = command('haa-demo', 'clean', *args)
    assert result.returncode == 0, result.stderr
    assert 'overview v1: cleaned' in result.stdout
    assert httpx.get(live_service + '/controls/overview-v1-control').status_code == 404
    assert httpx.get(live_service + '/controls/overview-unowned').json()['description'] == 'keep'
    assert command('haa-demo', 'clean', *args).returncode != 0
    assert command('haa-demo', 'seed', *args, '--output', str(tmp_path)).returncode == 0
    assert '100,100,1,3' in httpx.get(live_service + '/controls/overview-v1-control/data.csv').text


def test_clean_refuses_changes_and_unowned_controls(live_service: str, tmp_path: Path) -> None:
    args = ('--url', live_service, '--scenario', 'overview')
    base = live_service + '/controls/overview-v1-control'
    assert command('haa-demo', 'seed', *args, '--output', str(tmp_path)).returncode == 0
    evidence = httpx.get(base + '/data.csv').text
    assert httpx.patch(base + '/models/alpha', json={'description': 'outside edit'}).status_code == 200
    assert command('haa-demo', 'clean', *args).returncode != 0
    assert httpx.get(base + '/data.csv').text == evidence
    assert httpx.get(base + '/models/alpha').json()['description'] == 'outside edit'
    assert httpx.patch(base + '/models/alpha', json={'description': 'First strategy'}).status_code == 200
    state = httpx.get(live_service + '/seeds/overview/1').json()
    payload = state['manifest']['controls'][0]['submissions'][0]['payload']
    assert httpx.post(base + '/observations', json=payload, headers={'Idempotency-Key': 'outside'}).status_code == 204
    changed = httpx.get(base + '/data.csv').text
    assert httpx.delete(live_service + '/seeds/overview/1').status_code == 409
    assert httpx.get(base + '/data.csv').text == changed
    assert httpx.delete(base).status_code == 409


@pytest.mark.parametrize('kind', ['metadata', 'definition', 'observation', 'replay'])
def test_cleanup_races_with_public_writes(live_service: str, tmp_path: Path, kind: str) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    base = live_service + '/controls/overview-v1-control'
    for attempt in range(5):
        assert command('haa-demo', 'seed', '--url', live_service, '--scenario', 'overview',
                       '--output', str(tmp_path)).returncode == 0
        state = httpx.get(live_service + '/seeds/overview/1').json()
        submission = state['manifest']['controls'][0]['submissions'][0]
        barrier = Barrier(2, timeout=10)

        def write() -> int:
            barrier.wait()
            if kind == 'metadata':
                return httpx.patch(base + '/models/alpha', json={'description': 'outside'}).status_code
            if kind == 'definition':
                return httpx.post(base + '/models', json={'id': f'outside-{attempt}'}).status_code
            return httpx.post(base + '/observations', json=submission['payload'],
                headers={'Idempotency-Key': submission['key'] if kind == 'replay' else 'outside'}).status_code

        def clean() -> int:
            barrier.wait()
            return httpx.delete(live_service + '/seeds/overview/1').status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            writing = pool.submit(write)
            cleaning = pool.submit(clean)
            written, cleaned = writing.result(), cleaning.result()
        if cleaned == 204:
            assert written in ((204, 404) if kind == 'replay' else (404,))
            assert httpx.get(base).status_code == 404
            assert httpx.get(live_service + '/seeds/overview/1').status_code == 404
        else:
            assert cleaned == 409 and written in (200, 201, 204)
            assert httpx.get(base).status_code == 200
            if kind == 'observation':
                assert '200,200,2,6' in httpx.get(base + '/data.csv').text
                registration = httpx.get(live_service + '/seeds/overview/1')
                # GET validates retained ownership against the now-altered evidence.
                # A removed registration would return 404, not this conflict.
                assert registration.status_code == 409
                # Outside evidence is intentionally not removable; use the next test database.
                return
            if kind == 'metadata':
                assert httpx.get(base + '/models/alpha').json()['description'] == 'outside'
                assert httpx.patch(base + '/models/alpha', json={'description': 'First strategy'}).status_code == 200
            else:
                assert httpx.get(base + f'/models/outside-{attempt}').status_code == 200
                assert httpx.delete(base + f'/models/outside-{attempt}').status_code == 204
            assert httpx.delete(live_service + '/seeds/overview/1').status_code == 204


def test_clean_partial_evidence_preserves_other_control(live_service: str) -> None:
    state = httpx.post(live_service + '/seeds', json=overview_manifest()).json()
    control = state['manifest']['controls'][0]
    assert httpx.post(live_service + '/controls', json={'id': 'unrelated'}).status_code == 201
    for identifier in ('overview-v1-control', 'unrelated'):
        base = live_service + '/controls/' + identifier
        for kind in ('models', 'conditions', 'variants'):
            assert httpx.post(base + '/' + kind, json=control[kind][0]).status_code == 201
        submission = control['submissions'][0]
        assert httpx.post(base + '/observations', json=submission['payload'],
                          headers={'Idempotency-Key': submission['key']}).status_code == 204
    unrelated = httpx.get(live_service + '/controls/unrelated/data.csv').text
    assert '100,100,1,3' in unrelated
    assert httpx.delete(live_service + '/seeds/overview/1').status_code == 204
    assert httpx.get(live_service + '/seeds/overview/1').status_code == 404
    assert httpx.get(live_service + '/controls/overview-v1-control').status_code == 404
    assert httpx.get(live_service + '/controls/unrelated/data.csv').text == unrelated
    assert httpx.get(live_service + '/controls/unrelated/models/alpha').status_code == 200
    assert httpx.delete(live_service + '/controls/unrelated').status_code == 409


def test_clean_selection_errors() -> None:
    for selection in ([], ['--scenario', 'missing'], ['--scenario', 'overview', '--all'], ['--all', '--force']):
        result = command('haa-demo', 'clean', '--url', 'http://127.0.0.1:1', *selection)
        assert result.returncode != 0
        expected = 'No such option' if '--force' in selection else 'Unknown scenario' if 'missing' in selection else 'Select exactly one'
        assert expected in result.stderr
    result = command('haa-demo', 'clean', '--url', 'http://127.0.0.1:1', '--all')
    assert result.returncode != 0
    assert 'Completed scenarios: none' in result.stderr


def test_catalog_cleanup_and_offline_exceptions(live_service: str, tmp_path: Path) -> None:
    rejected = command('haa-demo', 'clean', '--url', 'http://127.0.0.1:1', '--scenario', 'cli-only')
    assert rejected.returncode == 1
    assert 'offline-only' in rejected.stderr
    assert httpx.post(live_service + '/controls', json={'id': 'unrelated'}).status_code == 201
    result = command('haa-demo', 'seed', '--url', live_service, '--all', '--output', str(tmp_path))
    assert result.returncode == 0, result.stderr
    result = command('haa-demo', 'clean', '--url', live_service, '--all')
    assert result.returncode == 0, result.stderr
    assert 'cli-only: offline-only, skipped' in result.stdout
    for name in ('overview', 'ties', 'diagnostics', 'comparison', 'precision', 'empty'):
        assert f'{name} v1: cleaned' in result.stdout
        assert httpx.get(f'{live_service}/seeds/{name}/1').status_code == 404
    assert [item['id'] for item in httpx.get(live_service + '/controls').json()] == ['unrelated']


def test_empty_seed_intended_definitions_cannot_be_deleted(live_service: str, tmp_path: Path) -> None:
    args = ('--url', live_service, '--scenario', 'empty')
    assert command('haa-demo', 'seed', *args, '--output', str(tmp_path)).returncode == 0
    state = httpx.get(live_service + '/seeds/empty/1').json()
    assert state['complete'] is True
    base = live_service + '/controls/empty-v1-control'
    for kind in ('models', 'conditions', 'variants'):
        identifier = state['manifest']['controls'][0][kind][0]['id']
        response = httpx.delete(f'{base}/{kind}/{identifier}')
        assert response.status_code == 409, response.text
        assert httpx.get(f'{base}/{kind}/{identifier}').status_code == 200
    assert httpx.get(live_service + '/seeds/empty/1').json()['complete'] is True
    assert command('haa-demo', 'seed', *args, '--output', str(tmp_path)).returncode == 0
    assert command('haa-demo', 'clean', *args).returncode == 0


def test_intended_definition_delete_races_with_cleanup(live_service: str, tmp_path: Path) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    for _ in range(5):
        assert command('haa-demo', 'seed', '--url', live_service, '--scenario', 'empty',
                       '--output', str(tmp_path)).returncode == 0
        barrier = Barrier(2, timeout=10)

        def remove(path: str) -> int:
            barrier.wait()
            return httpx.delete(live_service + path).status_code

        with ThreadPoolExecutor(max_workers=2) as pool:
            ordinary = pool.submit(remove, '/controls/empty-v1-control/models/a')
            cleanup = pool.submit(remove, '/seeds/empty/1')
            assert ordinary.result() in (409, 404)
            assert cleanup.result() == 204
        assert httpx.get(live_service + '/seeds/empty/1').status_code == 404
        assert httpx.get(live_service + '/controls/empty-v1-control').status_code == 404
