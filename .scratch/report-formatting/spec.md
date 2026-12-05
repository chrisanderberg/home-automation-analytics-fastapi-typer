# Consistent report tables and rank colors

Status: ready-for-agent
Blocked by: None

## Problem Statement

The view and compare commands present related information with different table styles. Compare's plain separators and wrapped headings are harder to scan than view's boxed tables. Tables, legends, and diagnostics run together, and rank colors appear only in the initial view grid. Operators need consistent visual structure and meaningful rank colors throughout a report.

## Solution

Use the existing view-details table style for every table in both commands: complete outer borders, bold headers, vertical column dividers, and horizontal dividers between data rows. Add consistent blank-line separation around tables and surrounding information.

Color every numeric rank using the midpoint of its tied group's occupied positions on a green–yellow–red gradient. Apply this rule consistently to compact and detailed output. Preserve the established commands, calculations, information, and offline workflow.

## User Stories

1. As an operator, I want complete borders around every table, so that I can distinguish its contents from surrounding text.
2. As an operator, I want matching table styles in view and compare, so that I can read both commands using the same visual conventions.
3. As an operator, I want bold, readable column headings, so that I can identify metrics and variants quickly.
4. As an operator, I want vertical column dividers and horizontal row dividers, so that I can associate each value with its model and condition.
5. As an operator, I want blank lines separating tables, so that I can see where one ends and the next begins.
6. As an operator, I want each table heading kept with its table, so that I can identify a table without searching surrounding text.
7. As an operator, I want legends, diagnostics, and population sections separated, so that I can distinguish explanations from data.
8. As an operator, I want every numeric rank colored, so that rank emphasis is consistent across compact and detail tables.
9. As an operator, I want tied combinations to share a color sampled at their group's midpoint, so that color reflects the whole group's position.
10. As an operator, I want green at the best end, yellow at the midpoint, and red at the worst end, so that I can interpret the gradient consistently.
11. As an operator, I want rank colors based on occupied population positions rather than score magnitudes, so that colors describe relative ranking.
12. As an operator, I want all-tied and single-combination populations to appear yellow, so that the midpoint rule remains consistent in edge cases.
13. As an operator, I want each comparison variant's tied groups evaluated separately within the shared population, so that differences in ties receive appropriate colors.
14. As an operator, I want the same combination's rank color to match between compact and detailed versions of a report, so that repeated values convey the same meaning.
15. As an operator, I want unavailable ranks to remain neutral, so that missing evidence cannot appear to have a performance position.
16. As an operator, I want the reports readable without color, so that I can use a monochrome terminal or saved text output.
17. As an operator, I want narrow tables to retain complete identifiers and values, so that improved borders do not lose information.
18. As an operator, I want paired variant columns kept together when tables split, so that I can compare the same metric side by side.
19. As an operator, I want unchanged scores, competition ranks, and comparison populations, so that presentation improvements do not alter analytical results.
20. As an operator, I want updated manual-testing instructions and examples, so that I can verify the appearance and color rules myself.

## Implementation Decisions

### Shared table style

- Apply the view-details style to the view grid, compact comparison, and all score/evidence tables, including excluded-population tables and narrow-width column groups.
- Use complete rectangular outer borders, bold headers, vertical separators, and horizontal separators between data rows. Preserve readable Unicode box drawing and terminal-cell-aware sizing.
- Keep the existing score/evidence organization, metric grouping, actual variant identifiers, diagnostic associations, and unavailable-value convention.
- Preserve long-label wrapping, complete counters and percentage precision, paired comparison columns, and the stationary-score pair with its change column. Border overhead must be included in width calculations. On exceptionally narrow terminals, preserve information rather than crop it.
- Centralize shared presentation conventions where useful so the commands cannot drift into different border or color rules. Exact module organization is an implementation choice, not a requirement for a new framework.

### Spacing

- Place one blank line before each table block and after its final border. A heading belongs immediately above its table with no intervening blank line; the preceding blank line belongs before that heading.
- Separate legends, diagnostics, included/excluded sections, and the transition to details with a blank line. Avoid accumulating extra blank lines where adjacent rules describe the same boundary.
- Keep wrapped headings and multiline cells inside their own table structure. Blank lines separate logical blocks, not individual lines of a heading or cell.

### Tied-group midpoint color

Use a fixed gradient with green at position 0, yellow at 0.5, and red at 1. Sample between these explicit color stops; do not use a direct green-to-red blend that misses yellow. Exact terminal-compatible shades are implementation choices, but the middle must visibly be yellow.

Each eligible model-condition combination occupies an equal-sized slot along the gradient, ordered from best to worst. An exact-score tie spans all slots occupied by its members. Every member receives the color at the center of that span. This is a presentation grouping, not a change to competition ranks or exact-score tie detection.

For population size N, a group with competition rank r and k members occupies slots r through r+k−1. Its normalized gradient position is (r−1+k/2)/N. There is no color calculation for an empty population.

Confirmed four-combination examples:

| Displayed ranks | Group midpoint positions from the green end |
| --- | --- |
| 1, 2, 3, 4 | 12.5%, 37.5%, 62.5%, 87.5% |
| 1, 1, 3, 3 | rank 1: 25%; rank 3: 75% |
| 1, 1, 1, 4 | rank 1: 37.5%; rank 4: 87.5% |
| 1, 2, 2, 2 | rank 1: 12.5%; rank 2: 62.5% |
| 1, 1, 1, 1 | all members: 50%, yellow |

