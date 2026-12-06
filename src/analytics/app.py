import os
from analytics.diagnostics import SafeDiagnostics
from typing import Annotated, Any
from analytics.evidence import Observation, export, record, ingestion_status
from analytics.maintenance import MetadataUpdate, delete_definition, update_metadata

import psycopg
from fastapi.responses import HTMLResponse
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, FastAPI, Header, HTTPException, Response
from psycopg import sql
from psycopg.rows import dict_row
from analytics.definitions import DEFINITION_TABLES, Definition


def create_app(database_url: str | None = None) -> FastAPI:
    url = database_url or os.environ['DATABASE_URL']
    app = FastAPI(title='Model performance analytics')
    app.add_middleware(SafeDiagnostics)

    @app.get('/', response_class=HTMLResponse, include_in_schema=False)
    def home() -> str:
        return """<!doctype html>
<html lang="en">
<title>Home</title>
<h1>Home</h1>
<nav>
  <a href="/reports">Reports</a>
  <a href="/configuration">Configuration</a>
</nav>
</html>"""

    @app.get('/backup-status', response_class=HTMLResponse)
    def backup_status() -> str:
        with psycopg.connect(url, row_factory=dict_row) as connection:
            state = connection.execute('SELECT * FROM backup_status').fetchone()
        assert state is not None
        last = state['last_success']
        message = ('Latest successful backup: ' + last.isoformat()
                   if last else 'No successful backup yet')
        message = '<p>' + message + '</p>'
        if state['protected_pending']:
            message += '<p role="alert">Pre-upgrade backup requires recovery. Rerun the pre-upgrade command before upgrading.</p>'
        if state['failed']:
            message += '<p role="alert">Backup failed. Check database and configured directory availability.</p>'
        if datetime.now(timezone.utc) - (last or state['created_at']) > timedelta(hours=26):
            message += '<p role="alert">Backup overdue: more than 26 hours without success.</p>'
        return (
            '<!doctype html><html lang="en"><title>Backup status</title><h1>Backup status</h1>'
            '<nav><a href="/">Home</a> <a href="/configuration">Configuration</a></nav>'
            + message + '</html>'
        )

    def definitions(table: str, control: str | None = None,
                    identifier: str | None = None,
                    new: Definition | None = None) -> list[Definition]:
        if table not in DEFINITION_TABLES or (control is not None and table == 'controls'):
            raise HTTPException(404, 'Unknown collection')
        with psycopg.connect(url, row_factory=dict_row) as connection:
            if new is not None:
                connection.execute('SELECT pg_advisory_xact_lock(741903, hashtext(%s))', (control or new.id,))
                if connection.execute('SELECT 1 FROM identifier_reservations WHERE kind = %s AND scope = %s AND identifier = %s',
                                      (table, control or '', new.id)).fetchone():
                    raise HTTPException(409, 'Identifier is permanently reserved. Choose a new identifier.')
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
                query += sql.SQL(' ORDER BY id COLLATE "C"')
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

    @app.get('/controls/{control}/ingestion-status')
    def status(control: str) -> dict[str, object]:
        return ingestion_status(url, control)

    @app.post('/controls/{control}/observations', status_code=204)
    def observe(control: str, observation: Observation,
                idempotency_key: Annotated[str, Header(min_length=1)]) -> Response:
        record(url, control, idempotency_key, observation)
        return Response(status_code=204)

    @app.patch('/controls/{control}')
    def patch_control(control: str, update: MetadataUpdate) -> Definition:
        return Definition.model_validate(update_metadata(url, control, 'controls', control, update))

    @app.delete('/controls/{control}', status_code=204)
    def delete_control(control: str) -> Response:
        delete_definition(url, control, 'controls', control)
        return Response(status_code=204)

    @app.post('/controls/{control}/deletion-preview')
    def preview_control(control: str) -> dict[str, Any]:
        return delete_definition(url, control, 'controls', control, preview=True)

    @app.post('/controls/{control}/deletion-confirm', status_code=204)
    def confirm_control(control: str, confirmation: dict[str, Any]) -> Response:
        delete_definition(url, control, 'controls', control, confirmation=confirmation)
        return Response(status_code=204)

    def register_children(collection: str, singular: str) -> None:
        router = APIRouter(prefix='/controls/{control}/' + collection, tags=[collection])

        @router.post('', status_code=201, operation_id=f'create_{singular}', summary=f'Create {singular}')
        def create_child(control: str, definition: Definition) -> Definition:
            return definitions(collection, control=control, new=definition)[0]

        @router.get('', operation_id=f'list_{collection}', summary=f'List {collection}')
        def list_children(control: str) -> list[Definition]:
            return definitions(collection, control=control)

        @router.get('/{identifier}', operation_id=f'get_{singular}', summary=f'Get {singular}')
        def get_child(control: str, identifier: str) -> Definition:
            return definitions(collection, control=control, identifier=identifier)[0]

        @router.patch('/{identifier}', operation_id=f'update_{singular}', summary=f'Update {singular} metadata')
        def patch_child(control: str, identifier: str, update: MetadataUpdate) -> Definition:
            return Definition.model_validate(update_metadata(url, control, collection, identifier, update))

        @router.delete('/{identifier}', status_code=204, operation_id=f'delete_{singular}', summary=f'Delete {singular}')
        def delete_child(control: str, identifier: str) -> Response:
            delete_definition(url, control, collection, identifier)
            return Response(status_code=204)

        @router.post('/{identifier}/deletion-preview')
        def preview_child(control: str, identifier: str) -> dict[str, Any]:
            return delete_definition(url, control, collection, identifier, preview=True)

        @router.post('/{identifier}/deletion-confirm', status_code=204)
        def confirm_child(control: str, identifier: str, confirmation: dict[str, Any]) -> Response:
            delete_definition(url, control, collection, identifier, confirmation=confirmation)
            return Response(status_code=204)

        app.include_router(router)

    register_children('models', 'model')
    register_children('conditions', 'condition')
    register_children('variants', 'variant')
    from analytics.web_configuration import configuration_router
    app.include_router(configuration_router(
        list_controls, lambda kind, control: definitions(kind, control=control),
        lambda control: ingestion_status(url, control)))
    from analytics.web_reporting import report_router
    app.include_router(report_router(url))
    from analytics.seeds import seed_router
    app.include_router(seed_router(url))
    return app
