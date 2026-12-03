# Readiness integration review

Baseline: 75bff13058cb1778bacbd4eeb116f67fc3702dbe.
Reviewed head: b9482679831bddcd9b1c82a70764825b1f28d92d.

## CodeRabbit

Completed successfully with three findings, one major and two minor. Dispositions pending.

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

Spec: three findings, all require disposition. Major: repeated pre-upgrade backup loses the protected recovery point. Minor: restore accepts some nonempty targets. These overlap CodeRabbit. Medium: documented manual `database_backup.py backup` succeeds or fails without updating backup_status; only the scheduling wrapper updates it. All documented backup attempts must participate in status accounting, so successful manual backups cannot leave "No successful backup yet" and failures must be visible. See scripts/database_backup.py artifact publication and failure paths versus scheduled_backup.py status accounting.

## Validation gaps

Full suite reported 229 passed and one connection-refused failure in test_clean_partial_registration, whose isolated rerun passed. Full mypy reports 18 test typing errors; source checks pass. Final fixes should establish a green combined run and fix test typing without suppression. Host timer activation and firewall enforcement remain deployment-host checks, not completed verification.
