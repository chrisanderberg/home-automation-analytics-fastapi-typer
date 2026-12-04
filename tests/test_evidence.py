import httpx
import csv
import io
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from analytics.app import create_app

FIELDS = ['acceptable_holding_ms', 'unacceptable_holding_ms',
          'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions']


def setup(client: httpx.Client, control: str = 'room') -> None:
    assert client.post('/controls', json={'id': control}).status_code == 201
    for kind in ('models', 'conditions', 'variants'):
        assert client.post(f'/controls/{control}/{kind}', json={'id': 'one'}).status_code == 201


def payload(values: tuple[int, int, int, int]) -> dict[str, object]:
    return dict(model='one', condition='one', variant='one', **dict(zip(FIELDS, values)))


def submit(client: httpx.Client, key: str, values: tuple[int, int, int, int], control: str = 'room') -> int:
    return int(client.post(f'/controls/{control}/observations', json=payload(values),
                       headers={'Idempotency-Key': key}).status_code)


def rows(client: httpx.Client, control: str = 'room') -> list[dict[str, str]]:
    response = client.get(f'/controls/{control}/data.csv')
    assert response.status_code == 200
    return list(csv.DictReader(io.StringIO(response.text)))


def test_retry_and_accumulation(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        assert submit(client, 'first', (900000, 100000, 9, 1)) == 204
        assert submit(client, 'first', (900000, 100000, 9, 1)) == 204
        assert submit(client, 'first', (1, 0, 0, 0)) == 204
        assert submit(client, 'second', (100000, 50000, 1, 2)) == 204
        assert rows(client) == [{'model': 'one', 'condition': 'one', 'variant': 'one',
            'acceptable_holding_ms': '1000000', 'unacceptable_holding_ms': '150000',
            'acceptable_to_unacceptable_transitions': '10', 'unacceptable_to_acceptable_transitions': '3'}]


@pytest.mark.parametrize('value', [-1, True, 1.5, '1', 9223372036854775808, None])
def test_invalid_counters_do_not_consume_key(database_url: str, value: object) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        for field in FIELDS:
            body = payload((1, 1, 1, 1))
            body[field] = value
            assert client.post('/controls/room/observations', json=body,
                               headers={'Idempotency-Key': 'retry'}).status_code == 422
        assert rows(client) == []
        assert submit(client, 'retry', (1, 0, 0, 0)) == 204


def test_required_fields_and_positive_increment(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        body = payload((1, 0, 0, 0))
        assert client.post('/controls/room/observations', json=body).status_code == 422
        assert client.post('/controls/room/observations', json=body,
                           headers={'Idempotency-Key': ''}).status_code == 422
        for field in body:
            incomplete = body.copy()
            del incomplete[field]
            assert client.post('/controls/room/observations', json=incomplete,
                               headers={'Idempotency-Key': 'key'}).status_code == 422
        assert submit(client, 'key', (0, 0, 0, 0)) == 422
        assert submit(client, 'key', (0, 0, 7, 0)) == 204


@pytest.mark.parametrize('field', FIELDS)
def test_overflow_rolls_back_all_counters_and_key(database_url: str, field: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        body = payload((1, 1, 1, 1))
        body[field] = 9223372036854775807
        assert client.post('/controls/room/observations', json=body,
                           headers={'Idempotency-Key': 'max'}).status_code == 204
        before = rows(client)
        status = client.get('/controls/room/ingestion-status')
        assert status.status_code == 200
        summary = status.json()
        assert before[0][field] == '9223372036854775807'
        assert submit(client, 'overflow', (1, 1, 1, 1)) == 409
        assert rows(client) == before
        status = client.get('/controls/room/ingestion-status')
        assert status.status_code == 200
        assert status.json() == summary
        body = payload((1, 1, 1, 1))
        body[field] = 0
        assert client.post('/controls/room/observations', json=body,
                           headers={'Idempotency-Key': 'overflow'}).status_code == 204
        final = rows(client)[0]
        for counter in FIELDS:
            assert int(final[counter]) == int(before[0][counter]) + (counter != field)


def test_control_ownership_and_retry_after_unknown_dimension(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        setup(client, 'other')
        for kind, field in [('models', 'model'), ('conditions', 'condition'), ('variants', 'variant')]:
            client.post(f'/controls/other/{kind}', json={'id': 'foreign'})
            body = payload((1, 0, 0, 0))
            body[field] = 'foreign'
            assert client.post('/controls/room/observations', json=body,
                               headers={'Idempotency-Key': 'key'}).status_code == 404
        assert submit(client, 'key', (1, 0, 0, 0), 'missing') == 404
        assert rows(client) == []
        assert rows(client, 'other') == []
        assert submit(client, 'key', (1, 0, 0, 0)) == 204
        assert submit(client, 'key', (2, 0, 0, 0), 'other') == 204
        assert rows(client)[0]['acceptable_holding_ms'] == '1'
        assert rows(client, 'other')[0]['acceptable_holding_ms'] == '2'


def test_concurrency_and_consistent_exports(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(submit, client, f'key-{i}', (1, 2, 3, 4)) for i in range(30)]
            for _ in range(15):
                for row in rows(client):
                    count = int(row[FIELDS[0]])
                    assert [int(row[field]) for field in FIELDS] == [count, count * 2, count * 3, count * 4]
            assert all(future.result() == 204 for future in futures)
            replays = list(pool.map(lambda _: submit(client, 'same', (1, 2, 3, 4)), range(20)))
            assert replays == [204] * 20
        assert [rows(client)[0][field] for field in FIELDS] == ['31', '62', '93', '124']
    with TestClient(create_app(database_url)) as restarted:
        assert submit(restarted, 'same', (1, 2, 3, 4)) == 204
        assert [rows(restarted)[0][field] for field in FIELDS] == ['31', '62', '93', '124']


def test_sorted_export_all_variants_and_normalized_replay(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        for kind in ('models', 'conditions', 'variants'):
            client.post(f'/controls/room/{kind}', json={'id': 'unused'})
            client.post(f'/controls/room/{kind}', json={'id': 'two'})
        for index, dimensions in enumerate([('two', 'two', 'two'), ('one', 'two', 'one'),
                                             ('one', 'one', 'two'), ('one', 'one', 'one')]):
            body = payload((1, 0, 0, 5))
            body.update(zip(('model', 'condition', 'variant'), dimensions))
            assert client.post('/controls/room/observations', json=body,
                               headers={'Idempotency-Key': str(index)}).status_code == 204
            assert client.post('/controls/room/observations', json=dict(reversed(list(body.items()))),
                               headers={'Idempotency-Key': str(index)}).status_code == 204
        assert [(row['model'], row['condition'], row['variant']) for row in rows(client)] == [
            ('one', 'one', 'one'), ('one', 'one', 'two'), ('one', 'two', 'one'), ('two', 'two', 'two')]


@pytest.mark.parametrize('database_url', ['icu'], indirect=True)
def test_identifier_order_is_portable_across_database_locales(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        for index, identifier in enumerate(('a_', 'a-', 'a', 'B')):
            assert client.post('/controls/room/models', json={'id': identifier}).status_code == 201
            body = payload((1, 0, 0, 0))
            body['model'] = identifier
            assert client.post('/controls/room/observations', json=body,
                               headers={'Idempotency-Key': str(index)}).status_code == 204
        assert [row['model'] for row in rows(client)] == ['B', 'a', 'a-', 'a_']
        assert [row['id'] for row in client.get('/controls/room/models').json()] == ['B', 'a', 'a-', 'a_', 'one']


def test_nonce_records_retain_only_scope_and_validate_retries(database_url: str) -> None:
    import psycopg

    with TestClient(create_app(database_url)) as client:
        setup(client)
        assert submit(client, 'nonce', (17, 3, 2, 1)) == 204
        body = payload((2, 0, 0, 0))
        body['model'] = 'missing'
        assert client.post('/controls/room/observations', json=body,
                           headers={'Idempotency-Key': 'nonce'}).status_code == 404
        with psycopg.connect(database_url) as connection:
            columns = connection.execute(
                "SELECT column_name FROM information_schema.columns WHERE table_name = 'submissions'"
            ).fetchall()
            assert {row[0] for row in columns} == {'control_id', 'key', 'model', 'condition', 'variant'}
            assert connection.execute('SELECT * FROM submissions').fetchall() == [
                ('room', 'nonce', 'one', 'one', 'one')]


def test_ingestion_status(database_url: str) -> None:
    with TestClient(create_app(database_url)) as client:
        setup(client)
        setup(client, 'other')
        endpoint = '/controls/room/ingestion-status'
        initial = {'latest_new_evidence_at': None, 'accepted_new_count': 0, 'duplicate_count': 0}
        assert client.get(endpoint).json() == initial
        assert submit(client, 'first', (17, 3, 2, 1)) == 204
        accepted = client.get(endpoint).json()
        assert accepted['latest_new_evidence_at'] is not None
        assert accepted['accepted_new_count'] == 1
        assert accepted['duplicate_count'] == 0
        assert submit(client, 'first', (99, 0, 0, 0)) == 204
        assert client.get(endpoint).json() == dict(accepted, duplicate_count=1)
        assert submit(client, 'bad', (0, 0, 0, 0)) == 422
        assert client.get(endpoint).json() == dict(accepted, duplicate_count=1)
        assert client.get('/controls/other/ingestion-status').json() == initial
        assert rows(client)[0]['acceptable_holding_ms'] == '17'
        with ThreadPoolExecutor(max_workers=8) as pool:
            assert list(pool.map(lambda _: submit(client, 'race', (1, 2, 3, 4)), range(20))) == [204] * 20
        final = client.get(endpoint).json()
        assert final['accepted_new_count'] == 2
        assert final['duplicate_count'] == 20
        assert rows(client)[0]['acceptable_holding_ms'] == '18'
    with TestClient(create_app(database_url)) as client:
        assert client.get(endpoint).json() == final
