# 05: Replace the old workflow and verify the packaged release setup

Status: ready-for-agent
Blocked by: 03: Clean owned scenarios without deleting unrelated data; 04: Complete the scenario catalog.

**What to build:** Deliver one clean, documented demo workflow from packaged service startup through scenario inspection, repeatable loading, verification, and cleanup, replacing obsolete development examples. Parent: the seed-data specification in this feature directory.

- [x] Replace the old hard-coded operator seed implementation and obsolete demo instructions with the shared catalog workflow. Update dependent operator/restart/offline verification tools so there is one supported dataset source.
- [x] Include no legacy-demo migration, adoption mechanism, compatibility mode, legacy-detection output, or duplicate old/new catalogs. Existing development data is disposable as authorized; do not build preservation machinery for it.
- [x] Validate installation and schema setup against a clean development deployment using the Docker-built application, not only source-level test servers. Keep automated checks on disposable deployments; any one-time reset is restricted to the explicitly authorized project development database.
- [x] Follow the documented start-service, seed-examples, open-report workflow and verify that the actually running service responds at emitted URLs with populated overview data. Do not infer deployment success from tests against another process or port.
- [x] Verify complete catalog lifecycle: offline generation, service loading, export equivalence, unchanged reruns, interrupted-run recovery, conflict reporting, selected cleanup, whole-catalog cleanup, and reseeding. Confirm ordinary startup/restart never seeds or clears data.
- [x] Confirm scenario ownership survives restart and local artifact removal, CLI reports remain offline-capable, and cleanup preserves unrelated controls created through the public API. Exercise concurrency guarantees through supported public boundaries and record evidence limits accurately.
- [x] Inspect representative browser and terminal reports from the same scenarios, including populated/empty states, diagnostics, ties/colors, exact values, long identifiers, and paired comparisons. Browser links and printed commands must be directly usable.
- [x] Complete the user guide with commands, service URL/output options, scenario descriptions, expected outcomes, offline-only cases, safe reruns, partial progress, conflict handling, and scoped cleanup. Clearly distinguish the one-time disposable-development reset from normal commands.
- [x] Run relevant integrated CLI/service/browser tests, strict type checks, and the packaged deployment workflow. Record actual commands, results, failures resolved, and verification limits; do not inherit historical passes as new evidence.
- [x] Complete independent Standards and Spec reviews against a fixed implementation baseline, address findings, and distinguish local review from any separately requested CodeRabbit execution. Configuration alone does not count as a CodeRabbit run.
- [x] Reconcile all feature acceptance criteria and dated completion notes, record implementation commits and remaining gaps, commit tracker updates, and verify the final commit and working tree before handoff.

## Comments

The user approved starting clean because the application has never been released to production. This does not relax the new workflow's normal ownership and conflict protections. Earlier tickets must already test the behavior they introduce; this ticket verifies their integration and packaged operation rather than postponing all verification until the end.

### 2026-11-26 implementation handoff

Implementation commit: `e0149ab8d4563b9338486b497ec0a358d1b937b3`.
Baseline: `8f6b9a5ab13704b9e5b82b757b62ef267a4f35d1`; latest
`seed-data-integration` merged with no additional changes required.

Replaced the hard-coded operator dataset with installed haa-demo/haa-report
commands. Disposable verification now covers all scenarios, emitted HTTP links,
complete reruns, offline reports, restart verification before reseeding, removal
of local catalog artifacts, selected/all cleanup, unrelated controls, and reseeding.
Updated operations and manual inspection instructions. Existing lifecycle and
browser regression tests retain their independent expected values.

Checks actually run:

- `uv run mypy src tests migrations scripts`: passed, 41 files.
- `git diff --check`: passed.
- `PG_BIN=/path/to/postgresql/bin uv run python scripts/verify_restart.py`:
  passed with the extracted PostgreSQL library directory supplied through
  LD_LIBRARY_PATH, using a newly created disposable cluster. An initial attempt
  lacked libpq; corrected the library path and reran successfully.
- `uv run python scripts/verify_compose.py`: blocked at docker info by socket
  permission denial. No container build, migration, or packaged report validation
  is claimed. Parent must obtain authorized Docker access and rerun this command.
