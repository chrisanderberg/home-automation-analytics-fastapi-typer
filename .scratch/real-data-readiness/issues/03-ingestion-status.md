# 03: Persistent ingestion status per control

**What to build:** Operators can see whether new aggregate evidence is arriving for each control without retaining a submission history.

**Blocked by:** 01: Nonce-only duplicate protection.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Expose and display only the agreed per-control ingestion summaries: latest receipt of committed new evidence, accepted-new-submission count, and ignored-duplicate count.
- [ ] A new accepted submission updates its evidence, nonce, and summary consistently. A valid duplicate increments only the duplicate count and does not refresh the new-evidence receipt time.
- [ ] Failed submissions do not appear as accepted evidence; concurrent duplicate requests cannot double-count acceptance.
- [ ] Display a clear initial state before a control receives evidence. Label receipt time as service acceptance rather than household action time.
- [ ] Summaries persist across app and database restarts and remain isolated between controls.
- [ ] Do not add rejection histories, per-submission timestamps, payloads, fingerprints, timelines, or extra ingestion metrics.
- [ ] Browser and public HTTP tests with real PostgreSQL cover initial states, acceptance, changed-content replay, failures, isolation, concurrency, and summary persistence. Use independent expected aggregate values.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.
