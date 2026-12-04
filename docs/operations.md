# Private deployment and operator workflow

## Prerequisites and configuration

Use Docker Engine with a running daemon and Docker Compose v2.20+ or newer,
and Python 3.12+ with uv for local CLI and verification commands. Image builds
need network access. Reporting from a saved CSV does not.

From the repository root:

```sh
cp .env.example .env
# Edit .env and replace the example password with your own URL-safe value.
uv sync --locked
docker compose config --quiet
docker compose up --build --wait --wait-timeout 180
```

The password must use letters, digits, hyphens, or underscores because Compose
also embeds it in the connection URL. `.env` is ignored by Git and excluded
from the image. It contains database configuration, not application accounts.
Avoid printing resolved Compose configuration, which includes the password.

PostgreSQL has no published host port. The API binds to `127.0.0.1:8000` by
default. For intentional access from a trusted home network, set
`HAA_BIND_ADDRESS` to the machine's private LAN address and restrict access to
trusted clients with the host firewall. This API has no authentication; do not
expose it through a public address, port forwarding, or an internet proxy.
`HAA_PORT` changes the API's host port.

Compose waits for PostgreSQL's health check. The API container applies Alembic
migrations before starting Uvicorn. Its health check calls `/controls`, which
requires both a reachable database and migrated tables. A failed migration
prevents API startup. The image installs the locked service dependencies and
runs the service as a non-root user.

Inspect startup with `docker compose ps` and `docker compose logs api db`.
API documentation is at `http://127.0.0.1:8000/docs`.

## Demonstrate the complete workflow

Seed explicitly after startup:

```sh
uv run haa-demo list
uv run haa-demo seed --url http://127.0.0.1:8000 --all --output workflow-output/demo
uv run haa-demo verify --url http://127.0.0.1:8000 --all --output workflow-output/demo
```

Open the emitted populated overview URL and run the printed report commands,
prefixing them with `uv run` when needed. Each control has its own CSV.
See the README catalog guide for expectations, conflicts, and partial recovery.
Use `--scenario overview` instead of `--all` for a small example. Set `--url`
to the published port and `--output` to the desired directory.
Rerunning seed resumes valid partial work and verifies completed work.
Conflicts require investigation; there is no force overwrite or adoption.

```sh
uv run haa-demo clean --url http://127.0.0.1:8000 --scenario overview
```

Or, to clean the whole loaded catalog:

```sh
uv run haa-demo clean --url http://127.0.0.1:8000 --all
```

## Shutdown, offline reports, and restart

`docker compose down` retains the PostgreSQL volume. Saved CSV reports work
while both containers are stopped. Restart with `docker compose up --wait`,
then verify before seeding. Startup never seeds or clears data. Ownership
survives removal of local generated files.

```sh
uv run haa-demo generate --all --output workflow-output/offline
```

A one-time reset of the explicitly authorized disposable project development
database is separate from normal seed and clean operations. The parent operator
may run `docker compose down --volumes` in that project, then
`docker compose up --build --wait --wait-timeout 180`. This deletes all its data.
Automated verification uses a randomly named disposable project instead.

## Migrations and upgrades

The startup command runs `alembic upgrade head` on every API container start.
First complete the [pre-upgrade backup](backup-restore.md#daily-schedule-and-upgrades).
After that succeeds, update the source and rebuild with `docker compose up --build --wait`.
To apply migrations explicitly while the API is stopped:

```sh
docker compose stop api
docker compose up -d --wait db
docker compose run --rm --no-deps api alembic upgrade head
docker compose up --wait
```

Keep the PostgreSQL major version fixed for existing volumes. Changing database
major versions requires a PostgreSQL upgrade or dump/restore procedure, not just
an image-tag change. Changing POSTGRES_PASSWORD in `.env` does not change the
password of a user already stored in an initialized database volume.

## Acceptance checks

```sh
# Uses only a randomly named disposable Compose project and example credentials.
uv run python scripts/verify_compose.py

# Full suite uses isolated databases under the supplied maintenance connection.
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost/postgres uv run pytest
uv run mypy src tests migrations scripts
```

The Compose check builds the image, waits for health, runs the operator workflow,
removes containers while preserving its volume, verifies offline reporting,
recreates the deployment, and checks ownership, scoped cleanup, unrelated controls, and reseeding. It finally destroys only
its own randomly named test project's volume. It does not operate on the normal
Compose project. The HTTP/CLI end-to-end test also runs in the normal pytest suite.

Without Docker, `PG_BIN=/path/to/postgresql/bin uv run python scripts/verify_restart.py`
verifies the same workflow using a disposable real PostgreSQL cluster and API
processes, including stopping both during offline reporting. That check does
not substitute for validating the container image and Compose volume lifecycle.

## External measurement responsibility

The external control system classifies acceptability and observation eligibility.
Holding durations accrue during eligible observation regardless of why the
classification changes. Only user actions contribute directional transitions,
using the same model proposal and eligibility captured immediately before the
action. Automated changes, proposal changes, and entering or leaving eligibility
must not invent transitions. Conditions may overlap and inactive models may be
observed when the chosen variant allows it. The analytics service validates and
accumulates supplied counters; it cannot reconstruct or correct those decisions.

Rank colors use tied-group midpoint positions within each report population.
See [manual inspection](manual-testing.md).

## Service logging

The packaged Uvicorn command disables HTTP access logs, including health-check
requests. The local command in the README uses the same setting. Startup,
migration, and shutdown diagnostics remain available through Compose logs.
Unhandled HTTP failures return a generic 500 response. The service reports a
fixed database-unavailable or application-failure message at most once per
category per process, without exception text, tracebacks, request paths,
headers, or submitted values. Check container health and database/schema
readiness when these messages appear. Restarting the process resets these
bounded warnings; logs are not a request history or a failure counter.

The packaged PostgreSQL service suppresses SQL error messages, statements, and
parameter values because database errors can repeat submitted data. Fatal
database diagnostics remain enabled. Use container health and the API's fixed
failure messages to check availability; detailed SQL error logs are unavailable.

Do not enable access logging or add payload logging in a proxy or collector.
Run `uv run python scripts/verify_compose.py` to check synthetic accepted and
rejected requests, payload-free output, health checks, and outage diagnostics
against a disposable packaged deployment.

## Recovery and LAN verification

Follow [backup and recovery](backup-restore.md) to configure the directory,
activate daily backups and restore into an empty deployment. The host owns
storage placement; a separate disk or NAS is not required.

Allow the configured TCP port only from intended collector and administration
addresses and deny other sources. Apply firewall rules to Docker published
traffic: Docker forwarding can bypass ordinary UFW INPUT rules. Use the
mechanism appropriate to the host Docker backend, such as DOCKER-USER with
iptables. Test from an allowed and a denied client before enabling collection.
Keep PostgreSQL unpublished.

After upgrade, check `docker compose ps`, compare saved definitions and CSV
exports, and open reports and ingestion status. Submit a synthetic increment
to a dedicated control, retry its nonce with changed valid counters, and confirm
the CSV remains unchanged and only the duplicate count rises. Only then run
`verify-upgrade` as documented in the backup guide.

Run `uv run pytest tests/test_backup.py tests/test_scheduled_backup.py -q` for
packaged recovery and schedule-command checks. They use disposable Compose
projects and temporary directories, including a separate recovery deployment.
