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
docker compose up -d --wait db
python3 scripts/database_backup.py restore backup-REPLACE_WITH_ARTIFACT_ID.dump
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
It creates and removes its own Compose project and volume. Scheduling, retention,
and the backup-status display are covered by a separate implementation ticket.
