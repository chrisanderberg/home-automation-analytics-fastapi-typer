import os
from typing import Annotated
from analytics.evidence import Observation, export, record
from analytics.maintenance import MetadataUpdate, delete_definition, update_metadata

import psycopg
from fastapi import FastAPI, Header, HTTPException, Response
from psycopg import sql
from psycopg.rows import dict_row
from pydantic import BaseModel, ConfigDict, Field


class Definition(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str = Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]*$')
    name: str | None = None
    description: str | None = None


def create_app(database_url: str | None = None) -> FastAPI:
    url = database_url or os.environ['DATABASE_URL']
    app = FastAPI(title='Model performance analytics')

    def definitions(table: str, control: str | None = None,
                    identifier: str | None = None,
                    new: Definition | None = None) -> list[Definition]:
        if table not in ('controls', 'models', 'conditions', 'variants') or (control is not None and table == 'controls'):
            raise HTTPException(404, 'Unknown collection')
        with psycopg.connect(url, row_factory=dict_row) as connection:
            if control is not None:
                if connection.execute('SELECT id FROM controls WHERE id = %s', (control,)).fetchone() is None:
                    raise HTTPException(404, 'Unknown control')
            clauses = []
            values: list[str | None] = []
            if control is not None:
                clauses.append(sql.SQL('control_id = %s'))
                values.append(control)
            if identifier is not None:
                clauses.append(sql.SQL('id = %s'))
                values.append(identifier)
            if new is not None:
                columns = ['id', 'name', 'description']
                values = [new.id, new.name, new.description]
                if control is not None:
                    columns.append('control_id')
                    values.append(control)
                query = sql.SQL('INSERT INTO {} ({}) VALUES ({}) RETURNING id, name, description').format(
                    sql.Identifier(table), sql.SQL(', ').join(map(sql.Identifier, columns)),
                    sql.SQL(', ').join(sql.Placeholder() for _ in columns))
            else:
                query = sql.SQL('SELECT id, name, description FROM {}').format(sql.Identifier(table))
                if clauses:
                    query += sql.SQL(' WHERE ') + sql.SQL(' AND ').join(clauses)
                query += sql.SQL(' ORDER BY id')
            try:
                rows = connection.execute(query, values).fetchall()
            except psycopg.errors.UniqueViolation as error:
                raise HTTPException(409, 'Identifier already exists') from error
            except psycopg.errors.ForeignKeyViolation as error:
                raise HTTPException(404, 'Unknown control') from error
            if identifier is not None and not rows:
                raise HTTPException(404, 'Unknown definition')
            return [Definition.model_validate(row) for row in rows]

    @app.post('/controls', status_code=201)
    def create_control(definition: Definition) -> Definition:
        return definitions('controls', new=definition)[0]

    @app.get('/controls')
    def list_controls() -> list[Definition]:
        return definitions('controls')

    @app.get('/controls/{control}')
    def get_control(control: str) -> Definition:
        return definitions('controls', identifier=control)[0]

    @app.get('/controls/{control}/data.csv')
    def export_evidence(control: str) -> Response:
        return Response(export(url, control), media_type='text/csv')

    @app.post('/controls/{control}/observations', status_code=204)
    def observe(control: str, observation: Observation,
                idempotency_key: Annotated[str, Header(min_length=1)]) -> Response:
        record(url, control, idempotency_key, observation)
        return Response(status_code=204)

    @app.post('/controls/{control}/{kind}', status_code=201)
    def create_child(control: str, kind: str, definition: Definition) -> Definition:
        return definitions(kind, control=control, new=definition)[0]

    @app.get('/controls/{control}/{kind}')
    def list_children(control: str, kind: str) -> list[Definition]:
        return definitions(kind, control=control)

    @app.get('/controls/{control}/{kind}/{identifier}')
    def get_child(control: str, kind: str, identifier: str) -> Definition:
        return definitions(kind, control=control, identifier=identifier)[0]

    @app.patch('/controls/{control}')
    def patch_control(control: str, update: MetadataUpdate) -> Definition:
        return Definition.model_validate(update_metadata(url, control, 'controls', control, update))

    @app.patch('/controls/{control}/{kind}/{identifier}')
    def patch_child(control: str, kind: str, identifier: str, update: MetadataUpdate) -> Definition:
        if kind == 'controls':
            raise HTTPException(404, 'Unknown collection')
        return Definition.model_validate(update_metadata(url, control, kind, identifier, update))

    @app.delete('/controls/{control}', status_code=204)
    def delete_control(control: str) -> Response:
        delete_definition(url, control, 'controls', control)
        return Response(status_code=204)

    @app.delete('/controls/{control}/{kind}/{identifier}', status_code=204)
    def delete_child(control: str, kind: str, identifier: str) -> Response:
        if kind == 'controls':
            raise HTTPException(404, 'Unknown collection')
        delete_definition(url, control, kind, identifier)
        return Response(status_code=204)

    return app
