from fastapi.testclient import TestClient
from analytics.app import create_app


def test_registration_creates_controls_atomically(database_url: str) -> None:
    manifest = {'scenario': 'example', 'version': 1, 'controls': [
        {'definition': {'id': 'first'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []},
        {'definition': {'id': 'second'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []},
    ]}
    with TestClient(create_app(database_url)) as client:
        assert client.post('/controls', json={'id': 'second'}).status_code == 201
        assert client.post('/seeds', json=manifest).status_code == 409
        assert client.get('/controls/first').status_code == 404
        assert client.get('/seeds/example/1').status_code == 404
        assert client.delete('/controls/second').status_code == 204
        result = client.post('/seeds', json=manifest)
        assert result.status_code == 200, result.text
        assert result.json()['complete'] is True
        assert len(result.json()['fingerprint']) == 64
        assert client.get('/controls/first').status_code == 200
        assert client.get('/controls/second').status_code == 200
        assert client.post('/seeds', json=manifest).json() == result.json()
    with TestClient(create_app(database_url)) as client:
        assert client.get('/seeds/example/1').json() == result.json()


def test_partial_state_requires_manifest_submissions(database_url: str) -> None:
    observation = dict(model='model', condition='day', variant='baseline', acceptable_holding_ms=100,
                       unacceptable_holding_ms=100, acceptable_to_unacceptable_transitions=1,
                       unacceptable_to_acceptable_transitions=3)
    manifest = {'scenario': 'partial', 'version': 1, 'controls': [{
        'definition': {'id': 'room'}, 'models': [{'id': 'model'}], 'conditions': [{'id': 'day'}],
        'variants': [{'id': 'baseline'}], 'submissions': [{'key': 'partial-v1-one', 'payload': observation}],
    }]}
    with TestClient(create_app(database_url)) as client:
        result = client.post('/seeds', json=manifest)
        assert result.status_code == 200
        assert result.json()['complete'] is False
        for kind, identifier in [('models', 'model'), ('conditions', 'day'), ('variants', 'baseline')]:
            assert client.post(f'/controls/room/{kind}', json={'id': identifier}).status_code == 201
        assert client.get('/seeds/partial/1').json()['complete'] is False
        assert client.post('/controls/room/observations', json=observation,
                           headers={'Idempotency-Key': 'wrong-history'}).status_code == 204
        # Matching final totals do not prove that the intended submission was recorded.
        conflict = client.get('/seeds/partial/1')
        assert conflict.status_code == 409
        assert 'submission' in conflict.text
        assert client.post('/seeds', json=manifest).status_code == 409


def test_reject_inconsistent_manifest_before_creating_controls(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        base = {'scenario': 'invalid', 'version': 1, 'controls': [{
            'definition': {'id': 'room'}, 'models': [], 'conditions': [], 'variants': [],
            'submissions': [{'key': 'one', 'payload': dict(model='missing', condition='day', variant='a',
                acceptable_holding_ms=1, unacceptable_holding_ms=1,
                acceptable_to_unacceptable_transitions=1, unacceptable_to_acceptable_transitions=1)}]}]}
        assert client.post('/seeds', json=base).status_code == 422
        assert client.get('/controls').json() == []


def test_concurrent_registrations_cannot_share_controls(database_url: str) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    barrier = Barrier(2)
    def register(scenario: str) -> int:
        with TestClient(create_app(database_url)) as client:
            barrier.wait()
            response = client.post('/seeds', json={'scenario': scenario, 'version': 1, 'controls': [{
                'definition': {'id': 'shared'}, 'models': [], 'conditions': [], 'variants': [],
                'submissions': []}]})
            return int(response.status_code)
    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(register, ['first', 'second'])) == [200, 409]
    with TestClient(create_app(database_url)) as client:
        assert sorted(client.get(f'/seeds/{scenario}/1').status_code for scenario in ('first', 'second')) == [200, 404]
        assert len(client.get('/controls').json()) == 1


def test_schema_upgrade_preserves_existing_controls(database_url: str) -> None:
    from alembic import command
    from alembic.config import Config
    config = Config('alembic.ini')
    config.attributes['database_url'] = database_url
    command.downgrade(config, '0002')
    with TestClient(create_app(database_url)) as client:
        assert client.post('/controls', json={'id': 'existing'}).status_code == 201
        before = client.get('/controls').json()
    command.upgrade(config, 'head')
    with TestClient(create_app(database_url)) as client:
        assert client.get('/controls').json() == before
        assert client.post('/seeds', json={'scenario': 'new', 'version': 1, 'controls': [{
            'definition': {'id': 'new-control'}, 'models': [], 'conditions': [], 'variants': [],
            'submissions': []}]}).status_code == 200
