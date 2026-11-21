# 01: Show single-variant details as tables

**What to build:** Make the existing view command's optional details readable as separate score and evidence tables after the compact grid. Preserve every observed model-condition combination's available information and explain warnings below the tables, including on narrow terminals.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] Without the details option, the existing compact visualization remains unchanged. With details, display the grid first, followed by score and evidence tables instead of name/value blocks.
- [x] Identify the selected variant above the tables. Each row identifies its model and condition. Preserve rank order, deterministic ties, and unrankable combinations after ranked combinations; do not fabricate rows for absent grid cells.
- [x] The score table contains rank, stationary acceptability percentage, and observed acceptability percentage. The evidence table contains both holding durations in milliseconds and both directional user-initiated transition counts.
- [x] Use readable headings and explicit units, preserving exact integer counters and existing six-decimal percentage precision.
- [x] Put warnings and all unrankability reasons below the tables, explicitly associated with model, condition, and variant. Preserve one-direction-only warnings without inventing diagnostics for ordinary rows.
- [x] Explain an unavailable-value marker in a legend. Keep unavailable values distinct from actual zero counters and valid zero-percent scores.
- [x] When tables exceed terminal width, split between metric groups and repeat model and condition columns. Wrap complete identifiers and headings without silent truncation, retaining complete numeric values and their associations.
- [x] Output remains deterministic for the same input, options, and width. Details remain readable without color; redirected output has no color escapes even under color-forcing environment settings.
- [x] Preserve input validation, exact arithmetic, tie handling, header-only behavior, offline operation, and the existing CSV evidence contract.
- [x] Update help, current usage documentation, manual-testing instructions, and standalone operator-workflow assertions for tabular details. Preserve the currently implemented comparison behavior.
- [x] CLI tests verify actual row/column value associations, complete wrapped labels, large counters, unavailable and zero values, warnings, ties, narrow layout, and redirected output. Adapt existing export/report and offline repeatability checks.
- [x] Inspect actual terminal output at ordinary and narrow widths and record whether scores, evidence, and diagnostics are readable.

## Validation and scope

Follow the approved detail-tables specification. Test through the existing public CLI input/output seam with independently calculated fixtures, not private rendering helpers or decorative border snapshots. Existing reporting, grid, forced-color, and operator-workflow tests provide prior art. Keep service behavior and the compact default visualization unchanged.

This ticket is independently deliverable. Shared presentation helpers may be introduced when needed for this behavior, but do not build speculative comparison support. Sequential implementation is recommended for coordination, not required by a blocking edge.

## Comments

The user approved this two-ticket breakdown through to-tickets. Implementation has not started.

### Implementation handoff, 2026-11-20

Implementation commit: d845205318936da8b1653ac0235d5c0cd295fc43.
Branch ancestry confirmed against detail-tables at baseline
954163c826d4a7f2dd8db1be5f106c411cb8ff42 before editing.

Added a command-specific detail renderer. Compact default output and comparison
rendering remain unchanged. Updated CLI help, usage, manual inspection instructions,
and operator-workflow view assertions. Existing HTTP export and offline repeatability
checks still exercise the public workflow with the updated assertions.

Verification:
- TDD tracer test failed against name/value output, then passed with associated
  score/evidence table rows. Additional narrow coverage passed on first run.
- uv run pytest tests/test_view.py tests/test_reporting.py tests/test_comparison.py:
  24 passed. Includes existing arithmetic, ties, unavailable/zero values, reasons,
  exact large counters, and new wrapped identifier/value association checks.
- uv run mypy src scripts tests: strict checking passed for 20 files.
- Full pytest attempted: 24 passed, 40 setup errors because TEST_DATABASE_URL
  was not configured. These are not successful service test results.
- Inspected actual CLI output at widths 120 and 40. Scores, evidence and diagnostics
  are readable; at 40 columns headings wrap across several lines and metric groups
  repeat model/condition. Numeric values remain intact. At physically smaller widths
  than the minimum identifier and numeric cells, output may require horizontal scrolling.

Acceptance boxes record delivered implementation and CLI verification, not completion
of parent integration validation. PostgreSQL export/report execution and Compose
remain pending parent verification. Local review: not run, pending parent.
CodeRabbit: not run, pending parent. No deployment was touched.

Next action: parent merges this branch and runs the real PostgreSQL/operator workflow
and Compose checks, then local review and CodeRabbit against the integration diff.


### Integrated validation and review fixes, 2026-11-20

Integrated on detail-tables at merge 7ba2a9155521ab45250d3183320303ce363ded1a;
review fixes and this note are in the containing commit. Full suite: 70 passed
against isolated real PostgreSQL. Strict mypy: 25 files passed. Disposable Compose,
offline repeatability, restart persistence and retry protection passed. Local
Standards review found one maintenance issue and Spec review found two presentation
issues; all are addressed. See the integration review record for evidence.

This supersedes earlier pending database/Compose and local-review notes. CodeRabbit
remains pending: the attempted run failed with reauthentication_required before
reviewing. Run coderabbit auth login --agent, then rerun the scoped review. Checked
acceptance criteria describe implemented and validated behavior, not a completed
CodeRabbit review.


### CodeRabbit completion, 2026-11-21

Supersedes the authentication blocker above. CodeRabbit completed against head
169229c35a9cf2b99400b8efa36ef0856c0b6b0d with two minor findings. Both are fixed:
narrow Unicode identifier preservation and the manual guide's N/A marker.
A CLI regression failed before the Unicode fix and passes afterward. All 31
reporting tests and strict mypy pass. Details are in the integration review record.
The fixes and this note are in the containing commit. No review blockers remain.
