"""Service-owned manifests for explicit, repeatable scenario loading."""
from typing import Any, Self

from analytics.seed_fingerprint import manifest_fingerprint

import psycopg
from fastapi import APIRouter, HTTPException, Response
from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from analytics.definitions import Definition
from analytics.evidence import Identifier, FIELDS, Observation


class Submission(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str = Field(min_length=1)
    payload: Observation

    @field_validator('key')
    @classmethod
    def header_key(cls, value: str) -> str:
        # Leading/trailing whitespace is stripped by HTTP parsers. The
        # observation API decodes header bytes as Latin-1; interior HTAB is legal.
        if value != value.strip(' \t') or any(
                character != '\t' and not (32 <= ord(character) <= 126 or 128 <= ord(character) <= 255)
                for character in value):
            raise ValueError('Submission key must be an HTTP header byte value without edge whitespace')
        return value


class SeedControl(BaseModel):
    model_config = ConfigDict(extra='forbid')
    definition: Definition
    models: list[Definition]
    conditions: list[Definition]
    variants: list[Definition]
    submissions: list[Submission]

    @model_validator(mode='after')
    def consistent(self) -> Self:
        definition_sets = [{item.id for item in definitions}
                           for definitions in (self.models, self.conditions, self.variants)]
        for definitions, identities in zip((self.models, self.conditions, self.variants), definition_sets):
            if len(identities) != len(definitions):
                raise ValueError('Duplicate definition identity')
        if len({item.key for item in self.submissions}) != len(self.submissions):
            raise ValueError('Duplicate submission key')
        totals: dict[tuple[str, str, str], list[int]] = {}
        for submission in self.submissions:
            observation = submission.payload
            for identifier, identities in zip(
                    (observation.model, observation.condition, observation.variant), definition_sets):
                if identifier not in identities:
                    raise ValueError('Submission references an undefined identity')
            key = (observation.model, observation.condition, observation.variant)
            counts = totals.setdefault(key, [0, 0, 0, 0])
            for index, field in enumerate(FIELDS[3:]):
                counts[index] += getattr(observation, field)
                if counts[index] > 9223372036854775807:
                    raise ValueError('Manifest exceeds the accumulated counter limit')
        return self


class Manifest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scenario: Identifier
    version: int = Field(strict=True, gt=0, le=2147483647)
    controls: list[SeedControl] = Field(min_length=1)

    @model_validator(mode='after')
    def unique_controls(self) -> Self:
        def reject_nul(value: Any) -> None:
            if isinstance(value, str) and '\x00' in value:
                raise ValueError('Manifest text cannot contain NUL')
            if isinstance(value, dict):
                for child in value.values():
                    reject_nul(child)
            elif isinstance(value, list):
                for child in value:
                    reject_nul(child)
        reject_nul(self.model_dump())
        if len({item.definition.id for item in self.controls}) != len(self.controls):
            raise ValueError('Duplicate control identity')
        return self


def seed_router(url: str) -> APIRouter:
    router = APIRouter()

    @router.post('/seeds')
    def register(manifest: Manifest) -> dict[str, Any]:
        payload = manifest.model_dump()
        fingerprint = manifest_fingerprint(payload)
        try:
            with psycopg.connect(url) as connection:
                # Order the actual lock keys, including possible hash collisions.
                lock_keys = connection.execute(
                    'SELECT DISTINCT hashtext(identity) FROM unnest(%s::text[]) AS identity ORDER BY 1',
                    ([item.definition.id for item in manifest.controls],)).fetchall()
                for (key,) in lock_keys:
                    connection.execute('SELECT pg_advisory_xact_lock(741903, %s)', (key,))
                for control in manifest.controls:
                    if connection.execute("SELECT 1 FROM identifier_reservations WHERE kind = 'controls' AND scope = '' AND identifier = %s", (control.definition.id,)).fetchone():
                        raise HTTPException(409, 'Identifier is permanently reserved. Choose a new identifier.')
                inserted = connection.execute(
                    'INSERT INTO seeds (scenario, version, fingerprint, manifest) VALUES (%s, %s, %s, %s) '
                    'ON CONFLICT DO NOTHING RETURNING scenario',
                    (manifest.scenario, manifest.version, fingerprint, Jsonb(payload))).fetchone()
                if inserted is None:
                    row = connection.execute('SELECT manifest FROM seeds WHERE scenario = %s AND version = %s FOR UPDATE',
                                             (manifest.scenario, manifest.version)).fetchone()
                    if row is None:
                        raise HTTPException(409, 'Registration was removed concurrently; retry the same manifest')
                    if row[0] != payload:
                        raise HTTPException(409, 'Scenario manifest conflict; changed content requires new versioned identities')
                else:
                    for control in sorted(manifest.controls, key=lambda item: item.definition.id):
                        definition = control.definition
                        connection.execute('INSERT INTO controls (id, name, description) VALUES (%s, %s, %s)',
                                           (definition.id, definition.name, definition.description))
                        connection.execute('INSERT INTO seed_controls VALUES (%s, %s, %s)',
                                           (definition.id, manifest.scenario, manifest.version))
                # Match cleanup's registration-then-sorted-controls lock order.
                # Hold these locks through validation and response construction.
                for control in sorted(manifest.controls, key=lambda item: item.definition.id):
                    connection.execute('SELECT id FROM controls WHERE id = %s FOR UPDATE',
                                       (control.definition.id,)).fetchone()
                result = {'manifest': payload, 'fingerprint': fingerprint,
                          'complete': validate_state(connection, manifest)}
        except psycopg.errors.UniqueViolation as error:
            raise HTTPException(409, 'Control collision; existing controls cannot be adopted') from error
        return result

    @router.get('/seeds/{scenario}/{version}')
    def inspect(scenario: str, version: int) -> dict[str, Any]:
        with psycopg.connect(url) as connection:
            connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
            row = connection.execute('SELECT manifest, fingerprint FROM seeds WHERE scenario = %s AND version = %s',
                                     (scenario, version)).fetchone()
            if row is None:
                raise HTTPException(404, 'Unknown seed registration')
            return {'manifest': row[0], 'fingerprint': row[1], 'complete': validate_state(connection, Manifest.model_validate(row[0]))}

    @router.delete('/seeds/{scenario}/{version}', status_code=204)
    def clean(scenario: str, version: int) -> Response:
        with psycopg.connect(url) as connection:
            row = connection.execute(
                'SELECT manifest, fingerprint FROM seeds WHERE scenario = %s AND version = %s FOR UPDATE',
                (scenario, version)).fetchone()
            if row is None:
                raise HTTPException(404, 'Unknown seed registration; unregistered controls cannot be cleaned')
            manifest = Manifest.model_validate(row[0])
            fingerprint = manifest_fingerprint(row[0])
            if manifest.scenario != scenario or manifest.version != version or fingerprint != row[1]:
                raise HTTPException(409, 'Stored manifest identity or fingerprint conflict')
            # Parent locks precede all child writes. READ COMMITTED verification
            # sees writes that finished while these locks were being acquired.
            for control in sorted(manifest.controls, key=lambda item: item.definition.id):
                connection.execute('SELECT id FROM controls WHERE id = %s FOR UPDATE',
                                   (control.definition.id,)).fetchone()
            validate_state(connection, manifest)
            for control in manifest.controls:
                for table in ('evidence', 'submissions', 'models', 'conditions', 'variants', 'seed_controls'):
                    connection.execute(sql.SQL('DELETE FROM {} WHERE control_id = %s').format(
                        sql.Identifier(table)), (control.definition.id,))
                connection.execute('DELETE FROM controls WHERE id = %s', (control.definition.id,))
            connection.execute('DELETE FROM seeds WHERE scenario = %s AND version = %s', (scenario, version))
        return Response(status_code=204)

    return router


def validate_state(connection: psycopg.Connection[Any], manifest: Manifest) -> bool:
    """Check one committed snapshot, including nonce scope and expected synthetic totals."""
    complete = True
    for control in manifest.controls:
        identifier = control.definition.id
        def conflict(detail: str) -> None:
            raise HTTPException(409, f'{manifest.scenario} v{manifest.version}, {identifier}: {detail}')
        owner = connection.execute('SELECT scenario, version FROM seed_controls WHERE control_id = %s',
                                   (identifier,)).fetchone()
        if owner != (manifest.scenario, manifest.version):
            conflict('ownership conflict')
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute('SELECT id, name, description FROM controls WHERE id = %s', (identifier,))
            if cursor.fetchone() != control.definition.model_dump():
                conflict('control definition conflict')
            for table in ('models', 'conditions', 'variants'):
                expected = {item.id: item.model_dump() for item in getattr(control, table)}
                cursor.execute(sql.SQL('SELECT id, name, description FROM {} WHERE control_id = %s').format(
                    sql.Identifier(table)), (identifier,))
                actual = {row['id']: row for row in cursor.fetchall()}
                if any(expected.get(key) != value for key, value in actual.items()):
                    conflict(f'{table} definition conflict')
                complete = complete and actual == expected
        intended = {item.key: item.payload.model_dump() for item in control.submissions}
        recorded = {row[0]: tuple(row[1:]) for row in connection.execute(
            'SELECT key, model, condition, variant FROM submissions WHERE control_id = %s',
            (identifier,)).fetchall()}
        if any(key not in intended or scope != tuple(intended[key][field] for field in FIELDS[:3])
               for key, scope in recorded.items()):
            conflict('unexpected submission scope; restore the intended scenario before retrying')
        complete = complete and recorded.keys() == intended.keys()
        totals: dict[tuple[str, ...], list[int]] = {}
        for nonce in recorded:
            payload = intended[nonce]
            key = tuple(payload[field] for field in FIELDS[:3])
            counts = totals.setdefault(key, [0, 0, 0, 0])
            for index, field in enumerate(FIELDS[3:]):
                counts[index] += payload[field]
        rows = connection.execute(sql.SQL('SELECT {} FROM evidence WHERE control_id = %s').format(
            sql.SQL(', ').join(map(sql.Identifier, FIELDS))), (identifier,)).fetchall()
        actual_totals = {tuple(row[:3]): list(row[3:]) for row in rows}
        if actual_totals != totals:
            conflict('evidence does not agree with recorded submissions')
    return complete
