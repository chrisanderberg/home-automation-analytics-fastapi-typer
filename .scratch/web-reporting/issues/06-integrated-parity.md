# 06: Verify integrated web and offline reporting parity

Status: ready-for-agent
Blocked by: 05: Inspect paired comparison scores and evidence.

**What to build:** Deliver verified complete reporting workflows with consistent browser and offline CLI results, accessible desktop/narrow presentation, and a complete manual verification guide. The parent is the web reporting specification in this feature directory.

- [x] Reconcile the complete parent specification against the integrated implementation, retaining the evidence-only grid population, control isolation, distinct error/empty states, shared comparison population, and unchanged offline CLI contract.
- [x] Exercise complete browser workflows through the real service with disposable PostgreSQL: control and mode selection, variant selection, bookmark restoration, refresh after new observations, and disclosure interaction. Validate consistent report results when evidence changes around a request, including both comparison variants and all sections.
- [x] Verify CLI/browser analytical parity with independent examples through public interfaces rather than helper-level assertions: exact scores and ties, rounded-but-unequal values, one-direction warnings, all unrankability reasons, exclusions, movement, signed percentage-point changes, and exact large counters.
- [x] Check rank colors by model/condition/variant across compact and detail views. Cover unique ranks, two tied pairs, three-way top/bottom ties, all-tied and singleton populations, and variant tie groups of different sizes. Use the parent specification's expected midpoint positions; an unordered set of colors is insufficient.
- [x] Verify complete identifiers, numbers, paired metric headers, and stationary-change associations at desktop and realistic/extreme narrow widths. Confirm horizontal scrolling exposes every value without truncation or card conversion.
- [x] Verify keyboard selectors, disclosures and scrolling, text-based interpretation without color, visible diagnostics, and reduced-motion behavior. Visually inspect representative standalone/comparison reports with details open and closed.
- [x] Run the relevant integrated service/CLI/browser suite and strict type checking, including offline CLI execution without service/database/network dependence. Record actual commands, results, and any gaps rather than inheriting historical validation claims.
- [x] Complete the usage and manual verification guide covering selection URLs, refresh semantics, snapshots, marker meanings, shared-population ranks, exact values, exclusions, colors, narrow layouts, and expected results.
- [x] Complete required local reviews against the fixed implementation baseline, distinguishing Standards and Spec findings and their disposition. Record a CodeRabbit result only if actually requested and executed; configuration or local review is not a substitute.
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

### Layout/accessibility handoff, 2026-11-25

Scope: only the two remaining layout/accessibility items. Implementation is the
commit containing this note, `fix: expose report values beyond long identifiers`.
Required baseline 93e38511d3ffec9dfaefccc5436b9fe58ffdfe13 is an ancestor.
`git merge web-reporting-integration` reported already up to date.

A public-browser regression reproduced numeric cells hidden behind a long sticky
model identifier after horizontal scrolling. Removed sticky row-header positioning
so complete identifiers and numeric cells scroll together. Column headers remain
sticky vertically. The regression failed before the CSS change and passed after it.
No private mocks, direct SQL, persistence changes, or credentials were introduced.

Verification uses existing real-service and per-test disposable PostgreSQL fixtures.
Created a separate cluster with PostgreSQL 18 initdb and pg_ctl, trust authentication
on loopback port 55489. Existing persistent clusters were untouched. Commands:
- `uv sync`
- `TEST_DATABASE_URL=postgresql://$USER@127.0.0.1:55489/postgres uv run pytest tests/test_web_report.py -k layout_values -q --basetemp=workflow-output/layout-red`
- Same targeted command with basetemp workflow-output/layout-final: one passed.
- `TEST_DATABASE_URL=postgresql://$USER@127.0.0.1:55489/postgres uv run pytest tests/test_web_report.py -q --basetemp=workflow-output/layout-suite`
- `uv run mypy src tests migrations`
- `git diff --check`

