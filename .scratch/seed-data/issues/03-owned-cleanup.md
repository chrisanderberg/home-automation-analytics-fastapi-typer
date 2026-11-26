# 03: Clean owned scenarios without deleting unrelated data

Status: ready-for-agent
Blocked by: 02: Seed and verify the overview safely.

**What to build:** Remove selected complete or partial demo scenarios through an explicit command, while rejecting altered or unowned data and preserving unrelated controls. Parent: the seed-data specification in this feature directory; ADR 0006 governs cleanup.

- [x] Provide installed `haa-demo clean` accepting a service URL and explicit scenario selection or `--all`. Report results per scenario and fail clearly when cleanup is refused.
- [x] Implement dedicated public service cleanup using persisted ownership and manifest information, without requiring surviving local receipts or generated CSV files.
- [x] Verify ownership, definitions, observation submissions, and accumulated evidence before removing owned definitions/evidence/submission records and registration. Accept valid complete and partial seeds only.
- [x] Verification and deletion occur within one transaction and coordinate with ingestion and definition changes so concurrent writes cannot bypass the check or leave inconsistent ownership/data behind.
- [x] Refuse unexpected additions, edits, altered evidence, conflicting submissions, and unregistered controls. Matching names, prefixes, or aggregate totals alone do not authorize deletion.
- [x] Provide no force-clean mode or general-purpose evidence deletion. Preserve ordinary deletion protections for non-seed data and never clear unrelated controls or the database.
- [x] Exercise cleanup of complete and interrupted seeds, cleanup after local artifact loss, reseeding after cleanup, conflicts after outside changes, attempts against unowned controls, and concurrent writes through installed commands/public HTTP with disposable PostgreSQL.
- [x] Verify public outcomes and surviving data, including unchanged unrelated controls. Do not introduce private mocks or new direct SQL verification seams beyond the existing ownership-constraint exception.
- [x] Document cleanup behavior, refusals, and recovery information. Run applicable service/CLI regressions and strict type checks.
- [x] Complete the repository implementation handoff with committed checkboxes, dated verification, implementation commits, separate review results, and remaining gaps.

## Comments

This ticket can proceed independently of catalog expansion once ticket 02 is complete. Catalog-wide cleanup means explicitly selected registered scenarios, not arbitrary controls with a demo-like prefix.


### Completion, 2026-11-25

Implementation commit: `0001c7acffd12df469fabb4883079033a986c1cc`.
The tool-provisioned branch started at required integration commit
`601f0ea5443232d46c92af775ef7f28db3c00d7f`. Latest integration was merged
before handoff; Git reported already up to date at that same commit.

Added installed `haa-demo clean` and public `DELETE /seeds/{scenario}/{version}`.
Cleanup uses the stored manifest without local artifacts. Registration and sorted
control locks protect manifest verification and deletion in one transaction.
Metadata updates now take a parent key-share lock, closing their race with
cleanup; existing foreign-key locks coordinate definition and observation inserts.
Valid partial and complete scenarios can be removed and reseeded. Outside changes
cause refusal, and unrelated controls retain their evidence and deletion protection.
No development data was reset, no adoption or force mode was added, and no PR
or CodeRabbit run was requested or performed.

Checks actually run:

- TDD red/green: partial cleanup first returned 405; installed cleanup first
  failed with an unknown command. Both passed after their implementation slices.
- A fresh disposable PostgreSQL 18 cluster backed all database checks. Initial
  cluster startup required correcting the extracted library path and socket
  directory; those setup errors occurred before the intended red test.
- `TEST_DATABASE_URL=<disposable database> uv run pytest -q`: 178 passed,
  one existing Starlette/httpx deprecation warning. This includes existing
  CLI, HTTP, ownership, maintenance, restart and Chromium regressions.
- Two further tests cover partial evidence with unrelated evidence preservation,
  and command selection/errors. Final `uv run pytest tests/test_demo_cleanup.py
  -q` with the disposable database: 9 passed. Thus all 180 current tests passed,
  with those final two tested separately from the full-suite run.
