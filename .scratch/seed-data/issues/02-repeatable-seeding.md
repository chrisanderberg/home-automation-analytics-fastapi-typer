# 02: Seed and verify the overview safely

Status: ready-for-agent
Blocked by: 01: Generate an offline overview scenario.

**What to build:** Load the overview into the selected service, safely repeat or resume it, verify its evidence, and open matching browser and CLI reports. Parent: the seed-data specification in this feature directory; ADR 0006 governs ownership.

- [ ] Provide installed `haa-demo seed` and `verify` commands accepting a service URL and explicit scenario selection or `--all`, with clear per-scenario results and non-success exits on failures.
- [ ] Persist scenario identity/version, content fingerprint, owned controls, and enough manifest/submission information to validate partial states and eventual cleanup. Include schema setup and persistence verification.
- [ ] Register ownership and create initial scenario controls atomically through the public service interface. Reject existing colliding controls even if their contents match; concurrent registrations cannot claim the same controls.
- [ ] Load definitions and observations through supported public operations using stable versioned observation keys. Identical retries do not increment counters; changed payloads, versions, or fingerprints fail clearly.
- [ ] Resume a valid partial seed by checking existing definitions and submissions against a consistent manifest subset and checking corresponding accumulated evidence. Add only missing intended work; matching totals alone do not establish valid provenance.
- [ ] A complete rerun verifies state and leaves evidence unchanged. Unexpected definitions, submissions, or evidence cause an actionable conflict rather than overwrite, adoption, or silent acceptance.
- [ ] Verify actual definitions and evidence using public interfaces. Export per-control CSV and compare identities and exact evidence values with offline-generated data without relying on incidental row ordering.
- [ ] Successful seeding prints direct standalone/comparison URLs, matching CLI commands, CSV locations, and expected outcomes. Verify these URLs select the intended controls/variants and display the overview in a real browser.
- [ ] Exercise installed commands and public HTTP against disposable PostgreSQL for first seed, rerun, interrupted loading, lost-response retry, collisions, altered definitions/evidence, concurrent seed attempts, and service restart persistence. Check unrelated controls remain unchanged.
- [ ] Keep ordinary startup/restart free of seeding or resets. Preserve existing ingestion, reporting, and ordinary deletion contracts; no legacy adoption or migration behavior.
- [ ] Update service/command usage documentation and run relevant CLI/service/browser regressions and strict type checks.
- [ ] Complete the repository implementation handoff with committed checks, dated evidence, implementation commits, separate review results, and remaining gaps.

## Comments

Cleanup is ticket 03. This ticket must already make reruns and partial recovery safe; those guarantees are not deferred to final integration. Metadata is service-owned and must survive loss of local output files.
