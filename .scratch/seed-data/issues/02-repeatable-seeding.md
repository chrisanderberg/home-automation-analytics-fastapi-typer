# 02: Seed and verify the overview safely

Status: ready-for-agent
Blocked by: 01: Generate an offline overview scenario.

**What to build:** Load the overview into the selected service, safely repeat or resume it, verify its evidence, and open matching browser and CLI reports. Parent: the seed-data specification in this feature directory; ADR 0006 governs ownership.

- [x] Provide installed `haa-demo seed` and `verify` commands accepting a service URL and explicit scenario selection or `--all`, with clear per-scenario results and non-success exits on failures.
- [x] Persist scenario identity/version, content fingerprint, owned controls, and enough manifest/submission information to validate partial states and eventual cleanup. Include schema setup and persistence verification.
- [x] Register ownership and create initial scenario controls atomically through the public service interface. Reject existing colliding controls even if their contents match; concurrent registrations cannot claim the same controls.
- [x] Load definitions and observations through supported public operations using stable versioned observation keys. Identical retries do not increment counters; changed payloads, versions, or fingerprints fail clearly.
- [x] Resume a valid partial seed by checking existing definitions and submissions against a consistent manifest subset and checking corresponding accumulated evidence. Add only missing intended work; matching totals alone do not establish valid provenance.
- [x] A complete rerun verifies state and leaves evidence unchanged. Unexpected definitions, submissions, or evidence cause an actionable conflict rather than overwrite, adoption, or silent acceptance.
- [x] Verify actual definitions and evidence using public interfaces. Export per-control CSV and compare identities and exact evidence values with offline-generated data without relying on incidental row ordering.
- [x] Successful seeding prints direct standalone/comparison URLs, matching CLI commands, CSV locations, and expected outcomes. Verify these URLs select the intended controls/variants and display the overview in a real browser.
- [x] Exercise installed commands and public HTTP against disposable PostgreSQL for first seed, rerun, interrupted loading, lost-response retry, collisions, altered definitions/evidence, concurrent seed attempts, and service restart persistence. Check unrelated controls remain unchanged.
- [x] Keep ordinary startup/restart free of seeding or resets. Preserve existing ingestion, reporting, and ordinary deletion contracts; no legacy adoption or migration behavior.
- [x] Update service/command usage documentation and run relevant CLI/service/browser regressions and strict type checks.
- [x] Complete the repository implementation handoff with committed checks, dated evidence, implementation commits, separate review results, and remaining gaps.

## Comments

Cleanup is ticket 03. This ticket must already make reruns and partial recovery safe; those guarantees are not deferred to final integration. Metadata is service-owned and must survive loss of local output files.


### Completion, 2026-11-25

Implemented in `e4608473b46cf7fe40e9d0aaab207a0a2882bbbd`.
Ticket 02 adds installed `haa-demo seed` and `verify`, public manifest
registration and snapshot verification, and schema revision 0003. Ownership and
initial controls commit together. The manifest retains definitions and exact
submission payloads; verification compares recorded history with the manifest
and reconstructs its accumulated evidence. Valid subsets resume through ordinary
public definition and observation operations. Complete reruns verify without
adding evidence. CSV exports are checked against both generated evidence and
literal catalog expectations, with row order ignored.

Verification actually run:

- TDD red/green cycles: missing registration endpoint, incomplete-state detection,
  invalid manifest rejection, missing installed seed command, and truncated HTTP
  response handling. Each failed for the intended behavior before implementation
  and passed afterward. Browser assertions were corrected to use the existing
  Scores disclosure and documented After-rank ordering.
- `uv run pytest -q`, with `TEST_DATABASE_URL` targeting a newly initialized,
  disposable PostgreSQL 18 cluster: 170 passed. Includes existing CLI, service,
  ownership, maintenance, workflow and Chromium browser regressions. The sole
  warning is the existing Starlette/httpx deprecation warning.
- Subsequently added and ran
  `uv run pytest tests/test_demo_service.py::test_verify_rejects_registered_content_with_different_fingerprint -q`:
  1 passed. All 171 current tests have passed; the last test was run separately
  from the 170-test full-suite invocation.
