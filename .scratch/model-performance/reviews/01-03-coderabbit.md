# CodeRabbit review of tickets 01–03

Date: 2026-10-28
Baseline: ca19e12
Reviewed head: de7865b
Result: completed, two findings. CLI exited 0 with review_completed.

Command:

```sh
coderabbit review --agent --committed --base-commit ca19e12 --config \
  docs/agents/review.md GLOSSARY.md \
  docs/adr/0001-model-performance-scope.md \
  docs/adr/0002-external-cumulative-evidence.md \
  docs/adr/0003-count-only-user-initiated-transitions.md \
  docs/adr/0004-report-from-exported-evidence.md \
  .scratch/model-performance/spec.md \
  .scratch/model-performance/issues/01-define-controls.md \
  .scratch/model-performance/issues/02-record-evidence.md \
  .scratch/model-performance/issues/03-maintain-definitions.md
```

The CLI used its free allowance because this repository has no Git remote.
Authentication and connectivity diagnostics passed. This was a completed local
CodeRabbit CLI review, not a hosted PR review.

## Standards

One trivial judgement call: duplicated definition-table allow-list. Addressed
by sharing DEFINITION_TABLES with the definition schema in analytics/definitions.py.

## Spec

One minor issue: CSV ordering depended on PostgreSQL's default collation.
Reproduced through the HTTP API against a fresh database using the en-US ICU
locale. The test failed before the fix and passed afterward. CSV export and
definition-list queries now use explicit C collation for portable byte ordering.

## Verification and remaining work

After both fixes, all 38 PostgreSQL-backed tests and strict typechecking passed.
The fixes were not submitted for a second CodeRabbit review. No outstanding
findings remain from this run. Earlier prototype reference material remains
unavailable, as recorded in tickets 01 and 02.

Next implementation task: ticket 04, Rank model-condition combinations from CSV.
