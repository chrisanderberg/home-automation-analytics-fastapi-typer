import os
from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

url = context.config.attributes.get('database_url') or os.environ['DATABASE_URL']
engine = create_engine(make_url(url).set(drivername='postgresql+psycopg'))
with engine.connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
engine.dispose()
