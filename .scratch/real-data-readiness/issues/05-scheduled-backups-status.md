# 05: Scheduled backups, retention, and visible status

**What to build:** Daily and pre-upgrade backups run through the supported deployment, and operators can see whether backup protection is current.

**Blocked by:** 04: Backup and restore through a configured directory.

**Status:** ready-for-agent

## Acceptance criteria

- [x] Provide daily scheduled backups and an explicit pre-upgrade backup operation using the configured directory and the verified backup mechanism.
- [x] Retain seven daily backups and protect the latest pre-upgrade backup until upgrade verification. Document how verification releases that protection.
- [x] Retention and failed attempts must not silently remove a protected pre-upgrade backup or present a partial artifact as successful.
- [x] The app shows the latest successful backup time and a clear "No successful backup yet" initial state.
- [x] A failed attempt is visible without erasing the last successful backup time; more than 26 hours without success produces an overdue warning.
- [x] Status reflects actual backup results, including destination failures, and remains meaningful across service restarts.
- [x] Test the real scheduling/command path, retention, pre-upgrade protection, and failure handling with controlled time conditions. Browser or HTTP checks establish visible initial, success, failure, and overdue states without waiting a day.
- [x] Keep the UI minimal and avoid storage-provider integrations or additional backup media requirements.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.

- 2026-12-03: Implemented in e78cb63649c1b2895200d67a64c3eb7517dc6db7,
  based on integration 8dcf5497f20b4ba169a26fc22197a70cc2c38b82.
  Carried forward the prior agent's scheduler and command test without changing
  its original worktree. Added the schema-backed fixed-size status summary,
  configuration-page status link, hourly systemd timer invoking the daily gate,
  seven-daily retention, explicit pre-upgrade protection release, and operator docs.
  No payload or request history is introduced.
- TDD evidence: initial status returned 404 before implementation; the first
  packaged slice then passed. The extended command test failed on unreleased
  pre-upgrade artifacts, then passed after explicit verification cleanup. A
  same-day missing-destination test failed because the daily gate skipped the
  check, then passed after destination validation moved ahead of the gate.
  Controlled backup times check overdue at 26 hours minus/plus one minute.
  Actual Compose app/database restart preserves the failed state and last success.
- Local review: baseline 8dcf549 through e78cb63. Standards: zero remaining
  findings against repository criteria. Spec: zero remaining implementation
  findings; fixed the same-day destination failure case during review.
  Review performed locally without subagents, as requested.
- CodeRabbit: deferred to the parent, not run here. Verification limitation:
  systemd units were syntax-validated, but the timer was not installed or
  activated on this host. The packaged daily command itself ran against real
  PostgreSQL through Docker Compose. Operator activation follows
  docs/backup-restore.md. No storage-provider integration is required.
- Final checks: uv run pytest tests/test_scheduled_backup.py tests/test_backup.py
  -q passed, 3 tests. uv run mypy src scripts/scheduled_backup.py
  tests/test_scheduled_backup.py migrations/versions/0006_backup_status.py passed,
  23 source files. systemd-analyze verify deploy/haa-backup.service
  deploy/haa-backup.timer and git diff --check passed. An intermediate combined
  run caught an indentation error during an edit; it was fixed before these
  final passing checks. Latest integration merge reported already up to date.
  Next action: parent runs CodeRabbit against this implementation and integrates
  the branch; operator installs the documented timer on the deployment host.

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
