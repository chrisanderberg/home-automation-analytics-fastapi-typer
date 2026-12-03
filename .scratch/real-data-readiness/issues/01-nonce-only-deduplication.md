# 01: Nonce-only duplicate protection

**What to build:** Operators can retry aggregate submissions using a nonce without double-counting or retaining submission contents.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] The first accepted nonce within a control adds its increments once. Subsequent valid requests with that nonce succeed without adding evidence, regardless of changed contents; remove the changed-payload conflict behavior.
- [x] Failed first submissions do not consume their nonces. Preserve normal request validation and missing/deleted-definition behavior.
- [x] Store only nonces and identifiers necessary for deduplication and scoped deletion. Do not retain per-submission counters, payload copies, fingerprints, or timestamps.
- [x] Nonce persistence and aggregate updates remain atomic under concurrent requests and survive restart.
- [x] Explicit definition deletion removes matching nonce records while preserving unrelated records and existing identifier reservations and ordinary-delete protections.
- [x] Adapt synthetic demo seed verification, resume, and cleanup to nonce-only storage without weakening ownership protections or retaining submission contents. Reconcile the relevant seed-verification decision documentation.
- [x] Update API documentation and a minimal synthetic example to explain increments, nonce scope, successful no-op retries, and applicable errors.
- [x] Public HTTP tests with real PostgreSQL verify changed-content retries, concurrency, failure rollback, scoped deletion, restart, and seed compatibility. Inspect persisted artifacts to establish absence of prohibited per-submission data.
- [x] Use fresh prototype schema setup as needed; do not implement legacy-data preservation or historical-backup remediation.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.


- 2026-12-02: Implemented in e1f7cb2, based on integration 75bff13.
  Red-green evidence: changed-counter retry test failed with 409 before the
  implementation, then passed with 204 and unchanged exported totals.
  Prior agent reported verification against real PostgreSQL using isolated databases. Focused
  evidence/deletion tests: 31 passed; evidence/seed/maintenance: 38 passed;
  packaged demo-service tests: 12 passed, including process restart and
  resume; broad non-browser suite: 169 passed. Mypy passed for all 19 source
  files; git diff --check passed.
  Prior agent reported local review against 75bff13: Standards 0 findings, Spec 0 findings.
  Reviewed atomic nonce/evidence transaction, validation before replay,
  parent-before-child lock ordering, scoped deletion, rollback, seed ownership
  and expected aggregate checks. CodeRabbit deferred to the parent's final
  review as instructed.
  Fresh schema only; existing disposable databases must be recreated.
  Synthetic manifests remain fixture definitions; nonce records contain no
  counters, fingerprints, payload copies, or timestamps. Seed verification
  cannot distinguish different inputs producing identical aggregate totals
  and nonce scopes, as documented in ADR 0006.

- 2026-12-02: Resumed from prepared integration base 75bff13 and fast-forwarded
  implementation e1f7cb2. Copied the inspected ticket changes while preserving
  the original worktree. Latest local integration remains 75bff13; merging it
  reported already up to date. Confirmed the test database container is running
  on localhost port 55439. Inspected the implementation and ADR reconciliation;
  no code changes were needed. Git diff --check passed. Tests and mypy above
  are prior-agent results, not reruns. No further tests were needed for this
  ticket-only handoff. CodeRabbit remains deferred to parent integration review.
  Next action: merge this branch into integration and run the final review.
