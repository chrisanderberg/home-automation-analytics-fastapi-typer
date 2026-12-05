"""Verify warning-free CodeRabbit completion for the current Git tree.

Only outcome=completed with zero findings qualifies. Warning-level completions
remain blocked even if the CLI reports no unreviewed files.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any


def git(*args: str) -> str:
    return subprocess.check_output(['git', *args], text=True).strip()


def clean() -> None:
    if git('status', '--porcelain', '--untracked-files=all'):
        raise ValueError('Commit or remove pending changes before review or handoff.')


def digest(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def context(paths: list[str]) -> dict[str, str]:
    return {path: digest(path) for path in paths}


def write(path: Path, data: dict[str, Any]) -> None:
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(data, indent=2) + '\n')
    temporary.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    start = commands.add_parser('start', help='Pin scope once before the local review.')
    start.add_argument('--base', required=True)
    start.add_argument('--config', nargs='+', required=True)
    commands.add_parser('run', help='Run a fresh CodeRabbit review after local review/fixes.')
    check = commands.add_parser('check', help='Require a completed clean review of current content.')
    check.add_argument('--revision', default='HEAD')
    commands.add_parser('install-hook', help='Enable the repository pre-push guard.')
    args = parser.parse_args()
    try:
        root = Path(git('rev-parse', '--show-toplevel'))
        if Path.cwd().resolve() != root.resolve():
            raise ValueError('Run from the repository root.')
        # Worktree-local evidence prevents unrelated task scopes overwriting one another.
        directory = Path(git('rev-parse', '--absolute-git-dir')) / 'review-gate'
        directory.mkdir(exist_ok=True)
        plan_path, receipt_path = directory / 'scope.json', directory / 'clean.json'
        if args.command == 'install-hook':
            existing = subprocess.run(['git', 'config', '--get', 'core.hooksPath'], capture_output=True, text=True)
            if existing.stdout.strip() not in ('', '.githooks'):
                raise ValueError('An existing hooksPath is configured; integrate the guard into it explicitly.')
            if not existing.stdout.strip():
                hooks = Path(git('rev-parse', '--git-path', 'hooks'))
                if hooks.is_dir() and any(path.is_file() and not path.name.endswith('.sample')
                                          and os.access(path, os.X_OK) for path in hooks.iterdir()):
                    raise ValueError('Active default hooks exist; integrate the review guard explicitly.')
            if not Path('.githooks/pre-push').is_file():
                raise ValueError('Missing repository pre-push hook.')
            subprocess.run(['git', 'config', 'core.hooksPath', '.githooks'], check=True)
            print('Enabled pre-push review gate.')
            return 0
        clean()
        if args.command == 'start':
            base = git('rev-parse', '--verify', args.base + '^{commit}')
            if subprocess.run(['git', 'merge-base', '--is-ancestor', base, 'HEAD']).returncode:
                raise ValueError('Review baseline must be an ancestor of HEAD.')
            paths = list(dict.fromkeys(args.config))
            context(paths)  # Verify every instruction file exists.
            plan = {'base': base, 'config': paths}
            if plan_path.exists() and json.loads(plan_path.read_text()) != plan:
                raise ValueError('Scope already pinned. Keep its baseline and config for every rerun; start a new task in a new worktree.')
            write(plan_path, plan)
            print('Pinned review baseline ' + base)
            return 0
        if not plan_path.exists():
            raise ValueError('No review scope. Run start with the task baseline and review instructions.')
        plan = json.loads(plan_path.read_text())
        base = plan['base']
        if subprocess.run(['git', 'merge-base', '--is-ancestor', base, 'HEAD']).returncode:
            raise ValueError('Pinned baseline is no longer an ancestor of HEAD.')
        head = git('rev-parse', 'HEAD')
        tree = git('rev-parse', 'HEAD^{tree}')
        instructions = context(plan['config'])
        if args.command == 'check':
            if not receipt_path.exists():
                raise ValueError('No completed zero-finding CodeRabbit review.')
            receipt = json.loads(receipt_path.read_text())
            revision = git('rev-parse', '--verify', args.revision + '^{commit}')
            if revision != head:
                raise ValueError('Push only the checked HEAD; review other revisions separately.')
            if (receipt.get('base') != base or receipt.get('tree') != tree
                    or receipt.get('instructions') != instructions or receipt.get('findings') != 0):
                raise ValueError('Review evidence is stale. Rerun CodeRabbit on the current content.')
            log = directory / receipt['log']
            if digest(str(log)) != receipt['log_sha256']:
                raise ValueError('Review output changed; rerun CodeRabbit.')
            if not completed_clean(log):
                raise ValueError('Review output does not establish zero findings.')
            print('Review gate passed; zero findings at ' + receipt['head'])
            return 0
        if not git('diff', '--name-only', base + '...HEAD'):
            raise ValueError('Review scope is empty; no clean review can be established.')
        receipt_path.unlink(missing_ok=True)
        number = len(list(directory.glob('round-*.jsonl'))) + 1
        log = directory / f'round-{number}.jsonl'
        command = ['coderabbit', 'review', '--agent', '--fresh', '--committed',
                   '--base-commit', base, '--config', *plan['config']]
        print('Running ' + ' '.join(command), flush=True)
        with log.open('w') as output, subprocess.Popen(
                command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1) as process:
            assert process.stdout is not None
            for line in process.stdout:
                output.write(line)
                output.flush()
                print(line, end='', flush=True)
            returncode = process.wait()
        clean()
        if head != git('rev-parse', 'HEAD') or instructions != context(plan['config']):
            raise ValueError('Repository or review context changed during the run; rerun.')
        if returncode != 0 or not completed_clean(log):
            raise ValueError(f'Review requires warning-free outcome=completed and zero findings. Output: {log}')
        write(receipt_path, {'base': base, 'head': head, 'tree': tree,
                            'instructions': instructions, 'findings': 0,
                            'command': command, 'log': log.name,
                            'log_sha256': digest(str(log))})
        print('Recorded zero-finding review for ' + head)
        return 0
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, TypeError) as error:
        print(f'Review gate blocked: {error}', file=sys.stderr)
        return 1


def completed_clean(log: Path) -> bool:
    events = []
    for line in log.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    completions = [event for event in events if event.get('type') == 'complete']
    return (len(completions) == 1
            and completions[0].get('status') == 'review_completed'
            and completions[0].get('outcome') == 'completed'
            and completions[0].get('reused', False) is False
            and type(completions[0].get('findings')) is int
            and completions[0]['findings'] == 0
            and not any(event.get('type') in ('error', 'finding') for event in events))


if __name__ == '__main__':
    sys.exit(main())
