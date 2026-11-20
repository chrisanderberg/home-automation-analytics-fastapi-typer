# 02: Compare variants with rank movement

**What to build:** Let an operator compare two evaluation variants from a saved evidence CSV using positional variant arguments. Show a compact list ordered by the second variant's rank, with explicit movement indicators, exclusions, and optional evidence details. Replace the old comparison interface and update its documented and automated workflows in the same slice.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] The compare command accepts the input CSV, BEFORE variant, and AFTER variant as positional arguments and produces the comparison list without extra options. Identify both variants and explain that BEFORE and AFTER indicate comparison direction, not observation chronology.
- [x] Recompute both rankings over only the model-condition combinations rankable in both variants and label the shared population. Preserve existing exact stationary calculations and competition ranks.
- [x] Show model, condition, BEFORE rank, AFTER rank, and movement. Order rows by AFTER rank, best first, with ties ordered by model then condition identifier.
- [x] Display an upward arrow and places gained when the rank number decreases, a downward arrow and places lost when it increases, and an equals sign when unchanged. Calculate movement from competition ranks rather than row positions.
- [x] List excluded combinations separately with the relevant variant and all applicable absence or unrankability reasons. Keep one-direction-only warnings visible for included combinations.
- [x] Explain when no common rankable population exists without implying agreement or inventing ranks.
- [x] Default output remains compact, omitting routine scores and counters. The details option appends both variants' ranks, stationary and observed acceptability, evidence counters, stationary percentage-point difference, and explanations. Preserve evidence for excluded combinations and label unavailable values clearly.
- [x] Indicators and explanations remain understandable without color or connector lines. Redirected output contains no color escapes. Long identifiers remain readable and associated with their values without silent truncation.
- [x] Preserve offline operation, the existing seven-column input contract, header-only explanations, and validation of malformed CSV, duplicate combinations, invalid counters, and unavailable variants.
- [x] Remove the old left, right, and format options without compatibility aliases or calculated comparison CSV output. Obsolete comparison invocations fail clearly.
- [x] Update comparison examples in CLI help, the README, manual-testing instructions, and operator workflows. Export-and-compare checks assert the new terminal results instead of calculated CSV reports, including offline repeatability.
- [x] Automated CLI input/output tests cover upward, downward, and unchanged movement; ties; input-order independence; tiny exact score differences; exclusions; warnings; details; and invalid input. Include a case where an extra combination in one variant changes standalone ranks but produces no movement in the shared-population comparison.
- [x] Manually inspect representative comparison output with and without color, including long identifiers, and record the result.

## Validation and scope

Use the agreed public CLI input/output seam, exercising real argument parsing and rendering with independently calculated fixtures. Preserve analytical regression coverage without coupling assertions to private helpers or incidental border characters. Keep the service's evidence export unchanged. Do not add convergence verdicts or confidence claims.

This ticket owns the comparison workflow and uses existing comparison calculations; it does not depend on the grid. Preserve whichever standalone interface is currently implemented so the complete operator workflow remains runnable after this slice. Shared code is a coordination concern, not a blocking dependency.

Once both tickets are delivered, all old reporting commands/options and calculated CSV output must be absent from the public CLI and current usage documentation. Historical specs and completion records remain historical evidence, not current usage instructions.

## Comments

### 2026-11-20: Approved breakdown

Created from the approved terminal-visualizations spec using to-tickets. Both tickets have no blockers; sequential implementation is recommended because they touch shared CLI and operator-workflow code. Implementation and validation have not started.

### 2026-11-20: Implementation handoff

Implemented on `t3/compare-rank-movement`, based on integration baseline
`bdd2d2d9622ca405256b599c467b2d40861a59a1`. The implementation commit containing
this note replaces comparison options with positional variants and compact
movement output, adds optional details, and updates CLI tests and operator docs.
Standalone rank behavior and analytical calculations are unchanged.

Checks actually run:
- Initial movement CLI test failed against the old argument parser, then passed
  after implementation. Additional regression tests passed against that slice.
- `uv run pytest tests/test_comparison.py tests/test_reporting.py -q`: 17 passed.
- `uv run mypy src scripts tests`: strict checking passed.
- Operator `reports` and saved-output repeatability checks passed using the
  workflow's exact evidence fixture in a temporary directory.
- Inspected PTY output with color enabled and disabled, including long model and
  condition identifiers, movement and details. Text remained complete and values
  stayed associated with their identifiers. Comparison deliberately uses no color.

The HTTP/real PostgreSQL workflow was not run: `TEST_DATABASE_URL` is unavailable.
No persistent data was changed. Parent must run that workflow with a test database.
Local integration review: pending parent review. CodeRabbit: pending parent run.
Acceptance boxes describe implemented behavior; full workflow verification remains
pending as noted above. Next action: integrate this commit, run the database
workflow, and complete the two reviews.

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
