# 02: Record evidence safely and export it

**What to build:** Submit cumulative aggregate increments for a control-owned model-condition-variant combination, retry them safely, and retrieve exact persisted totals through that control’s CSV export, including under concurrency and after restarts.

**Blocked by:** 01: Define controls and evaluation definitions.

**Status:** ready-for-agent

- [x] Provide POST /controls/{control}/observations with model, condition, variant, and the four evidence-header counter fields. Require all counters as nonnegative integers, reject booleans and fractional values, and require at least one positive increment. Durations-only and transitions-only submissions are valid.
- [x] Use integer milliseconds and integer transition counts, each bounded from zero through 9223372036854775807 in both submitted values and stored totals. Reject invalid inputs with 422 and accumulated overflow with 409, without partial mutation or silent truncation.
- [x] Require Idempotency-Key, scoped to the control. Match normalized dimension identifiers and counters rather than JSON formatting. Return 204 for a successful initial submission or identical replay; return 409 for a changed payload under the same key. Retain successful keys without expiry with the cumulative evidence.
- [x] Apply deduplication and all counter increments in one transaction. Failed validation or unknown dimensions do not consume the key as a success. A key may be used independently under another control.
- [x] Reject unknown dimensions and references to dimensions belonging only to another control with 404 and no mutation. PostgreSQL must also reject aggregate rows violating control ownership, demonstrated with a narrow direct constraint test.
- [x] Do not require directional transition counts to balance or alternate. The external control system measures user actions; automated acceptability changes legitimately affect holding durations without affecting transition counts.
- [x] Export one consistent row per observed model-condition-variant combination for the requested control, sorted deterministically by those identifiers. Export exact decimal integer counters, only the agreed seven columns, all variants, and no zero-filled unobserved combinations.
- [x] Use the spec’s retry example: (900000,100000,9,1) plus an identical replay stays unchanged; a distinct submission of (100000,50000,1,2) produces (1000000,150000,10,3). Conflicting retries leave all totals unchanged.
- [x] Verify through HTTP and CSV with real PostgreSQL that concurrent distinct submissions sum exactly, concurrent identical replays apply once, and counters plus deduplication survive an application/database restart without resetting storage.
- [ ] Test numeric limits, invalid and unknown inputs, control isolation, and exports during updates. Each export must contain a consistent committed view. Reuse the prototype’s transaction concepts only after checking them against this contract.

## Comments

### 2026-10-28 implementation reconciliation

Implementation committed in 4633f45. The latest combined verification passed
37 PostgreSQL-backed tests and strict typechecking. Local Standards and Spec
reviews completed with no outstanding actionable findings.

The earlier model-evaluation prototype was unavailable. Its reference-work
requirement remains unchecked; the implemented behavior was verified against
the current ticket and specification.

The separate real API/PostgreSQL restart check also passed.

CodeRabbit completed a review of tickets 01–03 from ca19e12 through de7865b.
Both findings were addressed, followed by 38 passing PostgreSQL-backed tests
and passing strict typechecking. See [review record](../reviews/01-03-coderabbit.md).
