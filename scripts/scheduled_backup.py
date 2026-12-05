"""Host timer entry point, using the supported complete-database backup command."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
from database_backup import create_backup


def query(statement: str) -> str:
    return subprocess.run(['docker', 'compose', 'exec', '-T', 'db', 'psql', '-U',
                           'analytics', '-d', 'analytics', '-At', '-v', 'ON_ERROR_STOP=1',
                           '-c', statement], check=True, capture_output=True, text=True).stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['daily', 'pre-upgrade', 'verify-upgrade', 'manual'])
    parser.add_argument('--at', help='Controlled UTC clock for disposable deployment checks only')
    args = parser.parse_args(argv)
    now = datetime.fromisoformat(args.at) if args.at else datetime.now(timezone.utc)
    if now.tzinfo is None:
        parser.error('--at requires a timezone')
    now = now.astimezone(timezone.utc)
    # Serialize the timer and manual operation even when the destination is unavailable.
    with Path('.backup-operation.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            state = json.loads(query('SELECT row_to_json(backup_status) FROM backup_status'))
            if args.operation == 'verify-upgrade':
                directory = Path(os.environ['HAA_BACKUP_DIRECTORY']).resolve(strict=True)
                query('UPDATE backup_status SET protected = NULL, protected_pending=false')
                for old in directory.glob('pre-upgrade-*.dump'):
                    old.unlink()
                return 0
            if args.operation == 'pre-upgrade' and state['protected'] and not state['protected_pending']:
                print('Verify the pending upgrade before replacing its recovery point.', file=sys.stderr)
                return 1
            directory = Path(os.environ['HAA_BACKUP_DIRECTORY']).resolve(strict=True)
            if not directory.is_dir() or not os.access(directory, os.R_OK | os.W_OK | os.X_OK):
                raise OSError('Backup directory unavailable')
            if args.operation == 'pre-upgrade' and state['protected']:
                if Path(state['protected']).name != state['protected']:
                    raise ValueError('Invalid protected artifact name')
                protected_artifact = directory / state['protected']
                with protected_artifact.open('rb') as source:
                    subprocess.run(['docker', 'compose', 'exec', '-T', 'db', 'pg_restore',
                                    '--file=/dev/null'], stdin=source, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL, check=True)
                query('UPDATE backup_status SET failed=false, protected_pending=false')
                print(protected_artifact)
                return 0
            if args.operation == 'daily' and not state['failed'] and state['daily_date'] and state['daily_date'] >= now.date().isoformat():
                return 0
            artifact = create_backup(directory)
            destination = directory / (args.operation + '-' + now.strftime('%Y%m%dT%H%M%S%f') + '.dump')
            artifact.rename(destination)
            directory_fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
            assignments = f"last_success='{now.isoformat()}', failed=false"
            if args.operation == 'daily':
                assignments += f", daily_date='{now.date().isoformat()}'"
            elif args.operation == 'pre-upgrade':
                assignments += f", protected='{destination.name}', protected_pending=true"
            query('UPDATE backup_status SET ' + assignments)
            # Only completed artifacts bearing this scheduler's names participate.
            protected = destination.name if args.operation == 'pre-upgrade' else state['protected']
            for old in sorted(directory.glob('daily-*.dump'), reverse=True)[7:]:
                old.unlink()
            for old in directory.glob('pre-upgrade-*.dump'):
                if old.name != protected:
                    old.unlink()
            if args.operation == 'pre-upgrade':
                query('UPDATE backup_status SET protected_pending=false')
            print(destination)
            return 0
        except (OSError, KeyError, ValueError, subprocess.SubprocessError):
            # A status update may have committed before its response was lost.
            # Keep complete dumps; create_backup removes incomplete output.
            try:
                query('UPDATE backup_status SET failed=true' +
                      (', protected_pending=(protected IS NOT NULL)' if args.operation == 'pre-upgrade' else ''))
            except (OSError, subprocess.SubprocessError):
                pass
            print('Backup failed. Check database and configured directory availability.', file=sys.stderr)
            return 1


if __name__ == '__main__':
    sys.exit(main())
