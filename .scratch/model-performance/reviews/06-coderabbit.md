# Ticket 06 review and verification

Recorded: 2026-10-29
Baseline: e2b9dee
Reviewed head: 688932c

Local Standards review: 0 findings.
Local Spec review: 0 code findings; the deployment verification gap was subsequently closed below.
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

## Docker acceptance completed

On 2026-10-29, installed Ubuntu Docker Engine 29.1.3 and Compose 2.40.3,
enabled the daemon, and added the local operator to the docker group. The original session
needed refreshed group membership, so the acceptance command was run as:

```sh
sudo -u "$(id -un)" -- .venv/bin/python scripts/verify_compose.py
```

The command exited 0 and reported all checks passed:

- Container image build, database readiness, migrations, and API health.
- Two-control configuration, invalid input, exact export, and isolation.
- Terminal/CSV rankings and shared-population comparison.
- Identical saved reports with the deployment removed.
- Retained evidence and retry protection after recreating containers with the
  existing named PostgreSQL volume.

Only the randomly named acceptance project and its volume were removed at the
end. No application changes were needed after review. There are no remaining
deployment verification gaps; ticket 06 is accepted.
