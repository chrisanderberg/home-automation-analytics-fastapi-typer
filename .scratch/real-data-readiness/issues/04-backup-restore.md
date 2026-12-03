# 04: Backup and restore through a configured directory

**What to build:** Operators can create a complete database backup in a configured directory and restore it into a separate empty deployment.

**Blocked by:** 01: Nonce-only duplicate protection.

**Status:** ready-for-agent

## Acceptance criteria

- [x] Provide documented backup and restore commands using a configured directory. Do not inspect or constrain the underlying disk, partition, mount, NAS, cloud storage, or removable medium.
- [x] Create a consistent complete application-database backup, including definitions, aggregate evidence, nonce protection, seed ownership, reservations, and any persistent application summaries present.
- [x] Failed backup attempts do not appear as usable recovery artifacts or displace a successful recovery point. Report failures without exposing credentials or submitted payloads.
- [x] Restore into a separate empty deployment and document any deployment configuration supplied separately; do not embed real credentials in tracked files.
- [x] Verify restored definitions, aggregate exports, replay protection, ownership, and reservations, then demonstrate continued aggregate collection. Final integrated verification also covers ingestion summaries introduced by ticket 03.
- [x] Exercise actual commands against real PostgreSQL and a temporary backup directory, including an unwritable or unavailable destination and successful recovery. No separate physical storage device is required.
- [x] Inspect backup contents through restoration or equivalent artifact checks to establish absence of prohibited submission counters and fingerprints. Do not add legacy restore compatibility.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.

- 2026-12-02: Implemented in `ba70167`, with follow-up validation and this
  handoff committed together. Prepared base confirmed as `cd877aa`; merged
  integration `65106dd` before final validation. Commands and separate deployment
  configuration are documented in `docs/backup-restore.md`.
- Actual red-green: `uv run pytest tests/test_backup.py -q` first failed because
  the command did not exist, then passed. Final merged run: 2 passed in 37.12s.
  Additional unavailable-database failure/partial-file cleanup check: 1 passed
  in 6.71s. `uv run mypy scripts/database_backup.py tests/test_backup.py` and
  `git diff --check` passed. Tests use disposable Compose projects and volumes,
  actual commands, real HTTP, and restored PostgreSQL column inspection.
- Recovery verified seed ownership through `haa-demo verify`, exact aggregate
  exports, changed-content nonce replay, reserved identifier refusal, and a new
  increment after restore. Complete `pg_dump` includes all database tables.
- Local review against `cd877aa`: Standards 0 findings; Spec 0 findings within
  ticket scope. Corrected the artifact inspection to assert the exact nonce
  columns rather than allow an empty query result. Reviewed atomic publication,
  failure cleanup, private artifact permissions, generic errors, and transactional
  restore. Target API must remain stopped during restore as documented.
- CodeRabbit deferred to parent as instructed, not run here. Ticket 03 summary
  recovery remains part of ticket 06 integrated verification. Scheduling,
  retention, pre-upgrade policy, and status UI remain ticket 05 work. No legacy
  restore conversion or storage topology logic added.

### 2026-12-03 review-fix handoff

- Implementation f245f92 addresses all valid integration review findings.
  Prepared base 72879e1; latest real-data-readiness-integration merge was
  already up to date. Acceptance checkboxes remain satisfied, subject to the
  deployment-host limitations already recorded.
- Pending pre-upgrade recovery artifacts cannot be replaced before verification.
  Restore rejects public routines/types and pgextra schemas. Manual backups use
  the same lock, artifact publication, and success/failure accounting as the
  scheduled command.
- Real disposable Compose command tests: 3 passed in 55.32 seconds.
  Full suite against disposable PostgreSQL 17: 230 passed, two dependency
  warnings, in 211.01 seconds. Full mypy: 52 files passed without ignores.
  git diff --check passed.
- Reproduced the earlier full-suite connection refusal, 229 passed and one
  failure. Fixed the shared HTTP fixture's startup race with a bounded readiness
  wait; cleanup tests then passed 12/12 before the clean full run.
- Local review: no remaining Standards or Spec findings within the fix scope.
  Original CodeRabbit completed with three findings, all addressed as recorded
  in ../review.md. CodeRabbit was not rerun.
- No persistent host timer/firewall changes or household payload history.
  Host timer dispatch and firewall enforcement still require deployment-host
  verification. No PR created; worktree retained for the merger.
- Next action: parent merges this fix branch, then the operator verifies the
  documented timer and firewall on the intended deployment host.
