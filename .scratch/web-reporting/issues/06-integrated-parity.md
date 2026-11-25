# 06: Verify integrated web and offline reporting parity

Status: ready-for-agent
Blocked by: 05: Inspect paired comparison scores and evidence.

**What to build:** Deliver verified complete reporting workflows with consistent browser and offline CLI results, accessible desktop/narrow presentation, and a complete manual verification guide. The parent is the web reporting specification in this feature directory.

- [x] Reconcile the complete parent specification against the integrated implementation, retaining the evidence-only grid population, control isolation, distinct error/empty states, shared comparison population, and unchanged offline CLI contract.
- [x] Exercise complete browser workflows through the real service with disposable PostgreSQL: control and mode selection, variant selection, bookmark restoration, refresh after new observations, and disclosure interaction. Validate consistent report results when evidence changes around a request, including both comparison variants and all sections.
- [x] Verify CLI/browser analytical parity with independent examples through public interfaces rather than helper-level assertions: exact scores and ties, rounded-but-unequal values, one-direction warnings, all unrankability reasons, exclusions, movement, signed percentage-point changes, and exact large counters.
- [x] Check rank colors by model/condition/variant across compact and detail views. Cover unique ranks, two tied pairs, three-way top/bottom ties, all-tied and singleton populations, and variant tie groups of different sizes. Use the parent specification's expected midpoint positions; an unordered set of colors is insufficient.
- [ ] Verify complete identifiers, numbers, paired metric headers, and stationary-change associations at desktop and realistic/extreme narrow widths. Confirm horizontal scrolling exposes every value without truncation or card conversion.
- [ ] Verify keyboard selectors, disclosures and scrolling, text-based interpretation without color, visible diagnostics, and reduced-motion behavior. Visually inspect representative standalone/comparison reports with details open and closed.
- [x] Run the relevant integrated service/CLI/browser suite and strict type checking, including offline CLI execution without service/database/network dependence. Record actual commands, results, and any gaps rather than inheriting historical validation claims.
- [x] Complete the usage and manual verification guide covering selection URLs, refresh semantics, snapshots, marker meanings, shared-population ranks, exact values, exclusions, colors, narrow layouts, and expected results.
- [ ] Complete required local reviews against the fixed implementation baseline, distinguishing Standards and Spec findings and their disposition. Record a CodeRabbit result only if actually requested and executed; configuration or local review is not a substitute.
- [x] Reconcile acceptance checkboxes and dated completion notes across the feature tickets, record implementation commits and remaining gaps, include tracker changes in the implementation handoff commit, and verify the commit and working tree before reporting completion.

## Comments

Ticket 05 transitively depends on all earlier slices. This ticket integrates their validation; earlier tickets must already test and document the behavior they introduce rather than deferring feature verification here. Do not clear persistent development data.


### Implementation handoff, 2026-11-25

Implementation: the commit containing this note, `test: verify integrated browser
reporting parity`. Required integration dbcc7c7dc41dd1ddeb6d67f055e8753f7fbaf133 is
an ancestor; tickets 01-05 are integrated. Latest integration merge was already
up to date.

Added the six-population browser midpoint matrix with compact/detail associations
by model, condition and variant; 375px/240px keyboard scrolling under reduced-motion
emulation; concurrent public-write consistency; and exported CSV CLI/browser parity
for rounded-but-unequal scores and exact maximum signed 64-bit counters.
Existing integrated tests cover selection, control isolation, empty/error states,
shared populations, diagnostics, warnings, signed changes and paired headers.
No product defect was observed; no private mocks or new direct SQL tests added.

Checks actually run: full `uv run pytest` with a newly created disposable PostgreSQL
cluster, strict `uv run mypy src tests migrations` passed for 28 files, and
`git diff --check` passed. Full-suite final count is appended below. Initial full
run had 151 passes and one test error: a new diagnostic assertion also matched the
legend. Corrected its scope. Initial cluster startup failed on a library path,
then succeeded after correction. New regressions verify existing behavior; no
production red/green cycle is claimed. This departs from strict TDD rather than
inventing prior failing product tests. Persistent databases were untouched.

Self-review, separate from independent review: inspected calculation extraction,
snapshot transaction, templates, documentation and new tests against original
handoff 2f320a449c3a20dee88a4200ddb11228825a6a67. Standards: no identified violations
in this change. Spec: verification limitations below. Parent's independent
Standards/Spec review remains explicitly pending. CodeRabbit not requested or run.
No subagents or PR.

Inspected generated paired narrow and standalone desktop screenshots with details
open. Complete visual inspection of all requested widths/states remains pending;
the layout/accessibility acceptance items remain unchecked. Reduced-motion media
emulation alone does not verify absence of motion. Concurrent writes demonstrably
progress between reports, and each observed report must have matching four counters
per variant, reachable a=b or a=b+1, 50% scores, ranks 1/1 and no warnings. This
cannot force an internal database interleaving or prove snapshot isolation.

Tickets 01-05 retain historical handoffs unchanged: their previous results are not
new verification claims or independent reviews. Their concurrency/color gaps now
have the regression coverage above, with its stated limits. Next action: parent
merges this branch, completes remaining visual/accessibility verification, and
runs independent Standards/Spec review from the original handoff baseline.

Final verification: `uv run pytest -q` passed 153 tests with one existing
Starlette/httpx deprecation warning. `uv run mypy src tests migrations` passed
28 files. The CLI parity subprocess removes database configuration and consumes
the saved public export. No network-denial sandbox was used for that subprocess;
existing offline CLI regressions also passed in the full run.