- Initial pytest attempt used an inactive maintenance connection: 105 passed,
  82 database setup errors. A new isolated cluster was started for the rerun.

Local review: implementation diff inspected; independent Standards and Spec
reviews remain for parent. CodeRabbit was not run. No actual development data
was changed. Packaged browser inspection, clean project deployment, and final
feature reconciliation remain unchecked until parent records the corresponding
evidence. Source-level HTTP report checks are not packaged browser inspection.

Next action after authorized Docker access: run
`uv run python scripts/verify_compose.py`, then follow docs/operations.md for the
explicitly authorized clean development setup and inspect emitted browser URLs.

Final isolated rerun: `TEST_DATABASE_URL=<disposable-maintenance-url> uv run pytest -q`
passed all 187 tests in 88.92 seconds, with one existing Starlette/httpx deprecation
warning. The temporary PostgreSQL cluster was stopped afterward. The separate
restart check also passed after the artifact-removal change. Full integration
coverage includes source-service browser tests; packaged browser evidence remains
outstanding. No new independent review or CodeRabbit pass is claimed.

### 2026-11-26 final packaged validation and handoff

Integrated implementation head: `886c3ef`, including lifecycle fix `ca5d934`
and Standards fixes `8f6b9a5`. All five feature tickets now meet their criteria.

The parent ran the Compose verifier with authorized Docker access using the
installed environment's Python and command executables. Its isolated project
passed image build, schema setup, readiness, full catalog seeding/verification,
reruns, offline reporting with containers stopped, persistent ownership after
restart and artifact removal, selected/all cleanup, unrelated-control preservation,
and reseeding. The verifier removed only its disposable project and volume.

The explicitly authorized project development database was then reset with
`docker compose down --volumes` and rebuilt with
`docker compose up -d --build --wait --wait-timeout 180`. Both containers became
healthy. Installed `haa-demo seed --url http://127.0.0.1:8000 --all --output
workflow-output/demo` and matching `verify` completed successfully. All 19 emitted
report links returned 200 and loaded in Chromium; all 19 printed report commands
executed successfully. Inspected populated overview comparison and diagnostics
at desktop width, plus ties, precision/long identifiers and intentional empty
states at 375px with detail tables open and horizontally scrolled. Generated
CSV files, CLI outputs and screenshots remain untracked under workflow-output.
An initial optional operator-report invocation omitted its required URL and
failed argument parsing; the emitted installed report commands were then run
directly and passed.

Final independent reviews covered `1680980...886c3ef`: Standards zero outstanding
findings, confirming both duplication fixes; Spec zero outstanding findings,
confirming the P2 lifecycle correction and final workflow. These were source
reviews, separate from the parent's packaged/browser execution. The final code
had passed 187 tests and strict typing before packaged verification; no further
production code was changed. CodeRabbit was not requested and was not run.

Limits: browser inspection used Chromium, not a screen-reader or physical-device
audit. Concurrent regression tests check public outcomes rather than forcing
every possible internal schedule. No known implementation blocker remains.
Six clean merged implementer worktrees were removed after ancestry checks. The
private sudo-password file was deleted. The seeded development app remains
running for acceptance. Next action: inspect the overview report at /reports
with control overview-v1-control and variant before-v1, or its comparison.


### 2026-11-26 requested CodeRabbit review follow-up

Real CodeRabbit reviewed the full feature from `1680980`, first through
`37fd767` with 11 findings, then through `bd9e039` with two minor findings.
All 13 findings have dispositions and fixes recorded in
[the review log](../reviews/coderabbit.md). Implementation commits `0409e97`
and `bd9e039` cover the original findings; the final follow-up commit includes
the two minor corrections and this handoff. The integrated implementation passed
191 tests; after the final corrections, 20 targeted seed/service tests and
strict typing passed. Full committed diff checks passed. Separate earlier
Standards and Spec reviews each had zero outstanding findings.

The last two fixes have not received another CodeRabbit pass. No Docker rebuild
or development-data operation was performed during this follow-up. The running
service remains at its previously validated deployment. Next action: rebuild
that service from the corrected branch; no reset is needed.
