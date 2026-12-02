# 04: Delete unused definitions and reserve their identifiers

**What to build:** Operators can preview and confirm deletion of unused definitions, while deleted identifiers stay reserved and definitions with evidence remain protected.

**Blocked by:** 02: Create and browse models, conditions, and evaluation variants.

**Status:** ready-for-agent

## Acceptance criteria

- [x] All four definition types offer simple deletion confirmation identifying type and identifier; a control preview also shows child counts. Cancellation makes no changes.
- [x] Confirmation reminds operators to stop or update external submissions, since deletion does not stop external automation.
- [x] Confirmed deletion of an unused control removes its children atomically. Deleting an unused child preserves other definitions. Failed deletion leaves all affected state intact.
- [x] The preview-and-confirm workflow validates affected state atomically. New children or arriving evidence invalidate the preview and require a fresh decision; evidence-backed deletion remains unavailable until ticket 05.
- [x] Definition deletion permanently reserves identifiers in their original scope, including ordinary API deletion. Creation rejects reserved identifiers with actionable feedback; unrelated control and collection scopes remain usable.
- [x] Reservations persist across restart. The schema migration preserves existing definitions, evidence, retry records, and seed ownership when upgrading from the prior schema.
- [x] Both ordinary and confirmed deletion continue to reject evidence-backed definitions at this stage.
- [x] Seed-owned definitions remain protected and the UI explains verified scenario cleanup. Its separate cleanup-and-reseed lifecycle remains intact under ADR 0006; permanent reservation follows ADR 0007 for definition deletion.
- [x] Browser tests cover confirmation, cancellation, control child counts, protected definitions, reuse rejection, and stale previews. HTTP tests with real PostgreSQL cover atomicity, concurrent submissions, scoped reservations, restart, migration, ordinary deletion compatibility, and seed regressions.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.


### Completion, 2026-12-02

- Implemented unused deletion for controls, models, conditions, and evaluation variants, with browser preview/cancel/confirm, external-submission warnings, child counts, and fresh-preview feedback. Ordinary deletion retains evidence and seed protections.
- A parent row lock serializes deletion with submissions; confirmation compares the affected definition snapshot before any mutation. Reservations and deletion commit together. Creation, deletion, and seed registration share a transaction advisory lock to prevent identifier reclamation races. This serializes definition writes across controls; ingestion does not acquire that advisory lock.
- Migration 0004 adds scoped permanent reservations. Verified seed cleanup remains a separate lifecycle and does not reserve its removed identifiers. Seed registration cannot reclaim an identity removed through definition deletion.
- Implementation commit: `7a4e69a`. Integration merge and regression reconciliation: `3acde81`, incorporating integration `c1c3f16` and its metadata-editing UI. Original partial work was copied without altering its source worktree.
- TDD evidence: recovered HTTP preview test failed with 404 before implementation; browser deletion test failed on the missing control; seed reclamation test failed with unexpected 200. Each passed after its implementation slice. Existing tests that expected identifier reuse were updated for ADR 0007.
- Local review, baseline `253e125` through `3acde81`: Standards, zero remaining findings; Spec, zero remaining findings. Reviewed transaction ordering, rollback, scoped reservations, seed lifecycle, and integration conflict resolution. Fixed seed registration bypass and missing type annotations during review.
- CodeRabbit: not requested and not run. No PR created.
- Remaining scope: evidence-backed deletion is intentionally unavailable until ticket 05. Next action: integrate this branch, then implement ticket 05's explicit evidence deletion workflow.
- Verification: `uv run mypy src/analytics` passed for all 19 source files; `git diff --check` passed. All pytest runs used `TEST_DATABASE_URL` pointing at the verified local PostgreSQL test service, with isolated databases per test.
- The merged full suite (`uv run pytest -q`) reported 206 passed and three browser locator failures. Those failures came from dropping ticket 03's updated locators during conflict resolution. Restored those locators, then ran `uv run pytest tests/test_web_configuration.py -q`: all 10 passed, including the three failures. No application changes followed the full run. Earlier focused runs passed all four deletion tests and all 14 maintenance tests, including both ordinary and confirmed submission races. The full run also passed seed cleanup/reseed, migration preservation, and reporting regressions. The remaining warning is the existing Starlette/httpx deprecation.
- Final review correction: preserved ticket 03's browser assertions alongside ticket 04's tests. No known acceptance gaps remain; a second full-suite run after this test-only correction was not needed.
