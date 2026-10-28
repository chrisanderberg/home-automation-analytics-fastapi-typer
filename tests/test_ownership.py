import psycopg
import pytest
from psycopg import sql


@pytest.mark.parametrize('table', ['models', 'conditions', 'variants'])
def test_unknown_control_rejected_by_database(database_url: str, table: str) -> None:
    with psycopg.connect(database_url) as connection:
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            connection.execute(sql.SQL('INSERT INTO {} (control_id, id) VALUES (%s, %s)').format(
                sql.Identifier(table)), ('missing', 'example'))
        connection.rollback()
