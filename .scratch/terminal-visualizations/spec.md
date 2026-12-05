# Simple terminal visualizations

Status: ready-for-agent
Blocked by: None

## Problem

The reporting CLI requires verbose command options and prints long blocks of fields. Operators need to see ranks and differences at a glance. The two primary tasks are viewing one evaluation variant and comparing two variants.

## Agreed scope

Replace the reporting interface with a compact terminal grid for one variant and a comparison list with rank movement for two variants. Keep the existing offline evidence CSV input, calculations, validation, and control isolation.

This spec supersedes the command syntax and report presentation requirements in the [model-performance spec](../model-performance/spec.md), including calculated report CSV output. It also supersedes the corresponding presentation requirements in tickets 04 and 05. Their analytical requirements remain in force. Terminal visualizations are now in scope; browser UI and image/HTML reports remain outside scope.

The user's sketch is a guide to the information conveyed, not a requirement to copy its typography or crossing connector lines. Use the established term **condition** throughout. No domain vocabulary change or new ADR is needed: this is a reversible presentation decision and preserves the existing offline reporting architecture.

## Commands

```sh
haa-report view data.csv VARIANT
haa-report compare data.csv BEFORE AFTER
```

Both commands accept `--details`. Their default output is the compact visualization with the warnings and explanations needed to interpret it. Details follow the visualization when requested.

These commands replace the old interface. Remove the `rank` command and the `--variant`, `--left`, `--right`, and `--format` options. Do not retain compatibility aliases. Invalid old commands must fail clearly rather than silently select different behavior. Update help, current usage documentation, operator scripts, and relevant tests together.

CSV remains the input format and the service's evidence export format. The CLI no longer exports calculated results as CSV. Redirecting terminal output writes a readable text report without terminal color escapes.

BEFORE and AFTER identify the first and second selected variants. They express comparison direction, not chronological claims about the observations.

## View one variant

- Display the selected variant and state that ranks cover all rankable model-condition combinations within it.
- Rows identify models; columns identify conditions. Use identifiers from the selected variant's CSV rows. The CSV cannot reveal registered definitions with no exported evidence.
- Each rankable cell shows its global rank within the variant, not a rank calculated independently for its condition column.
- Keep cell contents compact. Scores and evidence counters belong in the optional details.
- Use color to reinforce relative rank, with better ranks toward green and worse ranks toward red. Color does not represent an absolute quality threshold or statistical confidence. Equal ranks receive equal treatment.
- Keep ranks and markers understandable without color. Disable color for redirected output and include a short legend.
- Use `—` for a model-condition combination absent from the selected variant's evidence, and `?` for an observed combination that is unrankable. Do not treat either as a numeric rank.
- Identify each unrankable combination and its reasons below the grid.
- Retain ranks for one-direction-only evidence, including 0% and 100% scores. Add a warning marker and explain it below the grid.
- Keep layout deterministic for the same input and terminal width, independent of CSV row order.
- When columns do not fit, split the grid into successive groups of condition columns and repeat model labels. Wrap long identifiers without silently truncating them. Preserve the association between every label and value.

## Compare two variants

Recompute both rankings over the combinations rankable in both selected variants, preserving the existing shared-population rule. Label the report accordingly so users can understand why comparison ranks may differ from standalone ranks.

Show one list in AFTER rank order, best first, with columns for model, condition, BEFORE rank, AFTER rank, and movement. Identify both variant names. Break ties deterministically by model and condition identifier.

Movement is places gained or lost from BEFORE to AFTER:

- `↑ 2` means the rank number decreased by two, such as 3 to 1.
- `↓ 1` means the rank number increased by one, such as 1 to 2.
- `=` means the rank did not change.

Use existing competition ranks when calculating movement. Do not replace tied ranks with sequential row positions. Indicators must be understandable without color or connector lines.

List excluded combinations separately with the relevant variant and all applicable absence or unrankability reasons. Preserve one-direction-only warnings for included combinations. If the common rankable population is empty, explain that no ranking comparison is available; do not imply agreement.

## Optional details

`--details` prints the compact visualization first, then the calculated scores and evidence used to produce it:

- For a single variant: identifiers, rank where available, stationary acceptability, observed acceptability, all four evidence counters, warnings, and unrankability reasons.
- For a comparison: both variants' ranks, stationary and observed acceptability, supporting evidence counters, stationary percentage-point difference, and diagnostic explanations. Preserve evidence and explanations for excluded combinations.

