# Tabular visualization details

Status: ready-for-agent
Blocked by: None

## Problem Statement

The view and compare commands render their optional details as long name/value blocks. Operators need aligned tables that make scores and supporting evidence easy to scan across model-condition combinations and evaluation variants.

## Solution

Replace the name/value blocks produced by `--details` on both commands with tables. Keep the compact visualization first, followed by details. Preserve the commands, all available information, offline CSV input, calculations, exact counters, percentage precision, ranking rules, and shared-population comparison semantics established in the terminal-visualizations spec.

This is a follow-up presentation requirement to that spec. It does not add CSV output, interactive navigation, or new analytics. Existing domain vocabulary remains unchanged; no new glossary entry or ADR is needed.

## User Stories

1. As an operator, I want to see detailed reports as aligned tables, so that I can scan values without reading repeated name/value blocks.
2. As an operator, I want to keep the compact visualization before the details, so that I can understand the overall ranking before inspecting its evidence.
3. As an operator, I want to request tables with the existing details option on either command, so that I can use a familiar interface.
4. As an operator, I want to see scores separately from evidence counters, so that I can compare performance without an excessively wide table.
5. As an operator, I want to see model and condition on each row, so that I can identify the combination each value describes.
6. As an operator, I want to see rank, stationary acceptability, and observed acceptability together, so that I can distinguish preference-oriented scores from observed history.
7. As an operator, I want to see exact holding durations with millisecond units, so that I can inspect the accumulated evidence without losing precision.
8. As an operator, I want to see both directional user-initiated transition counts, so that I can understand the basis of each stationary score.
9. As an operator, I want to see readable headings and explicit units, so that I can interpret the tables without knowing internal field names.
10. As an operator, I want to see one row per combination with paired variant columns, so that I can compare variants side by side.
11. As an operator, I want to see actual variant identifiers above their values, so that I can know which measurement definition each column represents.
12. As an operator, I want to see the stationary percentage-point change next to both scores, so that I can understand the magnitude and direction of the difference.
13. As an operator, I want to see the comparison direction explained, so that I can avoid mistaking variant order for observation chronology.
14. As an operator, I want to retain shared-population comparison ranks, so that I can avoid misleading movements caused by different populations.
15. As an operator, I want to see excluded combinations with available scores and evidence, so that I can understand what could not be compared.
16. As an operator, I want to distinguish unavailable values from actual zero values, so that I can avoid interpreting absent evidence as a measured result.
17. As an operator, I want to see warnings and explanations below the tables labeled by model, condition, and variant, so that I can connect each diagnostic to its evidence.
18. As an operator, I want to see unrankable combinations with all available evidence, so that I can investigate why a rank cannot be calculated.
19. As an operator, I want to see wide tables split into metric groups with repeated identifiers, so that I can read details in a narrow terminal.
20. As an operator, I want to keep each pair of variant columns together when tables split, so that I can compare the same metric without looking across separate tables.
21. As an operator, I want to read complete long identifiers and large counters, so that I can avoid losing information through truncation.
22. As an operator, I want to receive deterministic ordering and unchanged exact tie handling, so that I can reproduce results from the same evidence.
23. As an operator, I want to read plain redirected output without color escapes, so that I can save readable text reports.
24. As an operator, I want to produce reports from saved evidence while the service is offline, so that I can inspect evidence independently of deployment.
25. As an operator, I want to follow updated help and manual-testing instructions, so that I can verify the new presentation using documented commands.

## Implementation Decisions

### Table organization

Use two logical tables: scores and evidence. Both identify each row's model and condition. Use readable headings instead of raw internal field names and make units explicit.

The score table contains rank, stationary acceptability percentage, and observed acceptability percentage. The evidence table contains acceptable and unacceptable holding durations in milliseconds and both directional user-initiated transition counts. Keep existing six-decimal percentage precision and exact integer evidence values. Grouped integer digits may improve readability without changing values.

For a single variant, identify the variant above the tables and display one row per observed model-condition combination. Preserve ranked order, deterministic ties, and the placement of unrankable combinations after ranked combinations. Missing grid cells have no evidence record and need no fabricated detail rows.

### Comparison columns

Display one row per model-condition combination. For each metric, place the first and second variant's values in adjacent columns, labeled with their actual variant identifiers. The first variant is BEFORE and the second is AFTER; explain this direction once without implying chronological observations.

Do not use separate BEFORE and AFTER rows. That earlier interview proposal was superseded by the user's request for paired variant columns.

Next to the stationary acceptability pair, show a signed Change (pp) column. Explain that it is AFTER minus BEFORE, in percentage points. For example, 75% followed by 80% produces +5 percentage points. Preserve the existing exact calculation and presentation precision. This example uses shortened percentages only to explain the layout.

Keep included combinations in AFTER rank order with deterministic model/condition tie ordering. Keep excluded combinations identifiable and separate from the included population, retaining any available scores and evidence for each side. Do not manufacture comparison ranks or percentage-point changes for excluded combinations.

### Narrow terminals and long identifiers

