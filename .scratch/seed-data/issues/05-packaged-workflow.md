# 05: Replace the old workflow and verify the packaged release setup

Status: ready-for-agent
Blocked by: 03: Clean owned scenarios without deleting unrelated data; 04: Complete the scenario catalog.

**What to build:** Deliver one clean, documented demo workflow from packaged service startup through scenario inspection, repeatable loading, verification, and cleanup, replacing obsolete development examples. Parent: the seed-data specification in this feature directory.

- [ ] Replace the old hard-coded operator seed implementation and obsolete demo instructions with the shared catalog workflow. Update dependent operator/restart/offline verification tools so there is one supported dataset source.
- [ ] Include no legacy-demo migration, adoption mechanism, compatibility mode, legacy-detection output, or duplicate old/new catalogs. Existing development data is disposable as authorized; do not build preservation machinery for it.
- [ ] Validate installation and schema setup against a clean development deployment using the Docker-built application, not only source-level test servers. Keep automated checks on disposable deployments; any one-time reset is restricted to the explicitly authorized project development database.
- [ ] Follow the documented start-service, seed-examples, open-report workflow and verify that the actually running service responds at emitted URLs with populated overview data. Do not infer deployment success from tests against another process or port.
- [ ] Verify complete catalog lifecycle: offline generation, service loading, export equivalence, unchanged reruns, interrupted-run recovery, conflict reporting, selected cleanup, whole-catalog cleanup, and reseeding. Confirm ordinary startup/restart never seeds or clears data.
- [ ] Confirm scenario ownership survives restart and local artifact removal, CLI reports remain offline-capable, and cleanup preserves unrelated controls created through the public API. Exercise concurrency guarantees through supported public boundaries and record evidence limits accurately.
- [ ] Inspect representative browser and terminal reports from the same scenarios, including populated/empty states, diagnostics, ties/colors, exact values, long identifiers, and paired comparisons. Browser links and printed commands must be directly usable.
- [ ] Complete the user guide with commands, service URL/output options, scenario descriptions, expected outcomes, offline-only cases, safe reruns, partial progress, conflict handling, and scoped cleanup. Clearly distinguish the one-time disposable-development reset from normal commands.
- [ ] Run relevant integrated CLI/service/browser tests, strict type checks, and the packaged deployment workflow. Record actual commands, results, failures resolved, and verification limits; do not inherit historical passes as new evidence.
- [ ] Complete independent Standards and Spec reviews against a fixed implementation baseline, address findings, and distinguish local review from any separately requested CodeRabbit execution. Configuration alone does not count as a CodeRabbit run.
- [ ] Reconcile all feature acceptance criteria and dated completion notes, record implementation commits and remaining gaps, commit tracker updates, and verify the final commit and working tree before handoff.

## Comments

The user approved starting clean because the application has never been released to production. This does not relax the new workflow's normal ownership and conflict protections. Earlier tickets must already test the behavior they introduce; this ticket verifies their integration and packaged operation rather than postponing all verification until the end.
