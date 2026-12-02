from fastapi.testclient import TestClient
from analytics.app import create_app


def test_confirmation_and_reservations(database_url):
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'room'})
        path = '/controls/room'
        preview = client.post(path + '/deletion-preview')
        assert preview.status_code == 200
        client.post(path + '/models', json={'id': 'one'})
        assert client.post(path + '/deletion-confirm', json=preview.json()).status_code == 409
        assert client.get(path).status_code == 200
        preview = client.post(path + '/deletion-preview').json()
        assert preview['children']['models'] == 1
        assert client.post(path + '/deletion-confirm', json=preview).status_code == 204
    with TestClient(create_app(database_url)) as client:
        response = client.post('/controls', json={'id': 'room'})
        assert response.status_code == 409
        assert 'reserved' in response.text


def test_scopes_and_evidence_invalidate_confirmation(database_url):
    from test_maintenance import configure, observe, PATHS
    with TestClient(create_app(database_url)) as client:
        configure(client)
        previews = {path: client.post(path + '/deletion-preview').json() for path in PATHS}
        assert observe(client) == 204
        before = client.get('/controls/room/data.csv').text
        for path in PATHS:
            assert client.post(path + '/deletion-confirm', json=previews[path]).status_code == 409
            assert client.delete(path).status_code == 409
            assert client.get(path).status_code == 200
        assert client.get('/controls/room/data.csv').text == before
        for kind in ('models', 'conditions', 'variants'):
            collection = '/controls/room/' + kind
            assert client.post(collection, json={'id': 'spare'}).status_code == 201
            preview = client.post(collection + '/spare/deletion-preview').json()
            assert client.post(collection + '/spare/deletion-confirm', json=preview).status_code == 204
            assert client.post(collection, json={'id': 'spare'}).status_code == 409
        client.post('/controls', json={'id': 'other'})
        assert client.post('/controls/other/models', json={'id': 'spare'}).status_code == 201


def test_seed_cannot_reclaim_deleted_control(database_url):
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'retired'})
        client.delete('/controls/retired')
        manifest = {'scenario': 'example', 'version': 1, 'controls': [{
            'definition': {'id': 'retired'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []}]}
        assert client.post('/seeds', json=manifest).status_code == 409
        assert client.get('/seeds/example/1').status_code == 404


def test_upgrade_preserves_evidence_retry_and_seed_ownership(database_url):
    from alembic import command
    from alembic.config import Config
    from test_maintenance import configure, observe
    config = Config('alembic.ini')
    config.attributes['database_url'] = database_url
    with TestClient(create_app(database_url)) as client:
        configure(client)
        assert observe(client) == 204
        manifest = {'scenario': 'example', 'version': 1, 'controls': [{
            'definition': {'id': 'seeded'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []}]}
        assert client.post('/seeds', json=manifest).status_code == 200
        before = client.get('/controls/room/data.csv').text
        command.downgrade(config, '0003')
        command.upgrade(config, 'head')
        assert client.get('/controls/room/models/one').status_code == 200
        assert observe(client) == 204
        assert client.get('/controls/room/data.csv').text == before
        assert client.delete('/controls/seeded').status_code == 409
        assert client.post('/controls/seeded/deletion-preview').status_code == 409
        assert client.delete('/seeds/example/1').status_code == 204
        assert client.post('/seeds', json=manifest).status_code == 200
