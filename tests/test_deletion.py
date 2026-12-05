import pytest

from fastapi.testclient import TestClient
from analytics.app import create_app


def test_confirmation_and_reservations(database_url: str) -> None:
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


def test_scopes_and_evidence_invalidate_confirmation(database_url: str) -> None:
    from test_maintenance import configure, observe, PATHS
    with TestClient(create_app(database_url)) as client:
        configure(client)
        previews = {}
        for path in PATHS:
            response = client.post(path + '/deletion-preview')
            assert response.status_code == 200
            previews[path] = response.json()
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
            response = client.post(collection + '/spare/deletion-preview')
            assert response.status_code == 200
            preview = response.json()
            assert client.post(collection + '/spare/deletion-confirm', json=preview).status_code == 204
            assert client.get(collection + '/spare').status_code == 404
            assert client.post(collection, json={'id': 'spare'}).status_code == 409
        client.post('/controls', json={'id': 'other'})
        assert client.post('/controls/other/models', json={'id': 'spare'}).status_code == 201


def test_seed_cannot_reclaim_deleted_control(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        client.post('/controls', json={'id': 'retired'})
        assert client.delete('/controls/retired').status_code == 204
        manifest = {'scenario': 'example', 'version': 1, 'controls': [{
            'definition': {'id': 'retired'}, 'models': [], 'conditions': [], 'variants': [], 'submissions': []}]}
        response = client.post('/seeds', json=manifest)
        assert response.status_code == 409
        assert 'permanently reserved' in response.text
        assert client.get('/seeds/example/1').status_code == 404


def test_upgrade_preserves_evidence_retry_and_seed_ownership(database_url: str) -> None:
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
        assert client.get('/controls/room/data.csv').text == before
        assert client.get('/controls/room/models/one').status_code == 200
        assert observe(client) == 204
        assert client.get('/controls/room/data.csv').text == before
        assert client.delete('/controls/seeded').status_code == 409
        assert client.post('/controls/seeded/deletion-preview').status_code == 409
        assert client.delete('/seeds/example/1').status_code == 204
        assert client.post('/seeds', json=manifest).status_code == 200


def test_explicit_evidence_deletion(database_url: str) -> None:
    from test_maintenance import configure, observe
    with TestClient(create_app(database_url)) as client:
        configure(client)
        assert observe(client) == 204
        path = '/controls/room/models/one'
        response = client.post(path + '/deletion-preview')
        assert response.status_code == 200
        preview = response.json()
        assert preview['evidence_records'] == 1
        assert client.delete(path).status_code == 409
        assert client.post(path + '/deletion-confirm', json=preview).status_code == 204
        assert observe(client) == 404
        assert client.post('/controls/room/models', json={'id': 'one'}).status_code == 409


@pytest.mark.parametrize('kind', ['controls', 'models', 'conditions', 'variants'])
def test_evidence_scope_counters_retries_and_restart(database_url: str, kind: str) -> None:
    from test_maintenance import configure
    with TestClient(create_app(database_url)) as client:
        configure(client)
        for collection in ('models', 'conditions', 'variants'):
            client.post('/controls/room/' + collection, json={'id': 'two'})
        payloads = []
        for model in ('one', 'two'):
            for condition in ('one', 'two'):
                for variant in ('one', 'two'):
                    payload = dict(model=model, condition=condition, variant=variant,
                                   acceptable_holding_ms=100, unacceptable_holding_ms=20,
                                   acceptable_to_unacceptable_transitions=3,
                                   unacceptable_to_acceptable_transitions=1)
                    key = model + condition + variant
                    assert client.post('/controls/room/observations', json=payload,
                                       headers={'Idempotency-Key': key}).status_code == 204
                    payloads.append((key, payload))
        path = '/controls/room' + ('' if kind == 'controls' else '/' + kind + '/one')
        preview = client.post(path + '/deletion-preview').json()
        assert preview['evidence_records'] == (8 if kind == 'controls' else 4)
        assert client.post('/controls/room/observations', json=payloads[0][1],
                           headers={'Idempotency-Key': 'counter-change'}).status_code == 204
        before = client.get('/controls/room/data.csv').text
        assert client.post(path + '/deletion-confirm', json=preview).status_code == 409
        assert client.get('/controls/room/data.csv').text == before
        assert client.get(path).status_code == 200
        preview = client.post(path + '/deletion-preview').json()
        assert preview['evidence_records'] == (8 if kind == 'controls' else 4)
        assert client.delete(path).status_code == 409
        assert client.post(path + '/deletion-confirm', json=preview).status_code == 204
    with TestClient(create_app(database_url)) as client:
        before_replay = client.get('/controls/room/data.csv').text if kind != 'controls' else None
        field = {'models': 'model', 'conditions': 'condition', 'variants': 'variant'}.get(kind)
        if field is not None:
            column = {'model': 0, 'condition': 1, 'variant': 2}[field]
            expected = [before.splitlines()[0]] + [line for line in before.splitlines()[1:]
                                                   if line.split(',')[column] != 'one']
            assert before_replay is not None and before_replay.splitlines() == expected
        for key, payload in payloads:
            removed = kind == 'controls' or (field is not None and payload[field] == 'one')
            assert client.post('/controls/room/observations', json=payload,
                               headers={'Idempotency-Key': key}).status_code == (404 if removed else 204)
            if not removed:
                assert client.post('/controls/room/observations',
                                   json={**payload, 'acceptable_holding_ms': 101},
                                   headers={'Idempotency-Key': key}).status_code == 204
        if kind != 'controls':
            assert client.get('/controls/room/data.csv').text == before_replay
            assert len(before_replay.splitlines()) == 5
        collection = '/controls' if kind == 'controls' else '/controls/room/' + kind
        assert client.post(collection, json={'id': 'room' if kind == 'controls' else 'one'}).status_code == 409


@pytest.mark.parametrize('kind', ['controls', 'models', 'conditions', 'variants'])
def test_counter_submission_racing_confirm(database_url: str, kind: str) -> None:
    import os
    import subprocess
    import sys
    if os.environ.get('HAA_DELETION_RACE_CHILD') != '1':
        result = subprocess.run([sys.executable, '-m', 'pytest', '-q',
                                 f'{__file__}::test_counter_submission_racing_confirm[{kind}]'],
                                env={**os.environ, 'HAA_DELETION_RACE_CHILD': '1'},
                                capture_output=True, text=True, timeout=45)
        assert result.returncode == 0, result.stdout + result.stderr
        return
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from psycopg.conninfo import make_conninfo
    from test_maintenance import configure, observe
    bounded_url = make_conninfo(database_url, options='-c statement_timeout=10000 -c lock_timeout=5000')
    with TestClient(create_app(bounded_url)) as client:
        configure(client)
        assert observe(client) == 204
        path = '/controls/room' + ('' if kind == 'controls' else '/' + kind + '/one')
        preview = client.post(path + '/deletion-preview').json()
        assert preview['evidence_records'] == 1
        barrier = Barrier(2)

        def submit() -> int:
            barrier.wait(timeout=10)
            return int(client.post('/controls/room/observations', headers={'Idempotency-Key': 'new'}, json={
                'model': 'one', 'condition': 'one', 'variant': 'one',
                'acceptable_holding_ms': 1, 'unacceptable_holding_ms': 0,
                'acceptable_to_unacceptable_transitions': 0,
                'unacceptable_to_acceptable_transitions': 0}).status_code)

        def delete() -> int:
            barrier.wait(timeout=10)
            return int(client.post(path + '/deletion-confirm', json=preview).status_code)

        with ThreadPoolExecutor(max_workers=2) as pool:
            submission, deletion = pool.submit(submit), pool.submit(delete)
            outcome = submission.result(timeout=20), deletion.result(timeout=20)
        assert outcome in ((204, 409), (404, 204))
        if outcome == (204, 409):
            assert client.get('/controls/room/data.csv').text.splitlines()[1:] == ['one,one,one,101,20,3,1']
            assert observe(client) == 204
        else:
            assert client.get(path).status_code == 404
            assert observe(client) == 404


def test_explicit_confirmation_cannot_bypass_seed_ownership(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        manifest = {'scenario': 'example', 'version': 1, 'controls': [{
            'definition': {'id': 'seeded'},
            'models': [{'id': 'one'}], 'conditions': [{'id': 'one'}],
            'variants': [{'id': 'one'}], 'submissions': []}]}
        assert client.post('/seeds', json=manifest).status_code == 200
        for kind in ('models', 'conditions', 'variants'):
            assert client.post('/controls/seeded/' + kind, json={'id': 'one'}).status_code == 201
        for suffix in ('', '/models/one', '/conditions/one', '/variants/one'):
            path = '/controls/seeded' + suffix
            assert client.post(path + '/deletion-preview').status_code == 409
            response = client.post(path + '/deletion-confirm', json={})
            assert response.status_code == 409
            assert 'verified scenario cleanup' in response.text
            assert client.get(path).status_code == 200
        assert client.delete('/seeds/example/1').status_code == 204
        assert client.post('/seeds', json=manifest).status_code == 200


def test_duplicate_retry_does_not_invalidate_control_preview(database_url: str) -> None:
    from test_maintenance import configure, observe
    with TestClient(create_app(database_url)) as client:
        configure(client)
        assert observe(client) == 204
        response = client.post('/controls/room/deletion-preview')
        assert response.status_code == 200
        assert observe(client) == 204
        preview = response.json()
        assert client.post('/controls/room/deletion-confirm', json=preview).status_code == 204


@pytest.mark.parametrize('kind', ['models', 'conditions', 'variants'])
def test_preview_cannot_cross_control_scope(database_url: str, kind: str) -> None:
    with TestClient(create_app(database_url)) as client:
        for control in ('first', 'second'):
            assert client.post('/controls', json={'id': control}).status_code == 201
            assert client.post(f'/controls/{control}/{kind}', json={'id': 'same'}).status_code == 201
        response = client.post(f'/controls/first/{kind}/same/deletion-preview')
        assert response.status_code == 200
        assert client.post(f'/controls/second/{kind}/same/deletion-confirm', json=response.json()).status_code == 409
        assert client.get(f'/controls/second/{kind}/same').status_code == 200
