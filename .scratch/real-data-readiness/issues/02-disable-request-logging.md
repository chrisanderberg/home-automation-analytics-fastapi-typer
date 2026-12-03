# 02: Disable request logging

**What to build:** The packaged service operates without per-request access histories or payload-bearing operational diagnostics.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Disable default HTTP access logging in the supported container deployment.
- [ ] Operational startup and failure diagnostics remain usable without submitted payloads or individual user-action details.
- [ ] Synthetic successful and rejected requests produce no per-request access records in captured service output and do not expose submitted payloads.
- [ ] Document the logging behavior and preserve deployment health checks without introducing a request timeline, diagnostic event journal, or alternate payload logger.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.