- Cleanup tests use installed commands and public HTTP only. They cover artifact
  removal, reseeding, unregistered collisions, outside metadata and observations,
  ordinary deletion protection, and simultaneous cleanup versus metadata edits,
  definition additions, unexpected observations and intended stable-key replay.
  Assertions check allowed status pairs and public surviving state, including
  literal counters. No private mocks or direct SQL test seams were introduced.
- `uv run mypy src tests`: passed, 33 source files checked.
- `git diff 601f0ea..HEAD --check`: passed. Inspected the full implementation
  diff, including the new test file, and corrected stale cleanup documentation.

Local self-review against `601f0ea5443232d46c92af775ef7f28db3c00d7f`:
Standards: zero remaining findings. Reviewed transaction boundaries, parent-first
lock ordering, read-committed verification after lock acquisition, rollback,
public test boundaries and documentation portability.
Spec: zero remaining ticket-03 findings. Reconciled the acceptance items above
against the implementation and checks. This is self-review, not independent
review; the parent retains whole-feature independent review from `1680980`.
CodeRabbit: not run, as requested.

Evidence limits: simultaneous HTTP tests do not force a particular internal
PostgreSQL interleaving. Lock-order analysis supplements their observed outcomes.
The parallel ticket-04 catalog was not present on integration when merged;
expanded-catalog cleanup and offline-only selection must be checked at integration.
The current `--all` selects catalog scenarios and stops at an absent registration
or refusal, reporting completed deletions. Missing registrations return 404 even
on retries; documentation explains how to inspect after a lost response.
No new Docker deployment or packaged-wheel validation was run in this slice.
No known cleanup implementation blocker remains. Next action: parent integrate
this branch with ticket 04 and perform the planned independent feature reviews.

### Independent Spec P2 disposition, 2026-11-26

Review baseline: `23ad6b108f33080f7b752d7b594ae98fb8e4b1c0`.
Finding: `seeds.validate_state` rejected additional/changed definitions but
classified missing intended definitions as partial. After publicly seeding empty,
`DELETE /controls/empty-v1-control/models/a` succeeded without evidence;
inspection called it partial, seed recreated it, and clean accepted altered data.

Disposition: prevent ordinary deletion of intended seed-owned definitions,
including evidence-free models, conditions and variants. The persisted manifest
identifies protected definitions. The existing parent lock serializes ordinary
deletion with cleanup; reading ownership takes no registration lock, avoiding
inversion of cleanup's registration-then-control lock order. Dedicated verified
cleanup still removes complete and valid partial seeds. Extra unused definitions
and nonseed data retain ordinary deletion behavior. This is the smallest fix
within the authorized seed lifecycle boundary of ADR 0006; no history schema,
force mode, broad deletion API, or helper refactor is needed. It prevents the
ambiguous state through public operations rather than diagnosing prior direct
SQL deletion or data already altered by the old implementation.

TDD reproduction used installed `haa-demo` and public HTTP against a new isolated
PostgreSQL 18 cluster. The new empty-scenario test failed with 204 instead of 409
before the fix. Initial cluster setup failed on a library path and was corrected
before that reproduction. Tests add complete-state/rerun/cleanup assertions for
all three child definition kinds and five concurrent ordinary-delete/cleanup
attempts. No mocks or new SQL test seams were added.

Verification: `uv run pytest tests/test_demo_cleanup.py
 tests/test_demo_service.py tests/test_maintenance.py -q` with the disposable
cluster passed. This covers valid partial resume/cleanup, complete empty seeds,
ordinary unrelated deletion and evidence protection, and concurrent public writes.
`uv run mypy src tests` passed for 33 source files. Full suite, browser, Docker
and wheel checks were not rerun for this narrow fix. Simultaneous requests do not
force every database interleaving; transaction/lock analysis supplements them.

Local self-review inspected the full diff against the baseline for Standards and
Spec, with no remaining findings in this slice. This is not final independent
re-review. CodeRabbit and PR work were not requested and were not performed.
Acceptance checkboxes remain satisfied with the corrected deletion boundary.
No persistent development data changed. Implementation and this record are in
the commit titled `Protect intended seed definitions from ordinary deletion`.
Latest integration was merged before completion and was already up to date at
the baseline above. Next action: parent independent re-review and integration.
