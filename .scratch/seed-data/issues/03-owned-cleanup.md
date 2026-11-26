# 03: Clean owned scenarios without deleting unrelated data

Status: ready-for-agent
Blocked by: 02: Seed and verify the overview safely.

**What to build:** Remove selected complete or partial demo scenarios through an explicit command, while rejecting altered or unowned data and preserving unrelated controls. Parent: the seed-data specification in this feature directory; ADR 0006 governs cleanup.

- [ ] Provide installed `haa-demo clean` accepting a service URL and explicit scenario selection or `--all`. Report results per scenario and fail clearly when cleanup is refused.
- [ ] Implement dedicated public service cleanup using persisted ownership and manifest information, without requiring surviving local receipts or generated CSV files.
- [ ] Verify ownership, definitions, observation submissions, and accumulated evidence before removing owned definitions/evidence/submission records and registration. Accept valid complete and partial seeds only.
- [ ] Verification and deletion occur within one transaction and coordinate with ingestion and definition changes so concurrent writes cannot bypass the check or leave inconsistent ownership/data behind.
- [ ] Refuse unexpected additions, edits, altered evidence, conflicting submissions, and unregistered controls. Matching names, prefixes, or aggregate totals alone do not authorize deletion.
- [ ] Provide no force-clean mode or general-purpose evidence deletion. Preserve ordinary deletion protections for non-seed data and never clear unrelated controls or the database.
- [ ] Exercise cleanup of complete and interrupted seeds, cleanup after local artifact loss, reseeding after cleanup, conflicts after outside changes, attempts against unowned controls, and concurrent writes through installed commands/public HTTP with disposable PostgreSQL.
- [ ] Verify public outcomes and surviving data, including unchanged unrelated controls. Do not introduce private mocks or new direct SQL verification seams beyond the existing ownership-constraint exception.
- [ ] Document cleanup behavior, refusals, and recovery information. Run applicable service/CLI regressions and strict type checks.
- [ ] Complete the repository implementation handoff with committed checkboxes, dated verification, implementation commits, separate review results, and remaining gaps.

## Comments

This ticket can proceed independently of catalog expansion once ticket 02 is complete. Catalog-wide cleanup means explicitly selected registered scenarios, not arbitrary controls with a demo-like prefix.
