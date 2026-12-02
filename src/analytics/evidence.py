import csv
import io
from typing import Annotated, Self

import psycopg
from fastapi import HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field, model_validator

Counter = Annotated[int, Field(strict=True, ge=0, le=9223372036854775807)]
Identifier = Annotated[str, Field(pattern=r'^[A-Za-z0-9][A-Za-z0-9_-]*$')]
FIELDS = ('model', 'condition', 'variant', 'acceptable_holding_ms', 'unacceptable_holding_ms',
          'acceptable_to_unacceptable_transitions', 'unacceptable_to_acceptable_transitions')


class Observation(BaseModel):
    model_config = ConfigDict(extra='forbid')
    model: Identifier
    condition: Identifier
    variant: Identifier
    acceptable_holding_ms: Counter
    unacceptable_holding_ms: Counter
    acceptable_to_unacceptable_transitions: Counter
    unacceptable_to_acceptable_transitions: Counter

    @model_validator(mode='after')
    def positive_increment(self) -> Self:
        if not any((self.acceptable_holding_ms, self.unacceptable_holding_ms,
                    self.acceptable_to_unacceptable_transitions, self.unacceptable_to_acceptable_transitions)):
            raise ValueError('At least one increment must be positive')
        return self


def record(url: str, control: str, key: str, observation: Observation) -> None:
    payload = observation.model_dump()
    try:
        with psycopg.connect(url) as connection:
            if connection.execute('SELECT id FROM controls WHERE id = %s FOR KEY SHARE', (control,)).fetchone() is None:
                raise HTTPException(404, 'Unknown control or evaluation definition')
            inserted = connection.execute(
                'INSERT INTO submissions (control_id, key, payload) VALUES (%s, %s, %s) '
                'ON CONFLICT DO NOTHING RETURNING key', (control, key, Jsonb(payload))).fetchone()
            if inserted is None:
                previous = connection.execute(
                    'SELECT payload FROM submissions WHERE control_id = %s AND key = %s',
                    (control, key)).fetchone()
                if previous is None or previous[0] != payload:
                    raise HTTPException(409, 'Idempotency key already used with another payload')
                return
            connection.execute('''
                INSERT INTO evidence (control_id, model, condition, variant,
                    acceptable_holding_ms, unacceptable_holding_ms,
                    acceptable_to_unacceptable_transitions, unacceptable_to_acceptable_transitions)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (control_id, model, condition, variant) DO UPDATE SET
                    acceptable_holding_ms = evidence.acceptable_holding_ms + EXCLUDED.acceptable_holding_ms,
                    unacceptable_holding_ms = evidence.unacceptable_holding_ms + EXCLUDED.unacceptable_holding_ms,
                    acceptable_to_unacceptable_transitions = evidence.acceptable_to_unacceptable_transitions + EXCLUDED.acceptable_to_unacceptable_transitions,
                    unacceptable_to_acceptable_transitions = evidence.unacceptable_to_acceptable_transitions + EXCLUDED.unacceptable_to_acceptable_transitions
                ''', (control, *(payload[field] for field in FIELDS)))
    except psycopg.errors.ForeignKeyViolation as error:
        raise HTTPException(404, 'Unknown control or evaluation definition') from error
    except psycopg.errors.NumericValueOutOfRange as error:
        raise HTTPException(409, 'Accumulated evidence exceeds the counter limit') from error


def export(url: str, control: str) -> str:
    with psycopg.connect(url) as connection:
        # One snapshot covers both control existence and the entire export.
        connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        if connection.execute('SELECT id FROM controls WHERE id = %s', (control,)).fetchone() is None:
            raise HTTPException(404, 'Unknown control')
        rows = connection.execute('''SELECT model, condition, variant, acceptable_holding_ms,
            unacceptable_holding_ms, acceptable_to_unacceptable_transitions,
            unacceptable_to_acceptable_transitions FROM evidence WHERE control_id = %s
            ORDER BY model COLLATE "C", condition COLLATE "C", variant COLLATE "C"''', (control,)).fetchall()
    output = io.StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(FIELDS)
    writer.writerows(rows)
    return output.getvalue()
