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


@pytest.mark.parametrize('dimension', ['model', 'condition', 'variant'])
def test_aggregate_cannot_reference_another_controls_child(database_url: str, dimension: str) -> None:
    with psycopg.connect(database_url) as connection:
        connection.execute("INSERT INTO controls (id) VALUES ('room'), ('other')")
        for table in ('models', 'conditions', 'variants'):
            connection.execute(sql.SQL("INSERT INTO {} (control_id, id) VALUES ('room', 'local'), ('other', 'foreign')").format(sql.Identifier(table)))
        connection.commit()
        dimensions = dict(model='local', condition='local', variant='local')
        dimensions[dimension] = 'foreign'
        with pytest.raises(psycopg.errors.ForeignKeyViolation):
            connection.execute('''INSERT INTO evidence VALUES (%s, %s, %s, %s, 1, 0, 0, 0)''',
                               ('room', dimensions['model'], dimensions['condition'], dimensions['variant']))
        connection.rollback()
