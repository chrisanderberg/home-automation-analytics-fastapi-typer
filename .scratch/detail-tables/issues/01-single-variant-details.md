# 01: Show single-variant details as tables

**What to build:** Make the existing view command's optional details readable as separate score and evidence tables after the compact grid. Preserve every observed model-condition combination's available information and explain warnings below the tables, including on narrow terminals.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Without the details option, the existing compact visualization remains unchanged. With details, display the grid first, followed by score and evidence tables instead of name/value blocks.
- [ ] Identify the selected variant above the tables. Each row identifies its model and condition. Preserve rank order, deterministic ties, and unrankable combinations after ranked combinations; do not fabricate rows for absent grid cells.
- [ ] The score table contains rank, stationary acceptability percentage, and observed acceptability percentage. The evidence table contains both holding durations in milliseconds and both directional user-initiated transition counts.
- [ ] Use readable headings and explicit units, preserving exact integer counters and existing six-decimal percentage precision.
- [ ] Put warnings and all unrankability reasons below the tables, explicitly associated with model, condition, and variant. Preserve one-direction-only warnings without inventing diagnostics for ordinary rows.
- [ ] Explain an unavailable-value marker in a legend. Keep unavailable values distinct from actual zero counters and valid zero-percent scores.
- [ ] When tables exceed terminal width, split between metric groups and repeat model and condition columns. Wrap complete identifiers and headings without silent truncation, retaining complete numeric values and their associations.
- [ ] Output remains deterministic for the same input, options, and width. Details remain readable without color; redirected output has no color escapes even under color-forcing environment settings.
- [ ] Preserve input validation, exact arithmetic, tie handling, header-only behavior, offline operation, and the existing CSV evidence contract.
- [ ] Update help, current usage documentation, manual-testing instructions, and standalone operator-workflow assertions for tabular details. Preserve the currently implemented comparison behavior.
- [ ] CLI tests verify actual row/column value associations, complete wrapped labels, large counters, unavailable and zero values, warnings, ties, narrow layout, and redirected output. Adapt existing export/report and offline repeatability checks.
- [ ] Inspect actual terminal output at ordinary and narrow widths and record whether scores, evidence, and diagnostics are readable.

## Validation and scope

Follow the approved detail-tables specification. Test through the existing public CLI input/output seam with independently calculated fixtures, not private rendering helpers or decorative border snapshots. Existing reporting, grid, forced-color, and operator-workflow tests provide prior art. Keep service behavior and the compact default visualization unchanged.

This ticket is independently deliverable. Shared presentation helpers may be introduced when needed for this behavior, but do not build speculative comparison support. Sequential implementation is recommended for coordination, not required by a blocking edge.

## Comments

The user approved this two-ticket breakdown through to-tickets. Implementation has not started.