- New HTTP tests cover atomic rollback on a colliding second control, invalid
  manifests, matching totals with wrong submission provenance, concurrent
  competing registrations, and upgrade from schema 0002 while retaining an
  existing public control.
- Installed-command tests cover first load, verify, complete rerun, partial
  definition/observation recovery, discarded observation acknowledgments,
  truncated registration responses after commit, changed-payload retries,
  altered definitions and extra observations, version/fingerprint conflicts,
  unregistered collisions, four concurrent seed commands, argument errors and
  unavailable-service diagnostics. Unrelated definitions and evidence remain
  unchanged. Tests use public HTTP and disposable databases, without direct SQL
  assertions or persistence mocks.
- Restart tests terminate real Uvicorn processes, restart from a partial
  registration, finish loading, delete local output files, and restart again.
  Manifests, fingerprints and evidence survive; startup is passive and verify
  and seed still succeed without receipts.
- Chromium opens all three emitted URLs and checks selected control/variants,
  standalone ranks, comparison movement, visible Scores and signed changes.
  Installed `haa-report` runs all three printed commands. Exported and generated
  CSV identities and exact counters agree independently of row order.
- `uv run mypy src tests`: passed, 32 source files checked under strict settings.
- `uv build --wheel`: passed. Installed the final wheel without service extras
  into a disposable environment; import discovery confirmed fastapi, psycopg
  and sqlalchemy absent. Ran `tests/test_demo.py tests/test_demo_service.py`
  with installed commands from that environment: 11 passed. This wheel run
  preceded only the final additional fingerprint test, not any source change.
- `git diff f173c31..HEAD --check`: passed. Inspected the full committed diff,
  including new files. `git merge seed-data-integration`: already up to date at
  `f173c31e0bc4171264085d5e7554c5e0a8d40180`.

Local self-review, baseline `f173c31e0bc4171264085d5e7554c5e0a8d40180`
through `e4608473b46cf7fe40e9d0aaab207a0a2882bbbd`:

- Standards: zero remaining findings. Checked repository guidance, glossary and
  ADRs, transaction rollback, exclusive ownership constraints, deterministic
  lock acquisition order for registration, exact counters, snapshot reads,
  public test boundaries, generic tracked examples and offline imports.
- Spec: zero remaining findings for ticket 02. Checked every acceptance item
  against implementation and the evidence above, including partial provenance,
  no adoption, unchanged complete reruns, conflicts and persistence. The
  truncated-response error found during verification was fixed and retested.

This is self-review, not independent review. The parent handles independent
review from baseline `1680980`. CodeRabbit was not requested and was not run.
No PR was created. Project development data and its running service were not
modified. Docker deployment validation and replacement of the old operator
workflow remain ticket 05; no Docker or deployment success is claimed here.
Cleanup remains ticket 03 and catalog expansion ticket 04. No compatibility,
adoption or legacy migration artifacts were added. No known ticket-02 blocker
remains. Next action: parent independent review and integration of this branch.


### CodeRabbit corrections, 2026-11-26

Implementation and review dispositions: `0409e97eef7810717116fd015f8e10c1674b9995`.
Findings 3–11 are addressed; acceptance checkboxes remain satisfied. Registration
now returns the accepted transaction state, validates transportable manifest text,
and reuses identity sets. Public regressions cover cleanup/replacement, committed
replay, exact command/link targets and fresh individual output directories.
See `../reviews/coderabbit.md` for each disposition and red/green evidence.

Actual verification: 191 tests passed on isolated PostgreSQL, including installed
CLI and Chromium; strict typing passed for 34 files; full diff whitespace check
passed. Local self-review found no remaining Standards or Spec issues in scope.
No new CodeRabbit run was performed. Concurrency does not force every schedule;
Docker and wheel packaging were not rerun. Latest integration at `3ae5fdf` was
merged and already up to date. Development data was untouched; the temporary
cluster is stopped. Parent handles findings 1–2 and the final CodeRabbit run.
