# Readiness integration review

Baseline: 75bff13058cb1778bacbd4eeb116f67fc3702dbe.
Reviewed head: b9482679831bddcd9b1c82a70764825b1f28d92d.

## CodeRabbit

Completed successfully with three findings, one major and two minor. All findings addressed in f245f92; validation is recorded below.

Command: `coderabbit review --agent --committed --base-commit 75bff13058cb1778bacbd4eeb116f67fc3702dbe --config docs/agents/review.md GLOSSARY.md docs/adr/*.md .scratch/real-data-readiness/spec.md .scratch/real-data-readiness/issues/*.md`.

1. minor: Reject public routines before restoring. (scripts/database_backup.py:38).

**Reject public routines before restoring.**

If the target contains only a user-defined function in `public`, both queries return zero. Functions are recorded in `pg_proc`, not `pg_class`. The command therefore restores into a nonempty target instead of rejecting it. ([postgresql.org](https://www.postgresql.org/docs/16/catalog-pg-class.html))

Include user-defined routines and other non-relation objects in the empty-target check. Keep a clean database valid.

2. minor: Match the literal system-schema prefix. (scripts/database_backup.py:38).

**Match the literal system-schema prefix.**

In `LIKE 'pg_%'`, `_` matches any character. A valid user schema such as `pgextra` is therefore excluded from this count. PostgreSQL reserves only names beginning with `pg_`. ([postgresql.org](https://www.postgresql.org/docs/16/functions-matching.html?utm_source=openai))

If `pgextra` contains tables and `public` has no relations, the guard accepts the target and leaves those tables alongside the restored database. Use an exact `pg_` prefix check. Continue excluding actual system schemas.

3. major: A second pre-upgrade run can delete the known-good recovery dump. (scripts/scheduled_backup.py:60).

**A second pre-upgrade run can delete the known-good recovery dump.**

`pre-upgrade` protects its new dump. The retention step then removes unprotected `pre-upgrade-*.dump` files. If an operator runs `pre-upgrade` after a failed upgrade and before `verify-upgrade` succeeds, the earlier dump of the known-good database can be removed. The remaining dump records the changed state, so the restore point is lost.

Retained pre-upgrade artifacts must stay available until `verify-upgrade` passes. The author decides how to meet this requirement, for example by changing protection or by controlling when `pre-upgrade` can run again. The documented failed-upgrade recovery procedure is not in the supplied evidence, so it cannot decide which option is correct.
<!-- coderabbit-global-learning v1 gid=ce6792384689a17c scope=practice -->

## Local review

Standards: zero findings; no documented violations or actionable smells.

Spec: three findings, now addressed in f245f92. Major: repeated pre-upgrade backup loses the protected recovery point. Minor: restore accepts some nonempty targets. These overlap CodeRabbit. Medium: documented manual `database_backup.py backup` succeeds or fails without updating backup_status; only the scheduling wrapper updates it. All documented backup attempts must participate in status accounting, so successful manual backups cannot leave "No successful backup yet" and failures must be visible. See scripts/database_backup.py artifact publication and failure paths versus scheduled_backup.py status accounting.

## Validation gaps

The earlier connection-refused failure was reproduced and fixed by waiting for the test server to listen. All 18 test typing errors were corrected without suppressions. Final verification passed 230 tests and full mypy across 52 files. Host timer activation and firewall enforcement remain deployment-host checks, not completed verification.


## 2026-12-03 fix dispositions

Prepared base was 72879e1. Implementation commit: f245f92.

- CodeRabbit 1 and local restore finding: restore counts public namespace
  dependencies, including routines and types, rather than only relations.
  Actual restore commands reject a public function, enum type, and user schema
  before accepting the cleaned target.
- CodeRabbit 2: system schema exclusion compares the literal first three
  characters to pg_. The pgextra command regression verifies rejection.
- CodeRabbit 3 and local recovery finding: a pending protected artifact blocks
  another pre-upgrade operation until verification. Command tests check refusal,
  unchanged artifact bytes, daily retention, and explicit release.
- Local manual-status finding: the documented manual command enters the same
  locked orchestration as daily backups. One owner publishes artifacts and
  updates status; unrecorded artifacts are removed on publication/status failure.
  Command tests verify manual success clears overdue and manual destination
  failure appears in the status page.
- Fixed all 18 reported typing errors without ignores. Full mypy passes across
  52 files.
- Reproduced the full-suite failure: 229 passed, one connection-refused failure
  in test_clean_partial_registration. Its shared fixture yielded before Uvicorn
  started listening. A bounded startup wait fixes that race; all 12 cleanup
  tests pass afterward. No application request logging was added.
- Packaged backup and schedule checks: 3 passed in 55.32 seconds. The initial
  restore regression failed on accepting a public function. An overlapping
  scheduler run encountered an intermediate edit failure, so it is not evidence
  of a clean red run for the pre-upgrade regression.
- Local review of the fixes against repository criteria found no remaining
  Standards or Spec findings within this scope. The original completed
  CodeRabbit run above remains the only CodeRabbit run; it was not rerun.
- Host timer dispatch and firewall enforcement remain deployment-host checks.
  No persistent host settings or household data were used.

Final full verification: 230 passed, two dependency warnings, in 211.01 seconds
against a new disposable PostgreSQL 17 container. Full mypy passed, 52 files;
git diff --check passed. Integration merge was already up to date.

## 2026-12-03 full-baseline clean rerun

- Reviewed head and zero-result SHA: `dafeb350a2bea75dde79b7520d3eda471915c976`.
- Baseline: `75bff13058cb1778bacbd4eeb116f67fc3702dbe`.
- Command: `coderabbit review --agent --fresh --committed --base-commit 75bff13058cb1778bacbd4eeb116f67fc3702dbe --config docs/agents/review.md GLOSSARY.md docs/adr/*.md .scratch/real-data-readiness/spec.md .scratch/real-data-readiness/issues/*.md`.
- Authentication succeeded. Without a Git remote, the CLI used its free allowance.
- The preceding attempt ended with a recoverable WebSocket connection error,
  not a completed review. This fresh retry exited 0 with `review_completed`,
  `outcome: completed`, and `findings: 0`. No scope narrowing or suppressions.
- Raw outputs remain outside the repository in temporary files named
  `haa-coderabbit-dafeb35-round1.log` and `haa-coderabbit-dafeb35-round2.log`.
- Disposition: no findings to fix, no application changes. Prior verification
  remains 230 passing tests and full mypy across 52 files. Those checks and local
  review were not rerun for this tracker-only handoff. `git diff --check` passed.
- This record is committed after the reviewed SHA and changes only tracker files.
  Acceptance checklists remain reconciled with prior implementation and checks.
  No host timer or firewall changes. Next action: operator verifies timer dispatch
  and firewall enforcement on the deployment host before real collection.
