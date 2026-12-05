# 02: Color every rank by its tied-group midpoint

**What to build:** Color every numeric rank in view and compare using the midpoint of its exact-score tied group's occupied population slots. Use a green–yellow–red gradient consistently across compact and detailed tables while preserving neutral unavailable ranks and plain redirected output.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] Use explicit gradient stops at green for position 0, yellow for 0.5, and red for 1. Intermediate samples follow these stops rather than blending green directly into red.
- [x] For population size N, competition rank r, and tied-group size k, sample at (r−1+k/2)/N. All group members receive the same color. Preserve existing exact-score ties and displayed competition ranks.
- [x] Confirm the four-combination examples: ranks 1,2,3,4 sample at 12.5%,37.5%,62.5%,87.5%; ranks 1,1,3,3 at 25% and 75%; ranks 1,1,1,4 at 37.5% and 87.5%; ranks 1,2,2,2 at 12.5% and 62.5%.
- [x] All-tied and single-combination populations sample at 50% and appear yellow. Empty populations require no color calculation and retain their explanatory output.
- [x] View derives colors from all rankable combinations in the selected variant, not individual conditions, rendered column groups, or row order.
- [x] Compare derives colors only from the shared rankable population, grouping each variant independently. Equal displayed ranks may have different colors between variants when group sizes differ.
- [x] Apply colors to every numeric rank: the view grid, view detail ranks, compact comparison BEFORE/AFTER ranks, and comparison detail ranks. Repeated ranks for the same combination and variant within a report match; splitting tables does not recalculate colors.
- [x] Missing, unrankable, and excluded comparison ranks remain neutral. Eligible one-direction-only evidence retains its rank color and existing warning.
- [x] Scores, counters, differences, movement indicators, and warnings gain no new semantic color rules. Color represents relative group position, not average score, absolute quality, or confidence.
- [x] Respect terminal color availability and keep output understandable without color. Redirection contains no color escapes even when color-forcing environment variables are set.
- [x] Preserve table style and spacing currently implemented, narrow-width grouping, complete Unicode labels and values, commands, validation, exact arithmetic, ordering, and offline behavior.
- [x] Update legends, current usage, and manual-testing instructions to explain midpoint colors and the confirmed tie cases, including legitimate standalone-versus-comparison differences.
- [x] Terminal-capable public CLI tests verify actual rank-cell colors for the confirmed examples, singleton/all-tied/empty cases, distinct tie patterns between variants, shared-population exclusions, and matching compact/detail/split-table colors. Retain exact-tie and forced-color redirection regressions.
- [x] Retain export-to-report and offline-repeatability checks, adapting observable-output assertions as needed. Manually inspect both commands with and without details at ordinary and narrow widths to confirm the gradient and all rank locations.

## Validation and scope

Follow the approved report-formatting specification. Use the already approved CLI input/output seam and independent worked examples rather than calling a private color function or recomputing expectations using production logic. Use terminal-capable execution for color behavior and separate redirected-output checks for plain text.

A standalone view and comparison can differ because their ranking populations differ. Unrankable or excluded records never inflate N. The worst or best finite group need not sample an exact endpoint shade. Exact terminal-compatible shades are implementation choices, but the midpoint must visibly be yellow.

This ticket is independently deliverable. It does not require boxed-table conversion, but must preserve that work if ticket 01 has landed. Share the color rule across renderers where appropriate without adding commands or a new output format.

## Comments

### 2026-11-21: Approved breakdown

Published through to-tickets after user approval. Sequential implementation is recommended because both tickets touch rendering code. Implementation has not started.

### 2026-11-21: Recovery implementation handoff

Assigned branch started at integration baseline 0692af7. Recovery commit
fb2f48d was cherry-picked as 89c5dd5 without claiming prior validation.
Initial CLI terminal run found 12 passing view cases and two failing comparison
cases. Added comparison compact/detail coloring and reran those cases green.
Expanded public CLI coverage to both commands, compact/details, widths 40/240,
all confirmed tie patterns, singleton/all-tied, empty populations, independent
comparison groups, exclusions, and one-direction evidence.

Implementation is in the commit containing this note, following 89c5dd5.
README, operator guidance and manual instructions describe the population rule.
Parent specification was not edited.

Checks actually run:
- Reporting suite: 87 passed across test_rank_colors, test_view,
  test_reporting and test_comparison. Existing exact arithmetic, Unicode,
  narrow-table and forced-color redirection regressions remain passing.
- uv run mypy --strict src: passed, 11 source files.
- git diff --check: passed.
- Terminal captures inspected at widths 40/120 for both commands with and
  without details. Rank escape sequences agree in compact/detail output.
  Captures are text evidence, not rendered visual color acceptance.
- Export/offline workflow attempted: setup failed because TEST_DATABASE_URL
  is unset. No database was modified. Existing workflow test is retained.
- Integration merge checked against report-formatting: already up to date
  at 0692af7, no conflicts.

Local review: inspected changed render paths and population derivation.
Formal Standards/Spec review and CodeRabbit were not run; parent owns them.
Remaining acceptance gap: parent must run PostgreSQL/Compose export/offline
checks and inspect rendered terminal colors with long Unicode identifiers at
ordinary/narrow widths. The final combined acceptance checkbox stays open.


### Final integration handoff

Both tickets are merged at 001efd307044bc91097104dc232ab3d8e84acf57; local
review fixes are committed at cd93d048ed3ff44042037073eea8c5da9c464cff.
This supersedes earlier pending verification notes. All 138 tests and strict mypy
pass. Post-fix disposable Compose, export/report, offline repeatability, restart,
and retry-protection checks pass. Terminal inspection and identified-cell color
regressions cover ordinary/narrow output and both commands with/without details.
Standards review: one finding resolved. Spec review: one finding resolved.
CodeRabbit: completed, zero findings. See the integration review record for
baseline, reviewed head, command, and limits. No implementation blockers remain.
Next: operator manual acceptance using the updated guide.

Tracker convention: `ready-for-agent` is a readiness label, not a delivery state. Per `docs/agents/issue-tracker.md`, retain the five triage labels and read checked acceptance criteria and dated handoffs for completion. No completed-status label exists.