Label unavailable values clearly. Keep details associated with their model, condition, and variant. Detailed information must remain readable without reviving the verbose default experience.

## Preserved analytical behavior

- Read one control's existing seven-column evidence CSV without requiring the service, database, or network.
- Rank by exact stationary acceptability, not observed acceptability or rounded display percentages.
- Preserve competition ranks such as 1, 1, 3 and deterministic tie handling.
- Preserve unrankability rules, one-direction-only eligibility, exact arithmetic, and display rounding behavior.
- Preserve validation of malformed CSV, duplicate combinations, invalid counters, and unavailable requested variants.
- Preserve explanatory handling of header-only input.
- Do not add smoothing, confidence claims, convergence verdicts, or time-window selection.

## Acceptance criteria

- [x] The two basic commands produce their respective visualizations without extra options.
- [x] Old command forms and calculated CSV output are removed from the CLI and current usage documentation.
- [x] A multi-model, multi-condition fixture produces a grid whose cells contain global ranks, including ties.
- [x] An absent cell, an observed unrankable cell, and a ranked one-direction-only cell are visually distinct and explained.
- [x] Default output is compact and omits routine scores and raw counters, while retaining warnings and exclusion reasons.
- [x] `--details` follows the visualization with the relevant scores, counters, differences, and explanations.
- [x] Comparison rows follow AFTER rank order and show correct upward, downward, and unchanged movement.
- [x] Comparison ranks use only the shared rankable population. A combination absent from one variant is excluded with an explanation, rather than shifting the remaining combinations' ranks.
- [x] Tied ranks and tiny score differences preserve existing exact analytical behavior.
- [x] Color reinforces rank but is unnecessary to interpret any result. Redirected output contains no color escapes.
- [x] Narrow-terminal grids split into condition groups with repeated model labels; long identifiers remain complete and readable.
- [x] Both commands work offline and retain clear empty-data and invalid-input behavior.
- [x] Help, README examples, manual-testing instructions, and operator validation scripts use the new commands.
- [x] Manual inspection confirms that both visualizations are easy to scan with and without color.

## Validation approach

Use the existing CLI input/output seam with small evidence fixtures whose ranks and movements can be calculated independently. Exercise actual command parsing and rendered output. Cover terminal width, no-color output, missing data, unrankability, one-direction-only warnings, ties, exclusions, and optional details. Avoid assertions tied to incidental border characters or private rendering helpers.

Retain existing analytical regression coverage while adapting it to the new public interface. Adapt the end-to-end export-and-report workflow to check the terminal reports instead of calculated report CSVs. The service's evidence export remains unchanged.

Manually inspect a representative grid and comparison list in a terminal, including narrow output and long identifiers. Implementation is not accepted solely because the arithmetic tests pass.

## Implementation choices

Choose the rendering library, exact border characters, warning marker, color palette, stable grid-axis ordering, and noninteractive width fallback during implementation. These choices must satisfy the behavior above and need no additional product interview. Do not add commands, interactive menus, network fetching, or new output formats as part of this work.

## Comments

### 2026-11-20: Design confirmed through grill-with-docs

The user confirmed global-rank grids using the existing condition vocabulary; shared-population comparisons ordered by the second variant's rank; explicit movement indicators; optional details; distinct missing and insufficient-evidence markers; and grouped columns for wide grids. The user explicitly chose replacement of the old command interface and removal of calculated CSV output. The final answer to Q11 confirmed removal after its purpose was explained.

This document records the agreed design. Acceptance boxes remain unchecked because implementation has not started. The next workflow step is to decompose this spec into implementation tickets.

### 2026-11-20: Implementation delivered

Both tickets are implemented and merged on `terminal-visualizations`. Acceptance
criteria were verified with CLI regressions, the real PostgreSQL HTTP workflow,
disposable Compose restart/offline validation, and terminal inspection. Local
Standards/Spec reviews and CodeRabbit completed; actionable findings were fixed.
The integration review record and ticket completion comments contain evidence.

Tracker convention: `ready-for-agent` is a readiness label, not a delivery state. Per `docs/agents/issue-tracker.md`, retain the five triage labels and read checked acceptance criteria and dated handoffs for completion. No completed-status label exists.
