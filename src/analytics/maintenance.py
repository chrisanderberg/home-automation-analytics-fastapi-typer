from analytics.definitions import DEFINITION_TABLES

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


def delete_definition(url: str, control: str, kind: str, identifier: str) -> None:
    if kind not in DEFINITION_TABLES:
        raise HTTPException(404, 'Unknown collection')
    try:
        with psycopg.connect(url) as connection:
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
