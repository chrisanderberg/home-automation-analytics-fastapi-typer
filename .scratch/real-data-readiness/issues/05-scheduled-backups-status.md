# 05: Scheduled backups, retention, and visible status

**What to build:** Daily and pre-upgrade backups run through the supported deployment, and operators can see whether backup protection is current.

**Blocked by:** 04: Backup and restore through a configured directory.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Provide daily scheduled backups and an explicit pre-upgrade backup operation using the configured directory and the verified backup mechanism.
- [ ] Retain seven daily backups and protect the latest pre-upgrade backup until upgrade verification. Document how verification releases that protection.
- [ ] Retention and failed attempts must not silently remove a protected pre-upgrade backup or present a partial artifact as successful.
- [ ] The app shows the latest successful backup time and a clear "No successful backup yet" initial state.
- [ ] A failed attempt is visible without erasing the last successful backup time; more than 26 hours without success produces an overdue warning.
- [ ] Status reflects actual backup results, including destination failures, and remains meaningful across service restarts.
- [ ] Test the real scheduling/command path, retention, pre-upgrade protection, and failure handling with controlled time conditions. Browser or HTTP checks establish visible initial, success, failure, and overdue states without waiting a day.
- [ ] Keep the UI minimal and avoid storage-provider integrations or additional backup media requirements.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.
