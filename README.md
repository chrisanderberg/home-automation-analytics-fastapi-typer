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
uv run uvicorn analytics.app:create_app --factory --no-access-log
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
its unused children in the same transaction. To delete recorded evidence, POST to the definition path plus `/deletion-preview`,
then POST its unchanged JSON to the path plus `/deletion-confirm`. A successful
confirmation returns 204 and removes matching evidence and nonces atomically.
A stale preview returns 409. Deleted identities remain permanently reserved.
Seed-owned definitions require verified scenario cleanup. Submission and deletion races are serialized through
the parent control, with foreign keys protecting accepted evidence.

POST `/controls/{control}/observations` accepts `model`, `condition`, `variant`,
and all four counters: `acceptable_holding_ms`, `unacceptable_holding_ms`,
`acceptable_to_unacceptable_transitions`, `unacceptable_to_acceptable_transitions`.
Counters must be JSON integers from 0 through 9223372036854775807, with at least
one positive increment. Durations-only and transitions-only increments are valid.

Supply a nonempty `Idempotency-Key` header. Keys belong to a control and are
retained without expiry. Initial submissions and valid retries return 204, even when retry contents change.
Only the first acceptance adds increments. Accumulated overflow returns 409.
Nonce records retain only the key and definition identifiers, without counters,
fingerprints, or timestamps. Explicit definition deletion removes matching keys.
Malformed input returns 422; unknown control-owned dimensions return 404.
Failed requests leave both counters and successful-key records unchanged.

For example, with control `room` and its model, condition, and variant `one`
already defined, submit this synthetic increment:

```sh
curl -i -X POST http://localhost:8000/controls/room/observations \
  -H 'Content-Type: application/json' -H 'Idempotency-Key: synthetic-1' \
  -d '{"model":"one","condition":"one","variant":"one","acceptable_holding_ms":1000,"unacceptable_holding_ms":200,"acceptable_to_unacceptable_transitions":1,"unacceptable_to_acceptable_transitions":1}'
```

Use a new nonce for each new increment, never lifetime totals. Retrying
`synthetic-1` adds nothing, even with different valid counters. Validation and
definition existence checks still apply to retries.

GET `/controls/{control}/data.csv` exports a consistent snapshot of observed
combinations across all variants, sorted by model, condition, and variant.
An unobserved control exports only the seven-column header. Browser rankings and comparisons are available at `/reports`.
GET `/controls/{control}/ingestion-status` exposes persistent receipt time,
accepted-new count and ignored-duplicate count. Retries leave receipt time unchanged.

## Verification

Use `uv sync` to install the development dependencies. Run a pytest file or
node ID from the repository root.

```sh
uv run pytest tests/test_reporting.py
uv run pytest tests/test_definitions.py::test_control_definitions
uv run mypy src tests migrations
```

When a test needs a database, pytest starts a disposable PostgreSQL 17 container
on a loopback port and removes it and its storage at session teardown, including
after test failures. On Debian or Ubuntu, install Docker with
`sudo apt install docker.io` and start it with `sudo systemctl start docker`.
Check access with `docker info`. Offline tests need only the Python dependencies.

To use an existing server, set `TEST_DATABASE_URL` to a PostgreSQL maintenance
database with a role that has CREATEDB permission. Each database test creates a
randomly named database, applies migrations, and drops that database afterward.
Use the same pytest command for either setup.

```sh
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost/postgres uv run pytest tests/test_definitions.py
```

Install Chromium before running browser tests. On Linux, add `--with-deps` to
the install command if the system browser libraries are missing.

