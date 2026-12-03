# 06: Verify and document the complete deployment

**What to build:** Operators have a verified and documented path from fresh LAN deployment through collection, restart, backup, recovery, and subsequent use.

**Blocked by:** 02: Disable request logging; 03: Persistent ingestion status per control; 05: Scheduled backups, retention, and visible status.

**Status:** ready-for-agent

## Acceptance criteria

- [x] Build the current image and start a disposable Compose deployment with fresh schema initialization, database readiness, and functioning health checks.
- [x] Verify synthetic aggregate submission, changed-content nonce replay without double-counting, report display, and the agreed per-control status through the packaged service.
- [x] Restart both application and database processes or containers while retaining the volume; verify aggregates, nonces, definitions, and summaries remain intact.
- [x] Back up the integrated application and restore into a separate empty deployment; verify all persistent state, including ingestion summaries, then continue collection and retry earlier nonces.
- [x] Exercise scheduled and pre-upgrade backup operations and document the verification step that follows an upgrade. Do not add legacy-schema preservation tests.
- [x] Inspect packaged service output and restored artifacts for absence of request logs and prohibited per-submission retention. Use synthetic data, not household event capture.
- [x] Correct outdated integration documentation, including reporting, deletion, increments, nonce-only retries, and API responses. Include one minimal synthetic submission example.
- [x] Document private LAN binding and host-firewall restrictions, complete backup/restore commands, configured-directory ownership and access needs, and pre-upgrade backup and verification. Keep application authentication and public hosting outside scope.
- [x] Verification uses disposable deployments and temporary backup directories and does not require a NAS, another disk, or implementation of Home Assistant or Node-RED flows.
- [x] Record the actual packaged checks and any remaining limitations. Do not substitute unit tests or recreating an application object for full deployment/restart/recovery verification.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.

### 2026-12-03 implementation handoff

- Prepared base confirmed at `f9d7e7be22ba72a3514401799f07750012d3165d`,
  containing tickets 01-05. Latest integration merge before handoff was already
  up to date. This ticket's documentation and acceptance record share the
  implementation commit titled "Document verified deployment and recovery readiness".
- Corrected README deletion and browser-report contracts; retained the minimal
  synthetic increment and nonce-only retry example. Added Docker-aware firewall
  verification, backup-directory account permissions, and backup-before-upgrade
  with explicit post-upgrade checks. Storage remains a host-owned directory.
- Actual packaged check: `uv run python scripts/verify_compose.py` passed,
  building the image, initializing fresh PostgreSQL, checking health and report
  workflow, recreating both containers with retained volume, comparing summaries,
  checking seed ownership and cleanup, and inspecting synthetic request output.
- Actual recovery/schedule checks: `uv run pytest tests/test_backup.py
  tests/test_scheduled_backup.py -q`, 3 passed in 57.22s. Separate empty restore
  preserves exports, summaries, nonce protection, seed ownership and reservations;
  collection continues. Restored nonce columns contain only scope and key.
  Daily/pre-upgrade retention, failures, restart and overdue boundaries pass.
- Full combined `uv run pytest -q` against a disposable PostgreSQL 17 maintenance
  container: 229 passed, 1 failed in 202.22s. Failure was connection refused in
  `tests/test_demo_cleanup.py::test_clean_partial_registration`; immediate isolated
  rerun passed in 0.64s. The full run is not reported as green.
- Full `uv run mypy src tests migrations scripts` found 18 existing test errors
  in test_deletion.py, test_web_configuration.py and test_seed.py: missing types,
  optional dictionary index, HTTP-client helper types, and heterogeneous manifest
  indexing. `uv run mypy src` passed, 20 files. No typing suppressions added.
  `git diff --check` and systemd unit syntax validation passed.
- Timer limit: inspected the documented systemd installation and activation path
  and clarified service-account access. Units were not installed or activated.
  No isolated systemd manager was provisioned; the available manager belongs to
  the actual host. Packaged daily-command tests do not establish calendar dispatch,
  host reboot catch-up, or deployment-host firewall enforcement. Those require
  operator verification on the intended host. No persistent host schedule changed.
- Local review against f9d7e7b: Standards, zero documentation findings remaining;
  Spec, deployment checks above satisfied with the explicit timer and validation
  limits. Corrected deletion-preview documentation to POST during review.
  CodeRabbit was not run here, as instructed; parent performs final review.
- Next action: parent resolves or accepts the combined validation gaps, runs
  CodeRabbit, then operator activates and verifies the documented host timer and
  firewall before collecting real evidence. Worktree preserved; no PR created.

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
