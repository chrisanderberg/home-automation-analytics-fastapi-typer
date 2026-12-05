import httpx
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from analytics.app import create_app


def configure(client: httpx.Client) -> None:
    assert client.post('/controls', json={'id': 'room', 'description': 'Original'}).status_code == 201
    for kind in ('models', 'conditions', 'variants'):
        assert client.post(f'/controls/room/{kind}', json={'id': 'one', 'description': 'Original'}).status_code == 201


def observe(client: httpx.Client, model: str = 'one', variant: str = 'one') -> int:
    return int(client.post('/controls/room/observations', headers={'Idempotency-Key': model + variant}, json={
        'model': model, 'condition': 'one', 'variant': variant,
        'acceptable_holding_ms': 100, 'unacceptable_holding_ms': 20,
        'acceptable_to_unacceptable_transitions': 3, 'unacceptable_to_acceptable_transitions': 1,
    }).status_code)


PATHS = ['/controls/room', '/controls/room/models/one',
         '/controls/room/conditions/one', '/controls/room/variants/one']


def test_metadata_updates_preserve_evidence(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        configure(client)
        assert observe(client) == 204
        before = client.get('/controls/room/data.csv').text
        for path in PATHS:
            response = client.patch(path, json={'name': 'Renamed'})
            assert response.status_code == 200
            assert response.json() == {'id': path.rsplit('/', 1)[1], 'name': 'Renamed', 'description': 'Original'}
            assert client.get(path).json() == response.json()
            response = client.patch(path, json={'description': None})
            assert response.status_code == 200
            assert response.json()['name'] == 'Renamed'
            assert response.json()['description'] is None
        assert client.get('/controls/room/data.csv').text == before
        assert observe(client) == 204
        assert client.get('/controls/room/data.csv').text == before


def test_metadata_validation_and_unknown_resources(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        configure(client)
        for path in PATHS:
            before = client.get(path).json()
            for field in ('id', 'control_id', 'model', 'variant'):
                assert client.patch(path, json={field: 'changed'}).status_code == 422
            assert client.patch(path, json={'name': 3}).status_code == 422
            assert client.patch(path, json={}).json() == before
            assert client.get(path).json() == before
            assert client.patch(path + '-missing', json={'name': 'Name'}).status_code == 404
        assert client.patch('/controls/missing/models/one', json={'name': 'Name'}).status_code == 404
        assert client.patch('/controls/room/controls/room', json={'name': 'Name'}).status_code == 404


def test_delete_unused_definitions(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        configure(client)
        for kind in ('models', 'conditions', 'variants'):
            path = f'/controls/room/{kind}'
            client.post(path, json={'id': 'spare'})
            response = client.delete(path + '/spare')
            assert response.status_code == 204
            assert response.content == b''
            assert client.get(path + '/spare').status_code == 404
            assert client.get(path + '/one').status_code == 200
            assert client.delete(path + '/spare').status_code == 404
        assert client.delete('/controls/room').status_code == 204
        assert client.get('/controls/room').status_code == 404
        assert client.delete('/controls/room').status_code == 404
        assert client.get('/controls').json() == []
        assert client.post('/controls', json={'id': 'room'}).status_code == 409


def test_protected_deletion_preserves_evidence_and_definitions(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        configure(client)
        client.post('/controls/room/models', json={'id': 'unused'})
        assert observe(client) == 204
        before = client.get('/controls/room/data.csv').text
        for path in PATHS:
            assert client.delete(path).status_code == 409
            assert client.get(path).status_code == 200
            assert client.get('/controls/room/data.csv').text == before
            assert client.get('/controls/room/models/unused').status_code == 200
        assert client.delete('/controls/room/models/unused').status_code == 204
        assert observe(client) == 204
        assert client.get('/controls/room/data.csv').text == before


@pytest.mark.parametrize('confirmed', [False, True])
@pytest.mark.parametrize('path', PATHS)
def test_submission_racing_deletion_preserves_accepted_evidence(database_url: str, path: str, confirmed: bool, request: pytest.FixtureRequest) -> None:
    import os
    import subprocess
    import sys
    if os.environ.get('HAA_MAINTENANCE_RACE_CHILD') != '1':
        result = subprocess.run([sys.executable, '-m', 'pytest', '-q', request.node.nodeid],
                                env={**os.environ, 'HAA_MAINTENANCE_RACE_CHILD': '1'},
                                capture_output=True, text=True, timeout=45)
        assert result.returncode == 0, result.stdout + result.stderr
        return
    with TestClient(create_app(database_url)) as client:
        configure(client)
        preview = None
        if confirmed:
            response = client.post(path + "/deletion-preview")
            assert response.status_code == 200
            preview = response.json()
        barrier = Barrier(2)

        def submit() -> int:
            barrier.wait(timeout=10)
            return observe(client)

        def delete() -> int:
            barrier.wait(timeout=10)
            return int((client.post(path + "/deletion-confirm", json=preview) if confirmed else client.delete(path)).status_code)

        with ThreadPoolExecutor(max_workers=2) as pool:
            submission = pool.submit(submit)
            deletion = pool.submit(delete)
            outcome = (submission.result(timeout=20), deletion.result(timeout=20))
        assert outcome in ((204, 409), (404, 204))
        exported = client.get('/controls/room/data.csv')
        if outcome[0] == 204:
            assert exported.status_code == 200
            assert exported.text.splitlines()[1:] == ['one,one,one,100,20,3,1']
            assert observe(client) == 204
            assert client.get('/controls/room/data.csv').text == exported.text
        elif path == '/controls/room':
            assert exported.status_code == 404
        else:
            assert exported.status_code == 200
            assert len(exported.text.splitlines()) == 1


def test_new_model_and_variant_keep_separate_evidence(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        configure(client)
        assert observe(client) == 204
        client.post('/controls/room/models', json={'id': 'new-model'})
        client.post('/controls/room/variants', json={'id': 'new-variant'})
        assert client.get('/controls/room/data.csv').text.splitlines()[1:] == ['one,one,one,100,20,3,1']
        assert observe(client, model='new-model') == 204
        assert observe(client, variant='new-variant') == 204
        assert client.get('/controls/room/data.csv').text.splitlines()[1:] == [
            'new-model,one,one,100,20,3,1', 'one,one,new-variant,100,20,3,1', 'one,one,one,100,20,3,1']


def test_maintenance_is_control_scoped(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        configure(client)
        client.post('/controls', json={'id': 'other'})
        for kind in ('models', 'conditions', 'variants'):
            client.post(f'/controls/other/{kind}', json={'id': 'one', 'name': 'Other'})
            assert client.patch(f'/controls/room/{kind}/one', json={'name': 'Changed'}).status_code == 200
            assert client.delete(f'/controls/room/{kind}/one').status_code == 204
            assert client.get(f'/controls/other/{kind}/one').json()['name'] == 'Other'
        assert client.delete('/controls/room/unknown/one').status_code == 404
        assert client.delete('/controls/room/controls/other').status_code == 404
        assert client.delete('/controls/missing/models/one').status_code == 404
