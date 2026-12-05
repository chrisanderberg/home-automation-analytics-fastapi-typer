from analytics.definitions import DEFINITION_TABLES

from typing import Any

import hashlib
import json

import psycopg
from fastapi import HTTPException
from psycopg import sql
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict


class MetadataUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    name: str | None = None
    description: str | None = None


def update_metadata(url: str, control: str, kind: str, identifier: str,
                    update: MetadataUpdate) -> dict[str, str | None]:
    if kind not in DEFINITION_TABLES:
        raise HTTPException(404, 'Unknown collection')
    where: sql.Composable = sql.SQL('id = %s')
    identity = [identifier]
    if kind != 'controls':
        where += sql.SQL(' AND control_id = %s')
        identity.append(control)
    fields = update.model_dump(exclude_unset=True)
    if fields:
        assignments = sql.SQL(', ').join(sql.SQL('{} = %s').format(sql.Identifier(field)) for field in fields)
        query = sql.SQL('UPDATE {} SET {} WHERE {} RETURNING id, name, description').format(
            sql.Identifier(kind), assignments, where)
    else:
        query = sql.SQL('SELECT id, name, description FROM {} WHERE {}').format(sql.Identifier(kind), where)
    with psycopg.connect(url, row_factory=dict_row) as connection:
        if connection.execute('SELECT id FROM controls WHERE id = %s FOR KEY SHARE', (control,)).fetchone() is None:
            raise HTTPException(404, 'Unknown control')
        row = connection.execute(query, [*fields.values(), *identity]).fetchone()
        if row is None:
            raise HTTPException(404, 'Unknown definition')
        return dict(row)


def deletion_predicates(control: str, kind: str, identifier: str) -> tuple[str, str, list[str]]:
    evidence_where = retry_where = 'control_id = %s'
    args = [control]
    if kind != 'controls':
        field = {'models': 'model', 'conditions': 'condition', 'variants': 'variant'}[kind]
        evidence_where += ' AND ' + field + ' = %s'
        retry_where += " AND " + field + " = %s"
        args.append(identifier)
    return evidence_where, retry_where, args


def deletion_state(connection: psycopg.Connection[Any], control: str, kind: str, identifier: str) -> dict[str, Any]:
    where = 'id = %s' if kind == 'controls' else 'control_id = %s AND id = %s'
    args: Any = (identifier,) if kind == 'controls' else (control, identifier)
    row = connection.execute(sql.SQL('SELECT id, name, description FROM {} WHERE ' + where).format(sql.Identifier(kind)), args).fetchone()
    if row is None:
        raise HTTPException(404, 'Unknown definition')
    children = {}
    state = [control, row]
    if kind == 'controls':
        for child in ('models', 'conditions', 'variants'):
            rows = connection.execute(sql.SQL('SELECT * FROM {} WHERE control_id = %s ORDER BY id').format(sql.Identifier(child)), (control,)).fetchall()
            children[child] = len(rows)
            state.append(rows)
    where, retry_where, args = deletion_predicates(control, kind, identifier)
    evidence = connection.execute('SELECT * FROM evidence WHERE ' + where + ' ORDER BY model, condition, variant', args).fetchall()
    state.append(evidence)
    state.append(connection.execute('SELECT count(*) FROM submissions WHERE ' + retry_where, args).fetchone())
    return {'control': control, 'kind': kind, 'identifier': identifier, 'children': children, 'evidence_records': len(evidence),
            'token': hashlib.sha256(json.dumps(state, default=str).encode()).hexdigest()}


def delete_definition(url: str, control: str, kind: str, identifier: str,
                      confirmation: dict[str, Any] | None = None, preview: bool = False) -> dict[str, Any]:
    if kind not in DEFINITION_TABLES:
        raise HTTPException(404, 'Unknown collection')
    try:
        with psycopg.connect(url) as connection:
            connection.execute('SELECT pg_advisory_xact_lock(741903, hashtext(%s))', (control,))
            # Submission inserts acquire a key-share lock on this parent through
            # their FK. Lock it first so ingestion and deletion use the same order.
            if connection.execute('SELECT id FROM controls WHERE id = %s FOR UPDATE', (control,)).fetchone() is None:
                raise HTTPException(404, 'Unknown control')
            # Ownership is immutable while this parent lock is held. Read the
            # manifest without locking its row: cleanup locks registration first.
            owner = connection.execute(
                'SELECT manifest FROM seeds JOIN seed_controls USING (scenario, version) '
                'WHERE control_id = %s', (control,)).fetchone()
            if owner is not None:
                intended = next(item for item in owner[0]['controls']
                                if item['definition']['id'] == control)
                if kind == 'controls' or any(item['id'] == identifier for item in intended[kind]):
                    raise HTTPException(409, 'Seed-owned definition; use verified scenario cleanup')
            state: dict[str, Any] = {}
            if preview or confirmation is not None:
                state = deletion_state(connection, control, kind, identifier)
            else:
                definition_where = 'id = %s' if kind == 'controls' else 'control_id = %s AND id = %s'
                definition_args = (identifier,) if kind == 'controls' else (control, identifier)
                if connection.execute(sql.SQL('SELECT 1 FROM {} WHERE ' + definition_where).format(
                        sql.Identifier(kind)), definition_args).fetchone() is None:
                    raise HTTPException(404, 'Unknown definition')
                where, _, args = deletion_predicates(control, kind, identifier)
                if connection.execute('SELECT 1 FROM evidence WHERE ' + where + ' LIMIT 1', args).fetchone():
                    raise HTTPException(409, 'Definition has recorded evidence')
            if preview:
                return state
            if confirmation is not None and confirmation != state:
                raise HTTPException(409, 'Definition changed. Request a fresh deletion preview.')
            if confirmation is not None:
                where, retry_where, args = deletion_predicates(control, kind, identifier)
                connection.execute('DELETE FROM submissions WHERE ' + retry_where, args)
                connection.execute('DELETE FROM evidence WHERE ' + where, args)
            if kind == 'controls':
                for child in ('models', 'conditions', 'variants'):
                    connection.execute(sql.SQL(
                        'INSERT INTO identifier_reservations SELECT %s, control_id, id FROM {} WHERE control_id = %s ON CONFLICT DO NOTHING'
                    ).format(sql.Identifier(child)), (child, control))
            connection.execute('INSERT INTO identifier_reservations VALUES (%s, %s, %s)',
                               (kind, '' if kind == 'controls' else control, identifier))
            if kind == 'controls':
                for child in ('models', 'conditions', 'variants'):
                    connection.execute(sql.SQL('DELETE FROM {} WHERE control_id = %s').format(sql.Identifier(child)), (control,))
                connection.execute('DELETE FROM controls WHERE id = %s', (control,))
            else:
                deleted = connection.execute(sql.SQL(
                    'DELETE FROM {} WHERE control_id = %s AND id = %s RETURNING id'
                ).format(sql.Identifier(kind)), (control, identifier)).fetchone()
                if deleted is None:
                    raise HTTPException(404, 'Unknown definition')
    except psycopg.errors.ForeignKeyViolation as error:
        raise HTTPException(409, 'Definition has recorded evidence') from error

    return state
