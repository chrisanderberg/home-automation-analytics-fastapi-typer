# 04: Delete unused definitions and reserve their identifiers

**What to build:** Operators can preview and confirm deletion of unused definitions, while deleted identifiers stay reserved and definitions with evidence remain protected.

**Blocked by:** 02: Create and browse models, conditions, and evaluation variants.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] All four definition types offer simple deletion confirmation identifying type and identifier; a control preview also shows child counts. Cancellation makes no changes.
- [ ] Confirmation reminds operators to stop or update external submissions, since deletion does not stop external automation.
- [ ] Confirmed deletion of an unused control removes its children atomically. Deleting an unused child preserves other definitions. Failed deletion leaves all affected state intact.
- [ ] The preview-and-confirm workflow validates affected state atomically. New children or arriving evidence invalidate the preview and require a fresh decision; evidence-backed deletion remains unavailable until ticket 05.
- [ ] Definition deletion permanently reserves identifiers in their original scope, including ordinary API deletion. Creation rejects reserved identifiers with actionable feedback; unrelated control and collection scopes remain usable.
- [ ] Reservations persist across restart. The schema migration preserves existing definitions, evidence, retry records, and seed ownership when upgrading from the prior schema.
- [ ] Both ordinary and confirmed deletion continue to reject evidence-backed definitions at this stage.
- [ ] Seed-owned definitions remain protected and the UI explains verified scenario cleanup. Its separate cleanup-and-reseed lifecycle remains intact under ADR 0006; permanent reservation follows ADR 0007 for definition deletion.
- [ ] Browser tests cover confirmation, cancellation, control child counts, protected definitions, reuse rejection, and stale previews. HTTP tests with real PostgreSQL cover atomicity, concurrent submissions, scoped reservations, restart, migration, ordinary deletion compatibility, and seed regressions.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.
