# Home automation analytics

FastAPI service for control and evaluation definitions, backed by PostgreSQL.
Requires Python 3.12+, uv, and PostgreSQL.

```sh
uv sync --locked
export DATABASE_URL=postgresql://USER:PASSWORD@localhost/analytics
uv run alembic upgrade head
uv run uvicorn analytics.app:create_app --factory
```

Create the database before applying migrations. Configuration comes from
`DATABASE_URL`; the service never creates or migrates databases on startup.
Interactive API documentation is available at `/docs`.

POST and GET `/controls` create and list controls. GET `/controls/{control}`
inspects one. Equivalent operations for `models`, `conditions`, and `variants`
live under `/controls/{control}/{kind}` and `/controls/{control}/{kind}/{id}`.
Creation accepts `id`, optional `name`, and optional `description`.
Identifiers start with an ASCII letter or digit and contain letters, digits,
hyphens, or underscores. They are case-sensitive and scoped by control and
entity type. Lists are sorted by identifier. Conditions belong to controls
independently of models and can overlap.

GET `/controls/{control}/data.csv` exports a header-only evidence CSV in this
slice. No evidence ingestion or ranking is implemented yet.

## Verification

Point `TEST_DATABASE_URL` at a PostgreSQL maintenance database using a role
with CREATEDB permission. Each test creates a randomly named database, applies
migrations, and drops only that database afterward. The supplied database is
never cleared. Tests require real PostgreSQL and fail if it is unavailable.

```sh
export TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost/postgres
uv run pytest
uv run mypy src tests migrations
```
