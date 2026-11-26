# 04: Complete the scenario catalog

Status: ready-for-agent
Blocked by: 02: Seed and verify the overview safely.

**What to build:** Give users a complete, deterministic catalog for inspecting reporting behavior through both CLI files and the running web app, with explicit offline-only exceptions. Parent: the seed-data specification in this feature directory.

- [ ] Retain the populated overview first and add small, independently hand-checkable named scenarios for ties, diagnostics, comparison populations, precision/layout, intentional empty states, and CLI-only cases.
- [ ] Ties cover unique ranks, two tied groups, three-way ties at either end, all-tied and singleton populations, with explicit competition ranks and midpoint colors associated with the correct combination and variant.
- [ ] Diagnostics cover absent combinations, every unrankability reason, multiple simultaneous reasons, and rankable one-direction-only boundary scores with warnings, using valid nonzero submissions for service scenarios.
- [ ] Comparison examples cover exclusions, standalone ranks differing from common-population ranks, movement, signed score changes, and an empty common rankable population.
- [ ] Precision/layout examples include valid large counters beyond browser safe-integer precision, exact unequal scores that round to the same display, and long service-valid identifiers.
- [ ] Empty scenarios register definitions without evidence and are labeled intentional. Explain that an empty CSV cannot encode registered definitions; do not fabricate observations to force identical empty-state semantics.
- [ ] CLI-only examples cover all-zero observations and Unicode identifiers outside service rules. Listing/generation identify these cases clearly; explicit service loading rejects them and catalog-wide service operations report them as offline-only without claiming they were loaded.
- [ ] Each scenario owns independent versioned controls and stable submissions. Single-scenario and `--all` operations generate/load/verify deterministically, report per-scenario progress, and resume interrupted catalog work without double-counting.
- [ ] Print usable report links, per-control CSV locations, CLI commands, and independently documented expected results for each applicable case. Keep selection and identifier associations intact.
- [ ] Test installed generation/reporting commands, public loading/export equivalence with disposable PostgreSQL, and real browser navigation through emitted links. Check compact/detail content, exact values, warnings, ranks/colors, comparisons, and intentional empty states.
- [ ] Keep scenarios reusable by automated tests without deriving expected answers from shared calculation code. Preserve focused independent regression examples where they supply distinct coverage.
- [ ] Update the catalog guide and run relevant CLI/service/browser regressions and strict type checks. Complete the committed implementation handoff with reconciled criteria, actual verification, review results, and gaps.

## Comments

Ticket 03 is not a prerequisite. Catalog-wide cleanup integration is verified in ticket 05 after both branches are complete. Do not add random or large stress generators, new analytics, or broader ingestion/identifier rules.