Inspected via view_image all twelve screenshots in
workflow-output/layout-final/test_layout_values_remain_expo0:
single and compare, each at 1440, 375, 240 pixels, each open and closed.
Filenames follow `{single,compare}-{1440,375,240}-{open,closed}.png`.
Diagnostics wrap and remain outside disclosures; focus outlines are visible.
Tables retain borders, headers and rows, with overflow exposing full values rather
than ellipses or cards. Exact large counters, paired variant metric headers and
signed stationary changes are also checked by the existing public browser suite.
The new regression hit-tests exposed cells after scrolling to catch identifier
occlusion. ArrowRight scrolls focused regions; Enter opens disclosures and Space
closes them. Existing browser tests exercise keyboard selectors. Text ranks,
warning markers, N/A, movement explanation and diagnostic reasons supply
interpretation without relying on rank colors.

Actual reduced-motion verification observes pagereveal.viewTransition during
keyboard link navigation: a transition exists with no-preference, and none exists
with reduce. The reduced-motion destination has zero active document animations.
This is a positive-control behavioral check, not just matchMedia emulation.

Self-review against the required baseline: Standards, no identified violations;
Spec, the demonstrated occlusion is fixed. Independent Standards/Spec review stays
pending for the parent. No CodeRabbit, PR, publishing, or subagents.
Limits: Chromium only; no screen-reader or physical mobile-device audit.
Next action: parent integrates this commit and performs independent review.

Final results: 16 browser tests passed in 36.65s. Strict mypy passed 28 files
after adding the required Literal annotation for motion preferences. Diff whitespace
check passed. Also inspected six open-scrolled screenshots from workflow-output/layout-suite,
one per mode and width. No full service/CLI suite rerun for this CSS-only fix;
the browser suite includes public export/CLI parity. Artifact references above are normalized to repository-relative locations for
reproduction; the original run used disposable temporary directories. Generated
screenshots are untracked and are not guaranteed to remain available.

### 2026-11-25 Standards review and fixes

Independent Standards review of `2f320a4...8f04244` found two low-severity
issues: one documented portability violation in artifact references and one
duplication judgement call for detail metric metadata. Commit `4fe5ba6`
normalizes the artifact references and shares the unchanged browser field labels
between standalone and comparison templates. Both findings are addressed.

After those fixes, `uv run pytest -q` passed all 154 tests against a newly
created disposable PostgreSQL cluster, with one existing Starlette/httpx
deprecation warning. `uv run mypy src tests migrations` passed all 28 files,
and diff whitespace checks passed. The disposable cluster was stopped.
Independent Spec review remains pending; CodeRabbit was not requested or run.

### 2026-11-25 final implementation handoff

All six feature tickets have met their acceptance criteria. Integrated changes
run from planning commit `93c7efd` through layout fix `8f04244`, Standards fixes
`4fe5ba6`, and validation record `dc44653` on `web-reporting-integration`.

Independent reviews used fixed baseline `2f320a4` and implementation head
`8f04244`. Standards: two low-severity findings, one portability rule violation
and one duplication judgement call; both addressed in `4fe5ba6`. Spec: zero
actionable findings and no identified scope creep. The Spec reviewer independently
passed 98 CLI tests; its 16 browser tests failed at setup because its database
environment variable was unset, so that review did not independently verify
browser assertions. The parent's configured post-fix full run passed all 154
tests, including the 16 browser tests, and strict mypy passed 28 files.
CodeRabbit was not requested and was not run.

Remaining verification limits: Chromium only, no screen-reader or physical-device
audit, and concurrent public-write checks do not force an internal database
interleaving. These are evidence limits, not known unmet feature requirements.
No remaining implementation blocker. All seven merged implementer worktrees
were checked for clean status and integrated ancestry before removal; branch
history remains available. Persistent user data was untouched.

Next action: open `/reports` on the local service for user acceptance of the
completed standalone and paired comparison views.
