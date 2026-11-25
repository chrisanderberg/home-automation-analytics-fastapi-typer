# 06: Verify integrated web and offline reporting parity

Status: ready-for-agent
Blocked by: 05: Inspect paired comparison scores and evidence.

**What to build:** Deliver verified complete reporting workflows with consistent browser and offline CLI results, accessible desktop/narrow presentation, and a complete manual verification guide. The parent is the web reporting specification in this feature directory.

- [ ] Reconcile the complete parent specification against the integrated implementation, retaining the evidence-only grid population, control isolation, distinct error/empty states, shared comparison population, and unchanged offline CLI contract.
- [ ] Exercise complete browser workflows through the real service with disposable PostgreSQL: control and mode selection, variant selection, bookmark restoration, refresh after new observations, and disclosure interaction. Validate consistent report results when evidence changes around a request, including both comparison variants and all sections.
- [ ] Verify CLI/browser analytical parity with independent examples through public interfaces rather than helper-level assertions: exact scores and ties, rounded-but-unequal values, one-direction warnings, all unrankability reasons, exclusions, movement, signed percentage-point changes, and exact large counters.
- [ ] Check rank colors by model/condition/variant across compact and detail views. Cover unique ranks, two tied pairs, three-way top/bottom ties, all-tied and singleton populations, and variant tie groups of different sizes. Use the parent specification's expected midpoint positions; an unordered set of colors is insufficient.
- [ ] Verify complete identifiers, numbers, paired metric headers, and stationary-change associations at desktop and realistic/extreme narrow widths. Confirm horizontal scrolling exposes every value without truncation or card conversion.
- [ ] Verify keyboard selectors, disclosures and scrolling, text-based interpretation without color, visible diagnostics, and reduced-motion behavior. Visually inspect representative standalone/comparison reports with details open and closed.
- [ ] Run the relevant integrated service/CLI/browser suite and strict type checking, including offline CLI execution without service/database/network dependence. Record actual commands, results, and any gaps rather than inheriting historical validation claims.
- [ ] Complete the usage and manual verification guide covering selection URLs, refresh semantics, snapshots, marker meanings, shared-population ranks, exact values, exclusions, colors, narrow layouts, and expected results.
- [ ] Complete required local reviews against the fixed implementation baseline, distinguishing Standards and Spec findings and their disposition. Record a CodeRabbit result only if actually requested and executed; configuration or local review is not a substitute.
- [ ] Reconcile acceptance checkboxes and dated completion notes across the feature tickets, record implementation commits and remaining gaps, include tracker changes in the implementation handoff commit, and verify the commit and working tree before reporting completion.

## Comments

Ticket 05 transitively depends on all earlier slices. This ticket integrates their validation; earlier tickets must already test and document the behavior they introduce rather than deferring feature verification here. Do not clear persistent development data.
