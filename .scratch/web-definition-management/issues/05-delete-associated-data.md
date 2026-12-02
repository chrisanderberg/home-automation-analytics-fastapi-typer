# 05: Explicitly delete definitions with associated data

**What to build:** Operators and API clients can deliberately delete definitions with matching evidence and retry records through the same preview-and-confirm workflow.

**Blocked by:** 04: Delete unused definitions and reserve their identifiers.

**Status:** ready-for-agent

## Acceptance criteria

- [x] The explicit workflow permits evidence-backed deletion for all four definition types while ordinary API deletion retains its existing evidence protection.
- [x] Preview shows the definition type and identifier, affected accumulated evidence-record count, and control child counts where applicable. It distinguishes evidence records from raw events.
- [x] The browser warns that associated data will be deleted and requires typing the identifier before enabling "Delete definition and data". The external-submission reminder remains visible.
- [x] Deleting a model removes its evidence across all conditions and variants within that control; condition and variant deletion use the equivalent matching scope. Unrelated definitions and evidence survive.
- [x] Deleting a control removes its children, evidence, and submission retry records. Child deletion removes only matching submission retry records, preserving unrelated replay and conflict behavior.
- [x] Definition, evidence, and retry-record removal and identifier reservation occur atomically; failed deletion leaves all affected state intact.
- [x] Submissions referencing a deleted definition fail rather than returning remembered success. Reserved identifiers cannot be recreated, including after restart.
- [x] Any affected-state change after preview requires reconfirmation, including new children, new evidence rows, or changed counters with unchanged record counts. Automatic retries cannot silently broaden the confirmed deletion.
- [x] Concurrent submissions and deletion produce atomic outcomes without deleting unconfirmed data. Comparison with the preview occurs within the deletion transaction.
- [x] External API clients can use the same explicit preview-and-confirm contract. Seed ownership protections cannot be bypassed through this workflow.
- [x] Browser tests cover warnings, counts, typed confirmation, cancellation, and reconfirmation after public API writes. Public HTTP tests with real PostgreSQL cover all deletion scopes, retry behavior, reservations, concurrency, rollback, ordinary API protection, and seed restrictions.
- [x] Existing reporting and verified seed cleanup regression checks continue to pass, including clean-and-reseed behavior.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.

- 2026-12-02 completion: Implemented in 8124f11 with seed fixture correction in 43b6c9f, based on integration 5793255. Latest integration was merged and was already an ancestor. The existing preview/confirm routes now return an accumulated evidence-record count and a token covering matching counters and retry records. Confirmation compares that state under the control lock before deleting matching retry records, evidence, definitions, and reserving identifiers in one transaction. Ordinary DELETE still refuses evidence; seed ownership is checked before preview or confirmation.
- Browser confirmation requires the exact identifier for evidence-backed deletion, resets after cancellation, and disables further submission after stale confirmation. A new preview requires closing and reopening the dialog. Counts explicitly distinguish records from raw events.
- Verification: observed red then green at the approved public HTTP/PostgreSQL seam and browser/live-service seam. Focused deletion tests: 14 passed. Initial full suite: 215 passed before the last five cases were added. An expanded run caught a seed fixture setup error, corrected by creating manifest children through the public API. Final full-suite result recorded below. Mypy passed for both changed Python service modules; git diff --check passed.
- Local review: Standards 0 findings; Spec 0 findings, reviewing baseline 5793255 through 43b6c9f. Traced parent locking, replay synchronization, matching scopes, state comparison, transaction rollback, reservations, and seed restrictions. No additional repository coding standards or contributing files were present. CodeRabbit was not requested or run.
- Limitations: failed-operation preservation is exercised through stale confirmations, protected requests, and concurrent submissions. No database failure was injected after SQL mutation. Preview hashing materializes affected evidence and retry rows, so large deletion scopes can consume memory. No PR created; preserve this branch/worktree for integration.
- Final verification: full suite `uv run pytest -q` against real PostgreSQL passed all 220 tests in 141.40 seconds, including browser, reporting, and verified seed cleanup regressions. One existing Starlette TestClient deprecation warning. Focused command `uv run pytest tests/test_deletion.py -q` passed 14 tests; `uv run mypy src/analytics/maintenance.py src/analytics/evidence.py` passed. Tests use the configured TEST_DATABASE_URL. Next action: merge this preserved implementation branch into the integration branch.