```sh
uv run playwright install chromium
uv run pytest tests/test_web_report.py tests/test_web_configuration.py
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
color escapes. Use --details for separate score and evidence tables with model and condition on each row.
The selected variant appears above the tables. Scores retain six decimal places;
holding durations use milliseconds and transition counts are exact integers.
N/A means unavailable, distinct from zero. Narrow terminals split metric groups
and repeat identifiers; long labels wrap. Diagnostics below the tables identify
the model, condition, and variant. Calculated CSV output and the old
rank command are no longer supported for standalone reports.

Run CLI tests alone with `uv run pytest tests/test_reporting.py`.

## Compare evaluation variants

```sh
haa-report compare evidence.csv active-only active-and-inactive
haa-report compare evidence.csv active-only active-and-inactive --details
```

Comparison ranks are shared-population ranks: only model-condition combinations
rankable in both variants participate, and each side is reranked over that same
population. Standalone `view` results continue to use the selected variant's
full rankable population.

Rows follow AFTER rank, then model and condition. ↑ gives places gained, ↓
gives places lost, and = means unchanged, using competition ranks. BEFORE and
AFTER indicate comparison direction, not observation chronology.

Excluded combinations follow separately with variant-specific reasons. Use
`--details` to append both variants' scores, counters, ranks, warnings, and the
stationary percentage-point difference, AFTER minus BEFORE. Unavailable values
are labeled. Redirected output is plain text; identifiers are never truncated.
With no common rankable population, the report explains why no ranks exist.
Identical or unavailable variants fail. A header-only file produces an explanation.

No convergence verdict or threshold is applied. Comparing acceptability criteria
can investigate ranking agreement; comparing observation strategies can examine
both rankings and stationary percentages. The output provides those measurements
without deciding whether they have converged.

Comparison details use separate Scores and Evidence tables, with adjacent columns
named for the two variants. Each metric repeats Model and Condition; the stationary
pair includes signed Change (pp), AFTER minus BEFORE. Excluded rows retain available
evidence without comparison ranks or changes. The N/A marker means unavailable,
not zero. Diagnostics below the tables identify model, condition, and variant.
Identifiers and headers wrap at narrow widths; exact numeric cells remain intact
and may exceed exceptionally narrow terminals.

Every numeric rank uses its exact-score tied group's midpoint on a green
(0%), yellow (50%), red (100%) gradient. For population size N, rank r and
group size k, the position is (r - 1 + k/2) / N. Singleton and all-tied
populations are yellow. Color describes relative position, not quality or
confidence. View uses all rankable combinations; compare uses only the shared
rankable population and computes ties independently for each variant.
Standalone and comparison colors can therefore differ. Unavailable ranks
remain neutral, and redirected reports remain plain text.

Both commands use boxed tables with bold terminal headers, column dividers, and
separators between rows. Blank lines separate tables, legends, and diagnostics;
a table heading stays directly above its border. Redirected reports remain plain
text, including when color-forcing environment variables are set. Narrow reports
wrap identifiers and split detail metrics while keeping each comparison pair
and the stationary-score change together. Extremely narrow output may exceed the
terminal width to preserve complete values.

### Shared report calculations

`analytics.calculations` owns the evidence model, exact stationary and observed
acceptability calculations, diagnostics, competition ranking, and common-population
comparison. It uses only the Python standard library and performs no I/O.
`analytics.rank_colors` supplies the shared tied-group midpoint colors.
The CLI keeps CSV validation and terminal presentation in separate modules,
including sorting comparison rows by After rank. Saved CSV reports still need
no service, database, or network. These calculation modules are also available
to server-rendered reports under ADR 0005.

### Browser report

With the service running, open `/reports`. Select a control, then explicitly
select an evaluation variant and choose Show report. Bookmark the resulting GET
URL. Refresh loads current committed evidence; the page does not poll.
The grid ranks all rankable combinations in that variant. Legends and complete
diagnostics remain visible below it.

Choose **Compare variants** on a control's report page and select explicit
Before and After variants. For example,
`/reports?control=room&mode=compare&before=baseline&after=candidate` is bookmarkable.
Direction does not imply chronology. Comparison ranks use only combinations
rankable on both sides; exclusions and warnings remain visible. Movement counts
competition-rank places, while colors show each variant's relative tied-group
position. Refresh loads current evidence for both variants in one snapshot.



In a single-variant browser report, expand **Scores** for ranks and acceptability
percentages or **Evidence** for exact durations and transition counts. Both use
the snapshot loaded with the grid. Refresh to load new evidence. N/A means a
metric is unavailable; zero is a measured value. Wide tables scroll horizontally
and their regions and native disclosure summaries support keyboard navigation.

Comparison reports also provide collapsed Scores and Evidence sections. Each
metric has adjacent Before/After columns labeled with the selected variants.
Change (pp) is After minus Before stationary acceptability, with an explicit sign.
Excluded combinations have separate detail tables retaining available values;
their comparison ranks and changes are N/A. Opening details keeps the loaded
snapshot, even if evidence has since changed. Refresh deliberately to update it.

### Offline overview examples

Install the package without service extras, then generate the overview:

```sh
uv sync --no-dev
uv run --no-dev haa-demo list
uv run --no-dev haa-demo generate --scenario overview --output workflow-output/demo
# Or generate every available scenario:
uv run --no-dev haa-demo generate --all --output workflow-output/demo
```

The generator prints shell-quoted standalone and comparison commands for
`haa-report`, the actual variant identifiers, and expected report results.
Run those commands in the same working directory, with the installed commands
on PATH, or prefix each with `uv run --no-dev`. Repeating generation overwrites
the same per-control CSV with identical evidence. The catalog keeps overview first, followed by ties, diagnostics, comparison,
precision, empty, and cli-only v1. Listing and generation need no service, database, or network
after installation. Seed and verify use only HTTP; the client does not need service extras.

The overview has three models under the occupied condition. Each observation
has 100 ms in each acceptability state. With equal holding durations, stationary
acceptability is the unacceptable-to-acceptable count divided by the sum of
both directional counts. Counts 1 and 3 therefore give 75%, counts 1 and 1 give
50%, and counts 3 and 1 give 25%. Observed acceptability stays at 50%.

Before, alpha/beta/gamma rank 1/2/3. After, beta/gamma/alpha rank 1/2/3.
Alpha loses two places and 50 percentage points; beta and gamma each gain one
place and 25 percentage points. There are no diagnostics or exclusions.
Colors use rank-group midpoints; exact RGB expectations are printed by
generation. These definitions and stable observation keys live in one reusable
catalog, alongside independently specified evidence totals and expectations.


### Repeatable service overview

Start the service using the installation instructions above and apply its schema
with `alembic upgrade head`. Startup and restart never seed or reset data.
Then explicitly select the target and scenario:

```sh
haa-demo seed --url http://localhost:8000 --scenario overview --output workflow-output/demo
haa-demo verify --url http://localhost:8000 --scenario overview --output workflow-output/demo
```

Both commands require `--url` and exactly one of `--scenario NAME` or `--all`.
The default output directory is `demo-output`. Successful runs print per-control
offline CSV and exported CSV paths, installed `haa-report` commands, expected
outcomes, and standalone/comparison browser URLs with the actual variants.
Exports are compared by identities and exact counter values, regardless of row
order. Run the printed commands or open the printed URLs directly.

Seed registration and initial control creation are one transaction. The service
stores a versioned manifest, SHA-256 content fingerprint and exclusive control
ownership. Pre-existing controls cannot be adopted, even when their definitions
match. `POST /seeds` accepts a manifest containing `scenario`, positive `version`,
and `controls`; each control contains its `definition`, `models`, `conditions`,
`variants` and ordered `submissions` with `key` and observation `payload`.
Definitions use the existing public definition format. Submission payloads use
the existing observation format. Registration returns the normalized manifest,
its fingerprint and whether loading is complete. `GET /seeds/{scenario}/{version}`
verifies the persisted state in one committed snapshot and returns the same
information. Invalid manifests return 422, absent registrations 404, and
collisions or state conflicts 409. Registrations are not authentication.

The client creates missing definitions and submits observations through the
ordinary public endpoints. Identical stable-key retries do not add evidence.
After interruption, rerun the same seed command. A partial seed is resumable only
when definitions and submission history are consistent subsets of its manifest
and evidence agrees with that history. Final verification requires every intended
definition and submission. A completed rerun leaves evidence unchanged. Local
output files are not ownership receipts and may be regenerated after loss.

`verify` does not change service data. It fails on incomplete seeds and explains
how to resume. Both commands return a nonzero exit on conflicts or transport
failure and report completed scenarios. They never overwrite conflicting service
data. Changed catalog content requires new versioned identities; unexpected
edits must be investigated before retrying.

### Remove owned examples

```sh
haa-demo clean --url http://localhost:8000 --scenario overview
haa-demo clean --url http://localhost:8000 --all
```

Cleanup needs no output directory, receipt or CSV. The service's persisted
manifest authorizes deletion of that scenario's controls, definitions, evidence,
submission history and registration. Complete scenarios and valid interrupted
loads can be cleaned, then seeded again with the same identities.

`DELETE /seeds/{scenario}/{version}` returns 204 after verification and deletion
commit together. It locks the registration and owned controls in identity order;
metadata edits take a parent lock, while definition and submission inserts take
foreign-key parent locks. Verification sees writes committed before those locks
were acquired. An outside write that wins the race makes cleanup return 409;
a write that loses to deletion cannot recreate the deleted control. Identical
intended submission retries remain valid.

Unexpected definitions, metadata edits, submissions or inconsistent evidence
cause 409 without deleting anything. An absent registration returns 404, even
when matching control names exist. There is no adoption or force option.
Restore unintended metadata or remove unused extra definitions through ordinary
API operations before retrying. Outside observations cannot be erased through
cleanup; retain that scenario and inspect its data. Ordinary evidence-backed
deletion protection remains in place. Intended seed definitions also reject ordinary
deletion with 409, even without evidence; use verified scenario cleanup. This
keeps missing definitions attributable to interrupted creation rather than later
deletion. Unused extra definitions and unrelated controls retain ordinary deletion
behavior.

The command reports each cleaned scenario. A failure returns a nonzero exit
status and lists completed scenarios; earlier successful deletions stay committed.
An already removed scenario returns 404 on a repeated cleanup. After a lost
response, inspect the registration to determine whether deletion committed.
`--all` selects the catalog, and stops at the first refusal or absent registration.


### Scenario catalog

Each scenario owns separate versioned controls. Use its name with
`haa-demo generate --scenario NAME --output workflow-output/demo`, or with
`seed` and `verify` plus an explicit `--url`. `--all` processes scenarios
in catalog order and reports completed scenarios if loading is interrupted.
Repeat the same command to resume; stable observation keys prevent double counting.

- `ties` contains two tied groups, three-way ties at each end, all-tied and
  singleton controls. All use occupied/sample-v1. Generation prints the model
  associations, competition ranks and midpoint RGB colors.
- `diagnostics` contains every unrankability reason, simultaneous reasons,
  0% and 100% one-direction warnings, and absent model-condition combinations.
- `comparison` excludes a 90% model present only before. Standalone ranks
  2 and 3 become common-population ranks 1 and 2. Afterward they reverse,
  with changes of -50 and +25 percentage points. A separate disjoint control
  has no common rankable combinations.
- `precision` uses 9007199254740993 ms and long model identifiers. Its two
  exact scores differ but both display 50.000000%; they must retain ranks 1 and 2.
- `empty` deliberately registers two variants without observations. Its CSV
  contains only the header. CSV cannot represent registered definitions; printed
  offline commands show empty evidence, while browser links select real definitions.
- `cli-only` contains a Unicode model with all-zero counters. It has all three
  unrankability reasons. Explicit service selection fails before making a request;
  catalog-wide service operations report it as offline-only and skip it.

The catalog's report expectations are worked examples. With equal nonzero
holding durations, counts 1/3 give 75%, 3/1 give 25%, and 1/1 give 50%.
Zero in one direction gives a boundary score plus a warning. A zero holding
duration or no transitions prevents ranking. Existing focused regression
examples remain independent of catalog construction.
