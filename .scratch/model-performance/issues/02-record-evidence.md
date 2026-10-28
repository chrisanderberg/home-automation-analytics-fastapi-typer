# 02: Record evidence safely and export it

**What to build:** Submit cumulative aggregate increments for a control-owned model-condition-variant combination, retry them safely, and retrieve exact persisted totals through that control’s CSV export, including under concurrency and after restarts.

**Blocked by:** 01: Define controls and evaluation definitions.

**Status:** ready-for-agent

- [ ] Provide POST /controls/{control}/observations with model, condition, variant, and the four evidence-header counter fields. Require all counters as nonnegative integers, reject booleans and fractional values, and require at least one positive increment. Durations-only and transitions-only submissions are valid.
- [ ] Use integer milliseconds and integer transition counts, each bounded from zero through 9223372036854775807 in both submitted values and stored totals. Reject invalid inputs with 422 and accumulated overflow with 409, without partial mutation or silent truncation.
- [ ] Require Idempotency-Key, scoped to the control. Match normalized dimension identifiers and counters rather than JSON formatting. Return 204 for a successful initial submission or identical replay; return 409 for a changed payload under the same key. Retain successful keys without expiry with the cumulative evidence.
- [ ] Apply deduplication and all counter increments in one transaction. Failed validation or unknown dimensions do not consume the key as a success. A key may be used independently under another control.
- [ ] Reject unknown dimensions and references to dimensions belonging only to another control with 404 and no mutation. PostgreSQL must also reject aggregate rows violating control ownership, demonstrated with a narrow direct constraint test.
- [ ] Do not require directional transition counts to balance or alternate. The external control system measures user actions; automated acceptability changes legitimately affect holding durations without affecting transition counts.
- [ ] Export one consistent row per observed model-condition-variant combination for the requested control, sorted deterministically by those identifiers. Export exact decimal integer counters, only the agreed seven columns, all variants, and no zero-filled unobserved combinations.
- [ ] Use the spec’s retry example: (900000,100000,9,1) plus an identical replay stays unchanged; a distinct submission of (100000,50000,1,2) produces (1000000,150000,10,3). Conflicting retries leave all totals unchanged.
- [ ] Verify through HTTP and CSV with real PostgreSQL that concurrent distinct submissions sum exactly, concurrent identical replays apply once, and counters plus deduplication survive an application/database restart without resetting storage.
- [ ] Test numeric limits, invalid and unknown inputs, control isolation, and exports during updates. Each export must contain a consistent committed view. Reuse the prototype’s transaction concepts only after checking them against this contract.
