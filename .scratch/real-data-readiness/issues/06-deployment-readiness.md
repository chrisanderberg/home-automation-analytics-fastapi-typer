# 06: Verify and document the complete deployment

**What to build:** Operators have a verified and documented path from fresh LAN deployment through collection, restart, backup, recovery, and subsequent use.

**Blocked by:** 02: Disable request logging; 03: Persistent ingestion status per control; 05: Scheduled backups, retention, and visible status.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Build the current image and start a disposable Compose deployment with fresh schema initialization, database readiness, and functioning health checks.
- [ ] Verify synthetic aggregate submission, changed-content nonce replay without double-counting, report display, and the agreed per-control status through the packaged service.
- [ ] Restart both application and database processes or containers while retaining the volume; verify aggregates, nonces, definitions, and summaries remain intact.
- [ ] Back up the integrated application and restore into a separate empty deployment; verify all persistent state, including ingestion summaries, then continue collection and retry earlier nonces.
- [ ] Exercise scheduled and pre-upgrade backup operations and document the verification step that follows an upgrade. Do not add legacy-schema preservation tests.
- [ ] Inspect packaged service output and restored artifacts for absence of request logs and prohibited per-submission retention. Use synthetic data, not household event capture.
- [ ] Correct outdated integration documentation, including reporting, deletion, increments, nonce-only retries, and API responses. Include one minimal synthetic submission example.
- [ ] Document private LAN binding and host-firewall restrictions, complete backup/restore commands, configured-directory ownership and access needs, and pre-upgrade backup and verification. Keep application authentication and public hosting outside scope.
- [ ] Verification uses disposable deployments and temporary backup directories and does not require a NAS, another disk, or implementation of Home Assistant or Node-RED flows.
- [ ] Record the actual packaged checks and any remaining limitations. Do not substitute unit tests or recreating an application object for full deployment/restart/recovery verification.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.
