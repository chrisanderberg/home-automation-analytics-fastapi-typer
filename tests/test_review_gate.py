"""Exercise the review command at its CLI boundary with controlled CLI output."""
import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for variable in list(os.environ):
        if variable.startswith('GIT_'):
            monkeypatch.delenv(variable)
    for variable in ('GIT_CONFIG_GLOBAL', 'GIT_CONFIG_SYSTEM'):
        config = tmp_path / variable
        config.write_text('')
        monkeypatch.setenv(variable, str(config))
    external = tmp_path / 'external-rules.md'
    external.write_text('External review instructions.\n')
    root = tmp_path / 'repo'
    root.mkdir()
    (root / 'scripts').mkdir()
    shutil.copy('scripts/review_gate.py', root / 'scripts/review_gate.py')
    (root / '.githooks').mkdir()
    shutil.copy('.githooks/pre-push', root / '.githooks/pre-push')
    (root / 'rules.md').write_text('Review all changes.\n')
    git(root, 'init', '-q')
    git(root, 'config', 'user.name', 'Test Operator')
    git(root, 'config', 'user.email', 'test@example.invalid')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'Baseline')
    base = git(root, 'rev-parse', 'HEAD')
    (root / 'app.txt').write_text('Change\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'Implementation')
    assert gate(root, 'start', '--base', base, '--config', 'rules.md', str(external)).returncode == 0
    return root


def git(root: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(root), *args], text=True).strip()


def gate(root: Path, *args: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(['python3', 'scripts/review_gate.py', *args], cwd=root,
                          env=env, capture_output=True, text=True)


def reviewer(root: Path, events: list[dict[str, object]], exit_code: int = 0) -> dict[str, str]:
    binary = root.parent / 'bin'
    binary.mkdir(exist_ok=True)
    executable = binary / 'coderabbit'
    output = '\n'.join(json.dumps(event) for event in events)
    executable.write_text('#!/usr/bin/env python3\nimport sys, json\nfrom pathlib import Path\nPath(".git/reviewer-args.json").write_text(json.dumps(sys.argv[1:]))\n'
                          + f'print({output!r})\nsys.exit({exit_code})\n')
    executable.chmod(0o755)
    return {**os.environ, 'PATH': str(binary) + os.pathsep + os.environ['PATH']}


def success() -> dict[str, object]:
    return {'type': 'complete', 'status': 'review_completed', 'outcome': 'completed', 'findings': 0}


def test_clean_review_and_push_then_invalidation(repository: Path) -> None:
    root = repository
    assert gate(root, 'check').returncode == 1
    assert gate(root, 'run', env=reviewer(root, [success()])).returncode == 0
    assert gate(root, 'check').returncode == 0
    assert gate(root, 'install-hook').returncode == 0
    assert git(root, 'config', '--get', 'core.hooksPath') == '.githooks'
    head = git(root, 'rev-parse', 'HEAD')
    push = f'refs/heads/main {head} refs/heads/main {"0" * 40}\n'
    assert subprocess.run(['.githooks/pre-push'], cwd=root, input=push, text=True).returncode == 0
    (root / 'app.txt').write_text('Changed after review\n')
    assert gate(root, 'check').returncode == 1
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'Fix')
    assert gate(root, 'check').returncode == 1
    assert gate(root, 'run', env=reviewer(root, [success()])).returncode == 0
    assert gate(root, 'check').returncode == 0
    assert gate(root, 'check', '--revision', head).returncode == 1


@pytest.mark.parametrize('events,code', [
    ([], 0),
    ([{**success(), 'reused': True}], 0),
    ([{'type': 'complete', 'status': 'review_completed', 'outcome': 'completed_with_warnings', 'findings': 0}], 0),
    ([{'type': 'heartbeat', 'status': 'reviewing'}], 0),
    ([{'type': 'complete', 'status': 'review_completed', 'outcome': 'completed', 'findings': 1}], 0),
    ([{'type': 'finding'}, success()], 0),
    ([{'type': 'error'}, success()], 0),
    ([success()], 1),
])
def test_incomplete_or_failed_review_cannot_pass(repository: Path, events: list[dict[str, object]], code: int) -> None:
    assert gate(repository, 'run', env=reviewer(repository, events, code)).returncode == 1
    assert gate(repository, 'check').returncode == 1


def test_scope_cannot_be_narrowed_and_context_changes_invalidate(repository: Path) -> None:
    root = repository
    original_base = json.loads((root / '.git/review-gate/scope.json').read_text())['base']
    narrower = git(root, 'rev-parse', 'HEAD')
    (root / 'app.txt').write_text('Second implementation change\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'Second change')
    assert gate(root, 'start', '--base', narrower, '--config', 'rules.md',
                str(root.parent / 'external-rules.md')).returncode == 1
    assert gate(root, 'run', env=reviewer(root, [success()])).returncode == 0
    arguments = json.loads((root / '.git/reviewer-args.json').read_text())
    assert arguments[arguments.index('--base-commit') + 1] == original_base
    (root / 'rules.md').write_text('Changed context\n')
    git(root, 'add', '.')
    git(root, 'commit', '-qm', 'Context')
    assert gate(root, 'check').returncode == 1


def test_existing_hook_configuration_is_preserved(repository: Path) -> None:
    git(repository, 'config', 'core.hooksPath', 'existing-hooks')
    assert gate(repository, 'install-hook').returncode == 1
    assert git(repository, 'config', '--get', 'core.hooksPath') == 'existing-hooks'


def test_active_default_hooks_are_preserved(repository: Path) -> None:
    hook = repository / '.git/hooks/pre-commit'
    hook.write_text('#!/bin/sh\nexit 0\n')
    hook.chmod(0o755)
    assert gate(repository, 'install-hook').returncode == 1
    result = subprocess.run(['git', 'config', '--get', 'core.hooksPath'], cwd=repository,
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert hook.exists()


def test_external_context_change_invalidates_same_revision(repository: Path) -> None:
    assert gate(repository, 'run', env=reviewer(repository, [success()])).returncode == 0
    head = git(repository, 'rev-parse', 'HEAD')
    (repository.parent / 'external-rules.md').write_text('Changed external review instructions.\n')
    assert git(repository, 'rev-parse', 'HEAD') == head
    assert git(repository, 'status', '--porcelain') == ''
    result = gate(repository, 'check')
    assert result.returncode == 1 and 'stale' in result.stderr
