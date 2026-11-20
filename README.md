# Home automation analytics

FastAPI service for control and evaluation definitions, backed by PostgreSQL.

For Docker Compose deployment, persistent storage, and the complete operator
workflow, see [Private deployment](docs/operations.md).
For hands-on verification, follow [Manual testing](docs/manual-testing.md).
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
have separate collection paths under `/controls/{control}/models`,
`/controls/{control}/conditions`, and `/controls/{control}/variants`. Append
`/{identifier}` to inspect, update, or delete an individual definition. Swagger
groups these operations by collection; there is no `kind` input.
Creation accepts `id`, optional `name`, and optional `description`.
Identifiers start with an ASCII letter or digit and contain letters, digits,
hyphens, or underscores. They are case-sensitive and scoped by control and
entity type. Lists are sorted by identifier using byte order, independent of database locale. Conditions belong to controls
independently of models and can overlap.

PATCH an individual control or child definition to update `name` and
`description`. Omitted fields keep their values; explicit null clears a field.
An empty object leaves metadata unchanged. Identity and ownership fields are
rejected with 422. Successful updates return the current definition with 200;
unknown definitions return 404.

DELETE an individual definition returns 204 when unused, 404 when unknown,
and 409 when evidence references it. Deleting an unused control also removes
its unused children in the same transaction. Evidence and successful submission
keys are never deleted. Submission and deletion races are serialized through
the parent control, with foreign keys protecting accepted evidence.

POST `/controls/{control}/observations` accepts `model`, `condition`, `variant`,
and all four counters: `acceptable_holding_ms`, `unacceptable_holding_ms`,
`acceptable_to_unacceptable_transitions`, `unacceptable_to_acceptable_transitions`.
Counters must be JSON integers from 0 through 9223372036854775807, with at least
one positive increment. Durations-only and transitions-only increments are valid.

Supply a nonempty `Idempotency-Key` header. Keys belong to a control and are
retained without expiry. Initial submissions and identical replays return 204;
changed payloads under the same key and accumulated overflow return 409.
Malformed input returns 422; unknown control-owned dimensions return 404.
Failed requests leave both counters and successful-key records unchanged.

GET `/controls/{control}/data.csv` exports a consistent snapshot of observed
combinations across all variants, sorted by model, condition, and variant.
An unobserved control exports only the seven-column header. No server-side
ranking is implemented.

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

To verify persistence across real API and PostgreSQL process restarts, point
`PG_BIN` at a PostgreSQL installation containing `initdb` and `pg_ctl`:

```sh
PG_BIN=/usr/lib/postgresql/18/bin uv run python scripts/verify_restart.py
```

Run as a non-root user. This check creates and removes its own temporary cluster
and never restarts the database configured in `DATABASE_URL`.

## Offline ranking

Install the CLI without service dependencies with `pip install .` in a Python
3.12+ environment. The service dependencies are available separately through
`pip install '.[service]'`. Development setup with `uv sync` installs both for
the full test suite.

```sh
haa-report view evidence.csv active-only
haa-report view evidence.csv active-only --details > ranking.txt
```

The input is one control's saved seven-column evidence CSV. The CLI validates
all rows, including other variants, before producing output. CSV dimension
identifiers must be nonempty; imported files are not restricted to the API
creation grammar described above. A header-only
input succeeds with no observations. Invalid input produces an error on stderr
and a nonzero exit status. No database, network, or running API is needed.

Rankings use exact stationary acceptability ratios, with competition ranks and
identifier ordering within ties. Observed acceptability is reported separately.
Percentages have six decimal places; displayed rounding does not determine ties.
Rows missing either holding duration or all transitions remain unranked with
all applicable reasons. One-direction-only estimates remain ranked at 0% or
100%, with an explicit evidence limitation.

View shows global ranks in a model-by-condition grid. Green to red indicates
relative rank only. Missing combinations show —; unrankable observations show ?;
one-direction estimates show ! with explanations below the grid. Wide grids
split into condition groups, and long identifiers wrap. Redirected output has no
color escapes. Use --details for identifiers, scores, counters, and diagnostics;
unavailable values are labeled explicitly. Calculated CSV output and the old
rank command are no longer supported for standalone reports.

Run CLI tests alone with `uv run pytest tests/test_reporting.py`.

## Compare evaluation variants

```sh
haa-report compare evidence.csv --left active-only --right active-and-inactive
haa-report compare evidence.csv --left active-only --right active-and-inactive --format csv
```

Comparison ranks are shared-population ranks: only model-condition combinations
rankable in both variants participate, and each side is reranked over that same
population. Standalone `view` results continue to use the selected variant's
full rankable population.

`rank_change` is right rank minus left rank. `stationary_change_pp` is right
stationary percentage minus left stationary percentage, in percentage points.
Changes are calculated from exact scores before six-decimal formatting.

The output includes the union of both variants. Compared rows come first in
left-rank/model/condition order; excluded rows follow in identifier order.
Excluded rows retain available percentages and counters, explain absence or
unrankability on each side, and leave ranks and changes empty. CSV fields are
model, condition, left_variant, right_variant; then each side's prefixed ranking
fields from rank through reasons; then rank_change, stationary_change_pp,
comparison_status, and exclusion_reasons. Both left_rank and right_rank always
refer to the shared population.

With no common rankable combinations, terminal output explains why no comparison
ranks exist. CSV still contains its header and excluded rows, with a diagnostic
on stderr and a successful exit status. A header-only input has no data rows.
Identical variant selections and unavailable variants in nonempty files fail.

No convergence verdict or threshold is applied. Comparing acceptability criteria
can investigate ranking agreement; comparing observation strategies can examine
both rankings and stationary percentages. The output provides those measurements
without deciding whether they have converged.
