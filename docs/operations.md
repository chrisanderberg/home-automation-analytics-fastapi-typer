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

Run this sample on a fresh deployment. It creates `demo-living-room` and
`demo-bedroom` and intentionally stops if those identifiers already exist.
It never deletes an existing control to make room for sample data.

```sh
uv run python scripts/operator_workflow.py seed
uv run python scripts/operator_workflow.py reports
```

For another port, pass `--url http://127.0.0.1:PORT` to the HTTP steps. Pass the
same `--output DIRECTORY` to every step to choose where sample files are saved.

The seed step uses POST requests to create both controls, models X/Y/Z,
conditions occupied/evening, and variants active-only/all-models. It checks the
initial header-only export, rejects a negative-duration submission, then reuses
that submission key successfully. It records 100 acceptable and 100 unacceptable
milliseconds per observed combination with these directional transition counts:

- Z/occupied, active-only: AU=1, UA=9.
- X/occupied, both variants: AU=1, UA=4.
- Y/evening, both variants: AU=2, UA=3.

It saves `workflow-output/evidence.csv`, verifies its exact header and counters,
and verifies that the bedroom export is still empty. The report step executes
the CLI and saves `view.terminal`, `view.details`, `compare.terminal`, and
`compare.details`. Assertions verify standalone Z/X/Y ranks 1/2/3 at 90/80/60%, and
shared X/Y ranks 1/2 on both sides with zero changes. Z is excluded from the
comparison because it is absent from all-models.

Run the commands yourself against the saved export:

```sh
uv run haa-report view workflow-output/evidence.csv active-only
uv run haa-report view workflow-output/evidence.csv active-only --details
uv run haa-report compare workflow-output/evidence.csv active-only all-models
uv run haa-report compare workflow-output/evidence.csv active-only all-models --details
```

For a CLI-only installation, use `pip install .` in a virtual environment.
It installs no service libraries. The workflow helper uses httpx from the
development dependencies; the reporting commands themselves do not.

## Shutdown, offline reports, and restart

```sh
docker compose down
uv run python scripts/operator_workflow.py offline
docker compose up --wait --wait-timeout 180
uv run python scripts/operator_workflow.py verify-restart
```

`down` removes containers and the network but retains the named PostgreSQL
volume. The offline step reruns both report formats while the API and database
containers are absent and compares them with the saved reports. After startup,
verify-restart checks that the export is unchanged, identical submissions remain
no-ops, changed payloads under the same keys return 409, and the other control
remains isolated. Use the same Compose project name on subsequent starts to
reuse its volume; changing the project name selects a different volume.

`docker compose stop` stops containers without removing them. `up --wait`
starts them again. Neither operation destroys stored evidence.

**Intentional data destruction:** `docker compose down --volumes` removes the
project's database volume, including definitions, evidence, and retry keys.
Use it only when you intend to discard that deployment's data. Saved CSV files
on the host remain, but they are not a backup of definitions or retry records.

## Migrations and upgrades

The startup command runs `alembic upgrade head` on every API container start.
After updating the source, rebuild with `docker compose up --build --wait`.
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
recreates the deployment, and checks retry protection. It finally destroys only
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

Rank colors use tied-group midpoint positions within each report's population.
The standalone Z/X/Y population and shared X/Y population can give the same
combination different colors. This is expected; exported counters, scores,
and ranks are unchanged. Saved operator reports remain plain text, including
when FORCE_COLOR is set. Terminal inspection steps and worked tie examples
are in docs/manual-testing.md.