When a logical table does not fit, print successive column groups with model and condition repeated. Split between metric groups, keeping each metric's two variant columns together. Keep the stationary score pair and its change column together. Wrap long model, condition, variant, and heading text within cells without silent truncation or loss of value association. Preserve complete numerical values.

For example, a wide evidence table may show acceptable-duration and unacceptable-duration pairs together. A narrower terminal shows an acceptable-duration table followed by an unacceptable-duration table, each with model, condition, and the two variant columns. Apply the same grouping principle to the single-variant details.

Keep output deterministic for the same evidence, options, and terminal width. Color is not required to understand any detail, and redirected output must contain no terminal color escapes, including when color-forcing environment variables are present.

### Diagnostics and unavailable values

Put warnings, unrankability reasons, and exclusion explanations below the tables. Explicitly associate each explanation with its model, condition, and variant. Preserve all relevant reasons and the distinction between an absent side and observed but unrankable evidence.

Use a clear unavailable-value marker with a legend. Never substitute zero for missing evidence or an uncomputable score. Actual zero counters and valid zero-percent scores remain numeric. A row with no warning does not need an artificial diagnostic.

### Acceptance criteria

- [x] Both commands retain the compact visualization first and show tabular details only when requested.
- [x] Scores and evidence appear in separate logical tables with readable labels and explicit units.
- [x] Single-variant details preserve every observed combination's available scores, rank, counters, and explanations.
- [x] Comparison details use one row per combination with adjacent variant columns for each metric, labeled with the actual variant identifiers.
- [x] Stationary comparison scores have a signed percentage-point change column and an AFTER-minus-BEFORE legend.
- [x] Included and excluded comparisons preserve their existing population rules, ordering, available evidence, and unavailable values.
- [x] Warnings and explanations appear below tables and identify the affected model, condition, and variant.
- [x] Narrow output splits between metric groups, repeats identifying columns, and preserves paired variant values together.
- [x] Long identifiers and large counters remain complete and associated with their values.
- [x] Calculations, ties, precision, actual zero values, offline operation, validation, and no-color redirection behavior remain unchanged.
- [x] Help and current usage documentation, including manual-testing instructions, describe the tabular details; operator workflow assertions use the new output.
- [x] Automated CLI tests and manual terminal inspection verify values, row/column associations, narrow layouts, and readability for both commands.

## Testing Decisions

Use the already agreed CLI input/output seam with independently calculated evidence fixtures. Check values and their associations rather than the presence of unrelated substrings or exact decorative borders. Cover paired variants, positive/negative/zero changes, exact ties, one-direction-only warnings, excluded/absent/unrankable combinations, long identifiers, large integers, narrow output, and redirected output.

Adapt existing end-to-end export/report assertions to the table layout and retain offline repeatability checks. Inspect the actual terminal output at ordinary and narrow widths; passing arithmetic tests alone does not establish readable presentation.

The modules under test are the public view and compare commands and their terminal presentation. Existing CLI ranking, comparison, grid-layout, forced-color redirection, and offline operator-workflow tests provide prior art. Exercise public command parsing and output; do not test private rendering helpers or mock internal collaborators. No new seam is introduced. The CLI and real-service export/report workflow seams were already approved in this session and remain the testing contract.

## Out of Scope

- Changes to scoring, evidence collection, database schemas, service endpoints, or CSV input/export contracts.
- Calculated CSV output, browser or HTML reports, interactive navigation, and additional commands or flags.
- Changes to the compact default visualizations, ranking populations, confidence estimates, or convergence verdicts.
- Renaming domain concepts or introducing new glossary entries or ADRs for this presentation change.

## Further Notes

This specification supersedes the earlier detail-tables draft and narrows the follow-up to the agreed optional-detail presentation. The existing terminal-visualizations specification continues to govern unchanged behavior. Rendering helpers may be shared between the commands where appropriate; exact borders, widths, and unavailable markers are implementation choices constrained by readability and information preservation.

Published to the local Markdown tracker using to-spec. Status is ready-for-agent for ticket decomposition, not a claim of implementation completion. Two implementation tickets have been delivered; see their completion notes.

## Comments

The grill-with-docs interview confirmed scope for both commands, separate score/evidence tables, diagnostics below tables, paired variant columns instead of paired rows, column grouping on narrow terminals, and a percentage-point change column beside stationary scores. The final Q5 and Q6 confirmations completed the design. Implementation and final reviews are complete.


### Integration outcome, 2026-11-20

Both tickets are merged. Seventy tests, strict mypy, disposable Compose and offline
workflow checks pass. Local Standards and Spec review findings are resolved in the
commit containing this note. CodeRabbit could not authenticate and has not reviewed
this work; the next action is coderabbit auth login --agent followed by the scoped
review. The integration review record preserves the review baseline and results.


### Final review completion, 2026-11-21

CodeRabbit completed after authentication renewal and reported two minor findings.
Both were addressed and verified with 31 reporting tests and strict mypy. This
supersedes the earlier authentication blocker. Both tickets and the integration
review record contain the final disposition. The next step is operator manual
acceptance of the detail tables using the updated manual-testing guide.
