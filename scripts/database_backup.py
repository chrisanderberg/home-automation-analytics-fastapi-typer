"""Complete database recovery through the configured Compose deployment."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from uuid import uuid4


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=['backup', 'restore'])
    parser.add_argument('artifact', nargs='?')
    args = parser.parse_args()
    temporary: Path | None = None
    compose = ['docker', 'compose', 'exec', '-T', 'db']
    try:
        directory = Path(os.environ['HAA_BACKUP_DIRECTORY']).resolve(strict=True)
        if args.operation == 'backup':
            with tempfile.NamedTemporaryFile(dir=directory, prefix='.incomplete-', delete=False) as output:
                temporary = Path(output.name)
                subprocess.run(compose + ['pg_dump', '-U', 'analytics', '-d', 'analytics',
                                          '--format=custom', '--no-owner', '--no-acl'],
                               stdout=output, stderr=subprocess.DEVNULL, check=True)
                output.flush()
                os.fsync(output.fileno())
            artifact = directory / f'backup-{uuid4().hex}.dump'
            temporary.rename(artifact)
            temporary = None
            print(artifact)
        else:
            if not args.artifact or Path(args.artifact).name != args.artifact:
                raise ValueError('Expected artifact filename')
            artifact = directory / args.artifact
            # Stop the target API before invoking restore. An initialized schema is not empty.
            result = subprocess.run(compose + ['psql', '-U', 'analytics', '-d', 'analytics', '-Atc',
                "SELECT count(*) FROM pg_namespace WHERE nspname NOT IN ('public', 'information_schema') AND nspname NOT LIKE 'pg_%'; SELECT count(*) FROM pg_class WHERE relnamespace = 'public'::regnamespace"],
                capture_output=True, check=True)
            if result.stdout.strip() != b'0\n0':
                raise ValueError('Target is not empty')
            with artifact.open('rb') as source:
                subprocess.run(compose + ['pg_restore', '-U', 'analytics', '-d', 'analytics',
                    '--single-transaction', '--exit-on-error', '--no-owner', '--no-acl'],
                    stdin=source, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            print('Restore complete')
        return 0
    except (OSError, KeyError, ValueError, subprocess.SubprocessError):
        print('Database operation failed. Check the configured directory, database availability, artifact, and empty restore target.', file=sys.stderr)
        return 1
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    sys.exit(main())
