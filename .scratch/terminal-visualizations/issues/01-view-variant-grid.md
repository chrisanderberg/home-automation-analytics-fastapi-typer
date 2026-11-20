# 01: View a variant as a rank grid

**What to build:** Let an operator view one evaluation variant from a saved evidence CSV with the simple view command. Show global ranks in a compact model-by-condition grid, with optional evidence details. Replace the old standalone ranking interface and update its documented and automated workflows in the same slice.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] The view command accepts the input CSV and variant as positional arguments and produces a grid without requiring extra options.
- [ ] The heading identifies the selected variant and explains that ranks cover all rankable model-condition combinations within it. Rows are models and columns are conditions represented in that variant's evidence.
- [ ] Cells show global ranks based on exact stationary acceptability. Preserve competition ties, deterministic ordering, existing display rounding, and the distinction from observed acceptability. Reordering input rows does not change results.
- [ ] Default output omits routine scores and evidence counters. Rank colors reinforce relative order, with better ranks toward green and worse ranks toward red; equal ranks receive equal treatment. A legend explains the display without implying absolute quality or confidence thresholds.
- [ ] An absent combination displays an em dash; an observed but unrankable combination displays a question mark. List each unrankable combination and all its reasons below the grid.
- [ ] One-direction-only evidence retains its eligible rank, including scores of zero or one hundred percent, with a warning marker and explanation visible by default.
- [ ] The details option appends identifiers, ranks where available, stationary and observed acceptability, all four evidence counters, and diagnostic explanations after the grid. Clearly label unavailable values.
- [ ] Every rank, marker, and warning remains understandable without color. Redirected output is readable text with no color escapes.
- [ ] Wide grids split into successive condition-column groups with repeated model labels. Long identifiers wrap without silent truncation or loss of label-to-value association.
- [ ] Preserve offline operation, the existing seven-column input contract, header-only explanations, and validation of malformed CSV, duplicate combinations, invalid counters, and unavailable variants.
- [ ] Remove the old rank command and its variant and format options without compatibility aliases. Do not offer calculated CSV output from view. Obsolete standalone invocations fail clearly.
- [ ] Update standalone examples in CLI help, the README, manual-testing instructions, and operator workflows to use view. Export-and-view checks assert the new terminal results instead of calculated CSV reports, including offline repeatability.
- [ ] Automated CLI input/output tests cover the above behavior with independently calculated fixtures. Manually inspect representative colored and plain grids, including narrow output and long identifiers, and record the result.

## Validation and scope

Use the agreed public CLI input/output seam, exercising real argument parsing and rendering. Preserve analytical regression coverage without coupling assertions to private helpers or incidental border characters. Keep the service's evidence export unchanged.

This ticket owns the standalone workflow. The comparison interface is owned by ticket 02 and need not change here. Preserve whichever comparison interface is currently implemented so the complete operator workflow remains runnable after this slice. Shared code is a coordination concern, not a blocking dependency.

Rendering library, border characters, warning marker, stable axis ordering, palette, and noninteractive width fallback are implementation choices subject to the approved terminal-visualizations spec. No new domain terms, interactive menus, network fetching, or output formats are required.

## Comments

### 2026-11-20: Approved breakdown

Created from the approved terminal-visualizations spec using to-tickets. Both tickets have no blockers; sequential implementation is recommended because they touch shared CLI and operator-workflow code. Implementation and validation have not started.
