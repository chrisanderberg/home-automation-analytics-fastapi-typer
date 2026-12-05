from typing import Any

from fastapi.testclient import TestClient
from analytics.app import create_app


def test_registration_creates_controls_atomically(database_url: str) -> None:
    manifest: dict[str, Any] = {'scenario': 'example', 'version': 1, 'controls': [
        {'definition': {'id': 'first'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []},
        {'definition': {'id': 'second'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []},
    ]}
    with TestClient(create_app(database_url)) as client:
        assert client.post('/controls', json={'id': 'second'}).status_code == 201
        assert client.post('/seeds', json=manifest).status_code == 409
        assert client.get('/controls/first').status_code == 404
        assert client.get('/seeds/example/1').status_code == 404
        assert client.delete('/controls/second').status_code == 204
        assert client.post('/seeds', json=manifest).status_code == 409
        manifest['controls'][1]['definition']['id'] = 'fresh'
        result = client.post('/seeds', json=manifest)
        assert result.status_code == 200, result.text
        assert result.json()['complete'] is True
        assert len(result.json()['fingerprint']) == 64
        assert client.get('/controls/first').status_code == 200
        assert client.get('/controls/fresh').status_code == 200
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
    barrier = Barrier(2, timeout=10)
    def register(scenario: str) -> int:
        with TestClient(create_app(database_url)) as client:
            barrier.wait()
            response = client.post('/seeds', json={'scenario': scenario, 'version': 1, 'controls': [{
                'definition': {'id': 'shared'}, 'models': [], 'conditions': [], 'variants': [],
                'submissions': []}]})
            return int(response.status_code)
    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = dict(zip(('first', 'second'), executor.map(register, ['first', 'second']), strict=True))
        assert sorted(outcomes.values()) == [200, 409]
    with TestClient(create_app(database_url)) as client:
        for scenario, status in outcomes.items():
            assert client.get(f'/seeds/{scenario}/1').status_code == (200 if status == 200 else 404)
        assert len(client.get('/controls').json()) == 1


def test_schema_upgrade_preserves_existing_controls(database_url: str) -> None:
    from alembic import command
    from alembic.config import Config
    config = Config('alembic.ini')
    config.attributes['database_url'] = database_url
    with TestClient(create_app(database_url)) as client:
        assert client.post('/controls', json={'id': 'existing'}).status_code == 201
        before = client.get('/controls').json()
    command.downgrade(config, '0002')
    command.upgrade(config, 'head')
    with TestClient(create_app(database_url)) as client:
        assert client.get('/controls').json() == before
        assert client.post('/seeds', json={'scenario': 'new', 'version': 1, 'controls': [{
            'definition': {'id': 'new-control'}, 'models': [], 'conditions': [], 'variants': [],
            'submissions': []}]}).status_code == 200


def test_manifest_rejects_nul_text(database_url: str) -> None:
    with TestClient(create_app(database_url), raise_server_exceptions=False) as client:
        for field in ('name', 'description'):
            manifest = {'scenario': 'invalid', 'version': 1, 'controls': [{
                'definition': {'id': 'room', field: 'bad\x00text'}, 'models': [],
                'conditions': [], 'variants': [], 'submissions': []}]}
            assert client.post('/seeds', json=manifest).status_code == 422
            assert client.get('/controls').json() == []


def test_manifest_keys_must_be_transportable(database_url: str) -> None:
    from test_demo_service import overview_manifest
    with TestClient(create_app(database_url), raise_server_exceptions=False) as client:
        for key in ('bad\x00key', 'bad\nkey', 'bad\rkey', 'bad\x7fkey', 'bad\x01key', ' key', 'key ', '☃'):
            manifest = overview_manifest()
            manifest['controls'][0]['submissions'][0]['key'] = key
            assert client.post('/seeds', json=manifest).status_code == 422, repr(key)
            assert client.get('/controls').json() == []


def test_registration_response_survives_cleanup_and_replacement(database_url: str) -> None:
    from concurrent.futures import ThreadPoolExecutor

    def manifest(name: str) -> dict[str, Any]:
        return {'scenario': 'race', 'version': 1, 'controls': [{
            'definition': {'id': 'room', 'name': name, 'description': None},
            'models': [], 'conditions': [], 'variants': [], 'submissions': []}]}

    import asyncio
    from threading import Event
    from collections.abc import Awaitable, Callable
    from starlette.requests import Request
    from starlette.responses import Response

    # The endpoint builds its response inside the transaction, before commit.
    # This public-boundary test checks immutable delivery across replacement;
    # it intentionally does not inject hooks into psycopg transaction internals.
    committed, release = Event(), Event()
    app = create_app(database_url)

    @app.middleware('http')
    async def hold_response(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        response = await call_next(request)
        committed.set()
        assert await asyncio.to_thread(release.wait, 10)
        return response

    with TestClient(app) as registering, TestClient(create_app(database_url)) as replacing:
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(registering.post, '/seeds', json=manifest('accepted'))
            try:
                assert committed.wait(timeout=10)
                assert replacing.delete('/seeds/race/1').status_code == 204
                assert replacing.post('/seeds', json=manifest('replacement')).status_code == 200
            finally:
                release.set()
            response = future.result(timeout=10)
            assert response.status_code == 200
            assert response.json()['manifest'] == manifest('accepted')
            assert response.json()['complete'] is True
            assert replacing.get('/seeds/race/1').json()['manifest'] == manifest('replacement')
