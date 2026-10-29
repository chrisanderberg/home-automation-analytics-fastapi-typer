# Ticket 06 review and verification

Recorded: 2026-10-29
Baseline: e2b9dee
Reviewed head: 688932c

Local Standards review: 0 findings.
Local Spec review: 0 code findings; Docker deployment verification remains pending.
CodeRabbit CLI: completed with 0 findings.

```sh
coderabbit review --agent --committed --base-commit e2b9dee --config \
  docs/agents/review.md GLOSSARY.md \
  docs/adr/0001-model-performance-scope.md \
  docs/adr/0002-external-cumulative-evidence.md \
  docs/adr/0003-count-only-user-initiated-transitions.md \
  docs/adr/0004-report-from-exported-evidence.md \
  .scratch/model-performance/spec.md \
  .scratch/model-performance/issues/06-run-private-workflow.md
```

## Passed checks

- Full suite: 57 tests, including real PostgreSQL and real HTTP/CLI end-to-end coverage.
- Strict typechecking: src, tests, migrations, and scripts passed.
- Docker Compose v5.6.1: configuration validated with .env.example.
- Native PostgreSQL/API process workflow: two controls, exact exports and report
  expectations, invalid submission, empty export, control isolation, offline
  reports with both processes stopped, and retained evidence/retry protection
  after restarting the same database storage all passed.

## Outstanding acceptance check

No Docker CLI/daemon is available in this workspace. A downloaded standalone
Compose CLI validates configuration but cannot reach unix:///var/run/docker.sock:
`connect: no such file or directory`.

The container image build, Compose readiness, and named-volume lifecycle have
not run. Native process tests do not prove these deployment properties. Ticket
06 remains partially verified rather than complete.

Next action: make Docker Engine and Compose available in this workspace with a
running daemon accessible to the current user, then run:

```sh
uv run python scripts/verify_compose.py
```

This runs a fresh, randomly named disposable test project and removes only its
own volume after verification. Resolve any failures and update the remaining
ticket checkboxes before marking acceptance complete.
