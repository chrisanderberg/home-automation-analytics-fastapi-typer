# 01: Nonce-only duplicate protection

**What to build:** Operators can retry aggregate submissions using a nonce without double-counting or retaining submission contents.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] The first accepted nonce within a control adds its increments once. Subsequent valid requests with that nonce succeed without adding evidence, regardless of changed contents; remove the changed-payload conflict behavior.
- [ ] Failed first submissions do not consume their nonces. Preserve normal request validation and missing/deleted-definition behavior.
- [ ] Store only nonces and identifiers necessary for deduplication and scoped deletion. Do not retain per-submission counters, payload copies, fingerprints, or timestamps.
- [ ] Nonce persistence and aggregate updates remain atomic under concurrent requests and survive restart.
- [ ] Explicit definition deletion removes matching nonce records while preserving unrelated records and existing identifier reservations and ordinary-delete protections.
- [ ] Adapt synthetic demo seed verification, resume, and cleanup to nonce-only storage without weakening ownership protections or retaining submission contents. Reconcile the relevant seed-verification decision documentation.
- [ ] Update API documentation and a minimal synthetic example to explain increments, nonce scope, successful no-op retries, and applicable errors.
- [ ] Public HTTP tests with real PostgreSQL verify changed-content retries, concurrency, failure rollback, scoped deletion, restart, and seed compatibility. Inspect persisted artifacts to establish absence of prohibited per-submission data.
- [ ] Use fresh prototype schema setup as needed; do not implement legacy-data preservation or historical-backup remediation.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.