A single eligible combination is also yellow. Finite groups sample inside the gradient, so an untied first or last rank need not use the exact endpoint shade. Yellow means the middle of the ranking population, not an average stationary acceptability score or a claim about absolute quality.

### Population and color consistency

- For view, N includes all rankable combinations in the selected variant. Derive colors from this complete population, not from a condition column, a split table, or visible row order.
- For compare, N includes only combinations rankable in both variants. Each variant computes its own exact-score groups within that shared population.
- Do not require equal rank numbers across comparison variants to have equal colors: a different tie-group size can give the same rank a different midpoint.
- Apply each computed rank color wherever that rank appears in the report, including the compact comparison's BEFORE/AFTER columns and detailed rank columns. Splitting tables must not recalculate colors.
- A standalone view and a comparison can legitimately differ because their ranking populations differ.
- Missing, unrankable, and excluded comparison ranks remain neutral. Valid numeric ranks based on one-direction-only evidence still receive their group's color; warnings remain visible.
- Scores, evidence counters, score differences, and movement indicators retain their existing formatting. Color continues to mean relative ranking, not confidence or absolute quality.
- Respect terminal color availability. Redirected output contains no color escapes even when color-forcing environment variables are set. Borders, rank numbers, and diagnostics remain understandable without color.

### Existing behavior and documentation

Keep command syntax, optional details, CSV input, exact arithmetic, tie handling, row ordering, validation, shared-population exclusions, and offline operation unchanged. Update current usage and manual-testing guidance to cover matching table styles, spacing, all rank locations, and the confirmed tie examples. Adapt operator assertions where presentation changes affect them.

## Testing Decisions

Retain the already approved public CLI input/output seam. Exercise actual command parsing and rendering with saved evidence fixtures. No new internal testing seam is needed. Existing view-grid, detail-table, Unicode alignment, narrow-width, forced-color redirection, and operator workflow tests provide prior art.

Good tests establish externally visible behavior and associations. Check that borders enclose the correct rows, headings identify their values, spacing separates logical blocks, and long Unicode identifiers and large counters remain complete. Avoid full-output snapshots tied to incidental padding or tests that merely call private color helpers.

Use terminal-capable CLI execution to verify actual rank-cell colors. Build independently calculated fixtures for each confirmed tie example, all-tied and singleton populations, different tie patterns between variants, and unrankable/excluded evidence. Check that all members of a tied group share a color, rank colors match across compact/details and column splits, and comparison colors use the shared population rather than standalone ranks. Preserve regression coverage for exact ties that would be misclassified by rounded percentages.

Verify both color-enabled terminal output and plain redirected output, including forced-color environment settings. Empty populations must produce explanations without division errors. Retain the existing export-to-report and offline-repeatability workflow checks, adapting observable-output assertions without changing service behavior.

Manually inspect both commands with and without details at ordinary and narrow widths, using ties and long identifiers. Confirm readability of borders and headers, visible blank-line boundaries, and the green–yellow–red progression. Automated arithmetic checks alone are insufficient evidence for visual acceptance.

## Out of Scope

- New commands, flags, CSV report output, interactive navigation, browser reports, or image exports.
- Changes to evidence collection, service APIs, database schemas, CSV contracts, scoring, competition ranks, or comparison eligibility.
- Coloring scores, counters, movement indicators, or warnings with new semantic rules.
- Absolute-quality thresholds, confidence claims, average-score color mapping, or convergence verdicts.
- A global color scale shared across independent controls or populations.

## Further Notes

This specification supersedes the earlier highest-rank color interpolation and inconsistent table styles in the terminal-visualizations and detail-tables work. Their remaining analytical and information-preservation requirements still apply. The shared-population-size and per-variant-extrema alternatives discussed during grilling were not selected; the user explicitly chose tied-group midpoint sampling.

The existing glossary and offline-reporting architecture remain applicable. This presentation change introduces no new domain term or architectural decision requiring a glossary entry or ADR. The user's screenshots and hand-drawn gradient informed the design; personal terminal details and attachment paths are not repository examples.

## Comments

### 2026-11-21: Published using to-spec

The user confirmed shared boxed-table styling and spacing, then confirmed the four midpoint examples, yellow for all-tied/singleton populations, and separate tie grouping per comparison variant. The previously approved CLI and export/report testing seams remain in use. Status indicates readiness for ticket decomposition; implementation has not started.


### Implementation handoff

Both tickets are delivered on report-formatting. Integration commit 001efd3 and
review-fix commit cd93d04 implement this specification. All 138 tests, strict mypy,
and post-fix disposable Compose/offline/restart checks pass. Both local-review
findings are resolved; CodeRabbit completed with zero findings. The integration
review record distinguishes reviewed code from later verified fixes. Worktrees
are cleaned up. Next: operator manual acceptance of the updated reports.

Tracker convention: `ready-for-agent` is a readiness label, not a delivery state. Per `docs/agents/issue-tracker.md`, retain the five triage labels and read checked acceptance criteria and dated handoffs for completion. No completed-status label exists.
