# Database backup and recovery

Run these commands from the repository root with Python 3 and Docker Compose.
Supply `POSTGRES_PASSWORD` and any `COMPOSE_PROJECT_NAME` as for the running
deployment. Export `HAA_BACKUP_DIRECTORY` to an existing directory writable by
the operator. The command reads this environment variable, not the Compose
`.env` file. Storage placement and mounting are host concerns.

```sh
export HAA_BACKUP_DIRECTORY=/path/to/backups
python3 scripts/database_backup.py backup
```

The command prints the completed artifact path. PostgreSQL `pg_dump` takes a
consistent snapshot of the entire database, including definitions, accumulated
evidence, nonces, summaries, seed ownership, reservations, and migration state.
Collection may continue during backup. Files have private permissions and unique
names. A failed dump is removed; an interrupted process may leave a hidden
`.incomplete-*` file, which is not a recovery point. Existing backups are preserved.
Copy and protect deployment configuration separately: the Compose file, image
or source revision, password configuration, bind address, and port. Credentials
are not included in the database dump. Keep recovery artifacts private.

Restore using the same application revision into a separate Compose project
with a fresh volume. Keep its API stopped until restoration completes. Supply
its password configuration separately. Only use trusted artifacts.

```sh
export COMPOSE_PROJECT_NAME=analytics-recovery
docker compose up -d --wait db &&
python3 scripts/database_backup.py restore backup-REPLACE_WITH_ARTIFACT_ID.dump &&
docker compose up -d --wait api
```

Restore refuses a database with application objects. PostgreSQL restores in one
transaction so errors roll back the restore. Do not start another process that
initializes or writes the target while restoring. No legacy schema conversion
is provided. Choose a different `HAA_PORT` if the original API is still running.
Verify definitions and aggregate exports, nonce replay, seed verification and
reserved identities before directing collectors to the recovered deployment.
Then submit a new aggregate increment and check the export again.

Run the disposable command test with `uv run pytest tests/test_backup.py -q`.
It creates and removes its own Compose project and volume.

## Daily schedule and upgrades

Install the supplied systemd timer on the Compose host. Python 3 and Docker
Compose must be available to its service account. Edit the service's
WorkingDirectory, EnvironmentFile and ExecStart paths to the checkout location.
Put HAA_BACKUP_DIRECTORY and the running deployment's Compose settings in the
private environment file. Use an absolute backup-directory path and restrict
the environment file to the service account.

The supplied system service runs as root unless you set User=. Its account
needs Docker socket access, read access to the checkout and environment file,
and write/search access to the backup directory and checkout for the lock.
Create the destination beforehand with private permissions, for example
`install -d -m 700 /path/to/backups`. Docker socket access grants host privileges.

Copy deploy/haa-backup.service and deploy/haa-backup.timer into
/etc/systemd/system, then run:

```sh
sudo systemctl daemon-reload
sudo systemctl enable --now haa-backup.timer
sudo systemctl start haa-backup.service
systemctl list-timers haa-backup.timer
```

The hourly timer invokes the actual daily command. A successful UTC day is
skipped; failed days retry on the next invocation. The persistent timer catches
a missed run after the host starts. Run all operations from the same checkout
so its lock serializes timer and manual commands. Keep seven completed daily
artifacts. Manual database_backup.py artifacts are outside this retention policy. Operators
must remove unwanted `manual-*.dump` files from the configured directory to
keep space available for daily backups.

Before changing the running revision:

```sh
python3 scripts/scheduled_backup.py pre-upgrade
```

Proceed only if that command succeeds. Its latest completed artifact is protected
from daily retention. A failed replacement leaves the previous recovery point.
If recording backup status fails, the command retains the complete dump because
the database may have committed before its response was lost. Treat the command
as failed until database status and the artifact are checked; a leftover dump
alone does not establish a successful backup operation. Rerun `pre-upgrade`
after a failed attempt to validate and reuse its protected dump. This does not
advance the last-success timestamp or create a newer recovery point. A
missing or invalid dump still fails. Unresolved pre-upgrade publication has its
own persistent status and warning; routine backup success cannot clear it. A
successful pending operation cannot be replaced until explicitly released.
After verifying deployment health, definitions, reports, collection and nonce
replay, explicitly release protection and remove pre-upgrade artifacts:

```sh
python3 scripts/scheduled_backup.py verify-upgrade
```

The configuration page links to Backup status. It shows the latest successful
time, failed attempts without erasing that time, and an overdue warning after
26 hours. With no success it says "No successful backup yet"; after 26 hours
from initialization it also warns. The fixed-size summary lives in PostgreSQL
and survives service restarts. It describes recorded attempts, not continuous
storage monitoring. Check host timer failures in systemd if the database itself
is unavailable. No payloads or request histories are added.

Run `uv run pytest tests/test_scheduled_backup.py -q` for disposable Compose
checks. The command's `--at` clock is only for controlled disposable tests;
omit it in operator use.

A pending pre-upgrade backup blocks another pre-upgrade attempt until
verification releases it. After a failed upgrade, recover using that protected
artifact before verifying. Manual backups use the same serialized status
accounting as scheduled backups; failures preserve the last successful time.
