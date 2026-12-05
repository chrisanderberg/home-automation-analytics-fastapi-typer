from fastapi.testclient import TestClient
from analytics.app import create_app


def test_control_definitions(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        assert client.get('/controls').json() == []
        for identifier in ('living-room', 'bedroom'):
            definition = {'id': identifier, 'name': 'Room', 'description': 'Temperature'}
            response = client.post('/controls', json=definition)
            assert response.status_code == 201
            assert response.json() == definition
            assert client.get(f'/controls/{identifier}').json() == definition
            assert client.post('/controls', json=definition).status_code == 409
        assert [item['id'] for item in client.get('/controls').json()] == ['bedroom', 'living-room']
        assert client.get('/controls/missing').status_code == 404


def test_control_children(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        for control in ('living-room', 'bedroom'):
            client.post('/controls', json={'id': control})
            for kind in ('models', 'conditions', 'variants'):
                path = f'/controls/{control}/{kind}'
                assert client.get(path).json() == []
                definition = {'id': 'shared', 'name': kind, 'description': 'User definition'}
                response = client.post(path, json=definition)
                assert response.status_code == 201
                assert response.json() == definition
                assert client.get(path).json() == [definition]
                assert client.get(path + '/shared').json() == definition
                assert client.post(path, json=definition).status_code == 409
                assert client.get(path + '/missing').status_code == 404
        for kind in ('models', 'conditions', 'variants'):
            path = f'/controls/missing/{kind}'
            assert client.get(path).status_code == 404
            assert client.get(path + '/shared').status_code == 404
            assert client.post(path, json={'id': 'shared'}).status_code == 404


def test_empty_export(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'room'})
        response = client.get('/controls/room/data.csv')
        assert response.status_code == 200
        assert response.headers['content-type'].startswith('text/csv')
        assert response.text == ('model,condition,variant,acceptable_holding_ms,'
                                 'unacceptable_holding_ms,acceptable_to_unacceptable_transitions,'
                                 'unacceptable_to_acceptable_transitions\r\n')
        assert client.get('/controls/missing/data.csv').status_code == 404


def test_invalid_definitions(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'room'})
        for path in ('/controls', '/controls/room/models', '/controls/room/conditions', '/controls/room/variants'):
            for payload in ({}, {'id': ''}, {'id': ' '}, {'id': 'bad/id'}, {'id': 42},
                            {'id': 'ok', 'name': 42}, {'id': 'ok', 'control_id': 'other'}):
                assert client.post(path, json=payload).status_code == 422
            response = client.post(path, json={'id': 'minimal'})
            assert response.status_code == 201
            assert response.json() == {'id': 'minimal', 'name': None, 'description': None}


def test_definitions_survive_restart(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'room'})
        for kind in ('models', 'conditions', 'variants'):
            assert client.post('/controls/room/' + kind, json={'id': kind + '-only'}).status_code == 201
    with TestClient(create_app(database_url)) as client:
        for kind in ('models', 'conditions', 'variants'):
            assert client.get('/controls/room/' + kind).json() == [{
                'id': kind + '-only', 'name': None, 'description': None}]
            item = client.get('/controls/room/' + kind + '/' + kind + '-only')
            assert item.status_code == 200
            assert item.json() == {'id': kind + '-only', 'name': None, 'description': None}


def test_unknown_collection(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'room'})
        assert client.get('/controls/room/unknown').status_code == 404
        assert client.get('/controls/room/unknown/example').status_code == 404
        assert client.post('/controls/room/unknown', json={'id': 'example'}).status_code == 404


def test_openapi_exposes_explicit_definition_collections(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        response = client.get('/openapi.json')
        assert response.status_code == 200
        paths = response.json()['paths']
        assert all('{kind}' not in path for path in paths)
        operations = []
        for collection, singular in [('models', 'model'), ('conditions', 'condition'), ('variants', 'variant')]:
            prefix = '/controls/{control}/' + collection
            for suffix, methods in [('', ['get', 'post']), ('/{identifier}', ['get', 'patch', 'delete'])]:
                for method in methods:
                    operation = paths[prefix + suffix][method]
                    assert operation['tags'] == [collection]
                    assert singular in operation['operationId']
                    assert all(parameter['name'] != 'kind' for parameter in operation.get('parameters', []))
                    operations.append(operation['operationId'])
        assert len(set(operations)) == 15
