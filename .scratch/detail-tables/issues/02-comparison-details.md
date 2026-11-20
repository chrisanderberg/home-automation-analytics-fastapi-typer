# 02: Show comparison details with paired variant columns

**What to build:** Make the existing compare command's optional details readable as separate score and evidence tables with one row per model-condition combination and adjacent variant columns for each metric. Show stationary percentage-point changes beside the scores, preserving exclusions and all available evidence.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Without the details option, the existing compact comparison remains unchanged. With details, show the compact comparison first, followed by score and evidence tables instead of name/value blocks.
- [ ] Use one row per model-condition combination, not separate BEFORE and AFTER rows. For each metric place both variant values in adjacent columns labeled with their actual variant identifiers.
- [ ] The score table contains both variants' ranks, stationary acceptability percentages, and observed acceptability percentages. The evidence table contains both variants' four evidence counters with readable headings and explicit millisecond/count units.
- [ ] Place a signed Change (pp) column beside the stationary score pair. Explain that change is AFTER minus BEFORE, and that variant ordering does not imply observation chronology. Preserve exact calculation and six-decimal percentage precision.
- [ ] Retain shared-population ranks and AFTER rank ordering, with deterministic model/condition tie ordering. Keep excluded combinations identifiable and separate while preserving each side's available scores and evidence; do not fabricate comparison ranks or differences for exclusions.
- [ ] Put warnings, exclusion explanations, and all applicable unrankability reasons below the tables. Each explanation identifies its model, condition, and variant, including one-direction-only evidence.
- [ ] Use a clear unavailable-value marker and legend. Distinguish absent evidence and uncomputable values from actual zero counters or valid zero-percent scores.
- [ ] On narrow terminals, split between metric groups, repeating model and condition. Keep each variant pair together and keep the stationary score pair with its change column. Wrap full identifiers and headings without silent truncation and preserve complete numeric values.
- [ ] Preserve deterministic output, exact counters, existing precision, ties, empty/shared-population explanations, input validation, and offline operation. Redirected output contains no color escapes even under color-forcing environment settings.
- [ ] Update help, current usage documentation, manual-testing instructions, and comparison operator-workflow assertions. Preserve the currently implemented standalone view behavior.
- [ ] CLI tests verify paired row/column associations, positive/negative/zero score changes, ties, exclusions, absent and unrankable sides, warnings, long identifiers, large counters, narrow grouping, and plain redirection. Adapt export/report and offline repeatability checks.
- [ ] Inspect actual terminal output at ordinary and narrow widths and record whether variant comparisons and associated diagnostics are readable.

## Validation and scope

Follow the approved detail-tables specification. Use the existing public CLI input/output seam with independent worked examples. Assert that the correct values belong to the correct combination, metric, and variant; avoid unrelated substring checks and tests of private helpers. Existing comparison, layout, forced-color, and operator-workflow tests provide prior art.

This ticket is independently deliverable and does not require the single-variant tables. Reuse existing presentation helpers when suitable, but do not change analytics, service contracts, compact default output, or introduce new commands or output formats. Sequential implementation is recommended to coordinate shared code, not imposed as a dependency.

## Comments

The user approved this two-ticket breakdown through to-tickets. Implementation has not started.
