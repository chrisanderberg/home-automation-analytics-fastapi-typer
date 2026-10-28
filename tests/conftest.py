import os
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.engine import make_url


@pytest.fixture
def database_url(request: pytest.FixtureRequest) -> Iterator[str]:
    # Create a separate database per test; never clear the supplied database.
    admin_url = os.environ['TEST_DATABASE_URL']
    name = 'analytics_test_' + uuid4().hex
    with psycopg.connect(admin_url, autocommit=True) as connection:
        create = sql.SQL('CREATE DATABASE {}').format(sql.Identifier(name))
        if getattr(request, 'param', None) == 'icu':
            create += sql.SQL(" TEMPLATE template0 LOCALE_PROVIDER icu ICU_LOCALE 'en-US'")
        connection.execute(create)
        url = make_url(admin_url).set(database=name).render_as_string(hide_password=False)
        try:
            config = Config('alembic.ini')
            config.attributes['database_url'] = url
            command.upgrade(config, 'head')
            yield url
        finally:
            connection.execute(sql.SQL('DROP DATABASE {} WITH (FORCE)').format(sql.Identifier(name)))
