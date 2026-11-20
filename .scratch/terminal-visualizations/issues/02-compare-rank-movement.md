# 02: Compare variants with rank movement

**What to build:** Let an operator compare two evaluation variants from a saved evidence CSV using positional variant arguments. Show a compact list ordered by the second variant's rank, with explicit movement indicators, exclusions, and optional evidence details. Replace the old comparison interface and update its documented and automated workflows in the same slice.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] The compare command accepts the input CSV, BEFORE variant, and AFTER variant as positional arguments and produces the comparison list without extra options. Identify both variants and explain that BEFORE and AFTER indicate comparison direction, not observation chronology.
- [ ] Recompute both rankings over only the model-condition combinations rankable in both variants and label the shared population. Preserve existing exact stationary calculations and competition ranks.
- [ ] Show model, condition, BEFORE rank, AFTER rank, and movement. Order rows by AFTER rank, best first, with ties ordered by model then condition identifier.
- [ ] Display an upward arrow and places gained when the rank number decreases, a downward arrow and places lost when it increases, and an equals sign when unchanged. Calculate movement from competition ranks rather than row positions.
- [ ] List excluded combinations separately with the relevant variant and all applicable absence or unrankability reasons. Keep one-direction-only warnings visible for included combinations.
- [ ] Explain when no common rankable population exists without implying agreement or inventing ranks.
- [ ] Default output remains compact, omitting routine scores and counters. The details option appends both variants' ranks, stationary and observed acceptability, evidence counters, stationary percentage-point difference, and explanations. Preserve evidence for excluded combinations and label unavailable values clearly.
- [ ] Indicators and explanations remain understandable without color or connector lines. Redirected output contains no color escapes. Long identifiers remain readable and associated with their values without silent truncation.
- [ ] Preserve offline operation, the existing seven-column input contract, header-only explanations, and validation of malformed CSV, duplicate combinations, invalid counters, and unavailable variants.
- [ ] Remove the old left, right, and format options without compatibility aliases or calculated comparison CSV output. Obsolete comparison invocations fail clearly.
- [ ] Update comparison examples in CLI help, the README, manual-testing instructions, and operator workflows. Export-and-compare checks assert the new terminal results instead of calculated CSV reports, including offline repeatability.
- [ ] Automated CLI input/output tests cover upward, downward, and unchanged movement; ties; input-order independence; tiny exact score differences; exclusions; warnings; details; and invalid input. Include a case where an extra combination in one variant changes standalone ranks but produces no movement in the shared-population comparison.
- [ ] Manually inspect representative comparison output with and without color, including long identifiers, and record the result.

## Validation and scope

Use the agreed public CLI input/output seam, exercising real argument parsing and rendering with independently calculated fixtures. Preserve analytical regression coverage without coupling assertions to private helpers or incidental border characters. Keep the service's evidence export unchanged. Do not add convergence verdicts or confidence claims.

This ticket owns the comparison workflow and uses existing comparison calculations; it does not depend on the grid. Preserve whichever standalone interface is currently implemented so the complete operator workflow remains runnable after this slice. Shared code is a coordination concern, not a blocking dependency.

Once both tickets are delivered, all old reporting commands/options and calculated CSV output must be absent from the public CLI and current usage documentation. Historical specs and completion records remain historical evidence, not current usage instructions.

## Comments

### 2026-11-20: Approved breakdown

Created from the approved terminal-visualizations spec using to-tickets. Both tickets have no blockers; sequential implementation is recommended because they touch shared CLI and operator-workflow code. Implementation and validation have not started.
