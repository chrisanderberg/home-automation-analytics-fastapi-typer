# 01: View a variant as a rank grid

**What to build:** Let an operator view one evaluation variant from a saved evidence CSV with the simple view command. Show global ranks in a compact model-by-condition grid, with optional evidence details. Replace the old standalone ranking interface and update its documented and automated workflows in the same slice.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] The view command accepts the input CSV and variant as positional arguments and produces a grid without requiring extra options.
- [x] The heading identifies the selected variant and explains that ranks cover all rankable model-condition combinations within it. Rows are models and columns are conditions represented in that variant's evidence.
- [x] Cells show global ranks based on exact stationary acceptability. Preserve competition ties, deterministic ordering, existing display rounding, and the distinction from observed acceptability. Reordering input rows does not change results.
- [x] Default output omits routine scores and evidence counters. Rank colors reinforce relative order, with better ranks toward green and worse ranks toward red; equal ranks receive equal treatment. A legend explains the display without implying absolute quality or confidence thresholds.
- [x] An absent combination displays an em dash; an observed but unrankable combination displays a question mark. List each unrankable combination and all its reasons below the grid.
- [x] One-direction-only evidence retains its eligible rank, including scores of zero or one hundred percent, with a warning marker and explanation visible by default.
- [x] The details option appends identifiers, ranks where available, stationary and observed acceptability, all four evidence counters, and diagnostic explanations after the grid. Clearly label unavailable values.
- [x] Every rank, marker, and warning remains understandable without color. Redirected output is readable text with no color escapes.
- [x] Wide grids split into successive condition-column groups with repeated model labels. Long identifiers wrap without silent truncation or loss of label-to-value association.
- [x] Preserve offline operation, the existing seven-column input contract, header-only explanations, and validation of malformed CSV, duplicate combinations, invalid counters, and unavailable variants.
- [x] Remove the old rank command and its variant and format options without compatibility aliases. Do not offer calculated CSV output from view. Obsolete standalone invocations fail clearly.
- [x] Update standalone examples in CLI help, the README, manual-testing instructions, and operator workflows to use view. Export-and-view checks assert the new terminal results instead of calculated CSV reports, including offline repeatability.
- [x] Automated CLI input/output tests cover the above behavior with independently calculated fixtures. Manually inspect representative colored and plain grids, including narrow output and long identifiers, and record the result.

## Validation and scope

Use the agreed public CLI input/output seam, exercising real argument parsing and rendering. Preserve analytical regression coverage without coupling assertions to private helpers or incidental border characters. Keep the service's evidence export unchanged.

This ticket owns the standalone workflow. The comparison interface is owned by ticket 02 and need not change here. Preserve whichever comparison interface is currently implemented so the complete operator workflow remains runnable after this slice. Shared code is a coordination concern, not a blocking dependency.

Rendering library, border characters, warning marker, stable axis ordering, palette, and noninteractive width fallback are implementation choices subject to the approved terminal-visualizations spec. No new domain terms, interactive menus, network fetching, or output formats are required.

## Comments

### 2026-11-20: Approved breakdown

Created from the approved terminal-visualizations spec using to-tickets. Both tickets have no blockers; sequential implementation is recommended because they touch shared CLI and operator-workflow code. Implementation and validation have not started.


### 2026-11-20: Implementation handoff

Implementation is in the commit containing this note on `t3/view-variant-grid`.
The branch began at integration baseline `bdd2d2d9622ca405256b599c467b2d40861a59a1`.
Merged the latest local `terminal-visualizations` tip before handoff; already up to date.

Implemented positional view, optional details, grouped rank grids, relative colors,
markers and diagnostics. Preserved exact calculations and comparison behavior.
Updated standalone docs and operator report/offline checks. Rich is an explicit dependency.

Verification actually run:
- Initial CLI grid test failed because view did not exist, then passed after implementation.
- Adapted analytical CLI regressions exposed rendering-width assertions; corrected the
  test terminal width while retaining exact expected arithmetic.
- `uv run pytest tests/test_reporting.py tests/test_comparison.py tests/test_view.py -q`: 21 passed.
- `uv run mypy src tests scripts`: strict checks passed for 19 files.
- `git diff --check`: passed.
- Operator reports and saved-output repeatability passed against the operator fixture CSV.
- Inspected actual PTY output with truecolor at 40 columns and redirected plain output.
  Long model and condition identifiers wrapped completely, condition groups repeated
  model labels, and ranks, missing cells, unrankable cells and warnings remained distinct.
  Color progressed from green through intermediate colors to red.

Remaining verification gaps: the real HTTP/PostgreSQL workflow was not run because
TEST_DATABASE_URL is unset and Docker socket access is denied. Resume it with an
accessible test PostgreSQL administrator URL using `uv run pytest tests/test_workflow.py`.
Color was manually inspected; automated assertions cover plain output and grouping.
Local integration review: pending parent execution. CodeRabbit: pending parent execution.
Acceptance checkboxes record implemented behavior, not completion of these pending reviews.

### 2026-11-20: Integration validation complete

Both implementations are merged on `terminal-visualizations` at `d9df36c`.
The review-fix commit containing this note completes the handoff. All 62 tests
passed with isolated real PostgreSQL; strict mypy passed; disposable Compose
export/report/offline/restart validation passed. Local Standards and Spec findings
and the completed CodeRabbit finding were fixed and regression-tested. See the
integration review record for separate results and scope. Earlier pending database
and review notes above are historical and are now resolved. No remaining ticket
implementation blockers. The coordinator removed the merged, clean implementer worktrees. Next action:
manual acceptance of the integration branch.
