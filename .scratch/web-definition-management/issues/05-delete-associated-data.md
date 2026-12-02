# 05: Explicitly delete definitions with associated data

**What to build:** Operators and API clients can deliberately delete definitions with matching evidence and retry records through the same preview-and-confirm workflow.

**Blocked by:** 04: Delete unused definitions and reserve their identifiers.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] The explicit workflow permits evidence-backed deletion for all four definition types while ordinary API deletion retains its existing evidence protection.
- [ ] Preview shows the definition type and identifier, affected accumulated evidence-record count, and control child counts where applicable. It distinguishes evidence records from raw events.
- [ ] The browser warns that associated data will be deleted and requires typing the identifier before enabling "Delete definition and data". The external-submission reminder remains visible.
- [ ] Deleting a model removes its evidence across all conditions and variants within that control; condition and variant deletion use the equivalent matching scope. Unrelated definitions and evidence survive.
- [ ] Deleting a control removes its children, evidence, and submission retry records. Child deletion removes only matching submission retry records, preserving unrelated replay and conflict behavior.
- [ ] Definition, evidence, and retry-record removal and identifier reservation occur atomically; failed deletion leaves all affected state intact.
- [ ] Submissions referencing a deleted definition fail rather than returning remembered success. Reserved identifiers cannot be recreated, including after restart.
- [ ] Any affected-state change after preview requires reconfirmation, including new children, new evidence rows, or changed counters with unchanged record counts. Automatic retries cannot silently broaden the confirmed deletion.
- [ ] Concurrent submissions and deletion produce atomic outcomes without deleting unconfirmed data. Comparison with the preview occurs within the deletion transaction.
- [ ] External API clients can use the same explicit preview-and-confirm contract. Seed ownership protections cannot be bypassed through this workflow.
- [ ] Browser tests cover warnings, counts, typed confirmation, cancellation, and reconfirmation after public API writes. Public HTTP tests with real PostgreSQL cover all deletion scopes, retry behavior, reservations, concurrency, rollback, ordinary API protection, and seed restrictions.
- [ ] Existing reporting and verified seed cleanup regression checks continue to pass, including clean-and-reseed behavior.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.
