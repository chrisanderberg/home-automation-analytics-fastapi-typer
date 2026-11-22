# 01: Unify table borders, headers, and spacing

**What to build:** Give view and compare the same readable boxed tables in compact and detailed output, with clear blank-line boundaries between tables and surrounding information. Preserve the existing data and narrow-terminal behavior.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] Every table uses the view-details style: complete rectangular outer borders, bold headers, vertical column dividers, and horizontal dividers between data rows.
- [x] Apply the style to the view grid, compact comparison, included and excluded detail tables, and all split column groups. Plain pipe-separated comparison tables are replaced.
- [x] Place one blank line before each table block and after its final border. Keep a table's heading immediately above it; put the preceding blank line before the heading.
- [x] Separate legends, diagnostics, population sections, and the transition to details with blank lines without accumulating duplicate blank lines at shared boundaries.
- [x] Preserve score/evidence organization, actual variant labels, diagnostic associations, unavailable markers, row ordering, and all displayed information.
- [x] Account for border width when grouping columns. Keep each comparison metric's variant pair together and the stationary-score pair with its change column. Combine groups when they fit and split at metric boundaries when needed.
- [x] Long Unicode identifiers and headings wrap completely and remain aligned with their values. Large counters and percentage values remain complete, including at exceptionally narrow widths where preserving information may require wider output.
- [x] Preserve whatever rank-color behavior is currently implemented. Without color, tables remain readable; redirected output contains no terminal color escapes even under color-forcing environment settings.
- [x] Commands, validation, exact scoring, competition ranks, comparison eligibility, and offline operation remain unchanged.
- [x] Update current usage and manual-testing guidance for matching tables and spacing. Adapt operator output assertions and retain export-to-report and offline-repeatability checks.
- [x] Public CLI tests verify enclosed rows, header/value associations, separators, logical blank-line boundaries, width grouping, Unicode identifiers, exact values, and plain redirection without relying on full-output padding snapshots.
- [x] Inspect both commands with and without details at ordinary and narrow widths and record the readability of headers, borders, and section boundaries.

## Validation and scope

Follow the approved report-formatting specification. Use the existing CLI input/output seam with independently calculated evidence fixtures. Existing layout, Unicode, narrow-width, redirection, and operator-workflow tests are prior art. Do not test private rendering helpers or change analytics to simplify presentation.

Centralize shared presentation conventions when useful, without introducing a generalized rendering framework. This ticket does not require the new midpoint-color rule; preserve ticket 02's behavior if it has already landed. Shared edits are a coordination concern, not a dependency.

## Comments

### 2026-11-21: Approved breakdown

Published through to-tickets after user approval. Sequential implementation is recommended because both tickets touch rendering code. Implementation has not started.


### 2026-11-21: Recovery implementation handoff

Started isolated branch at integration baseline `0692af7`. Cherry-picked the
unverified recovery commit `bd843edd` as `f2cee28`; the checkpoint itself was
not validated. This follow-up completes its layout and test adaptations.

Added real pseudo-terminal CLI checks at 48 and 100 columns for both commands,
with and without details. Observed red failures for disabled compact comparison
header styling and missing population spacing, then green after fixes. A separate
20-column Unicode CLI case reproduced dropped identifiers, then passed after
minimum terminal-cell widths were enforced. Existing comparison assertions now
read boxed cells while preserving exact-value, ordering, and association checks.
Compact warnings retain model and condition associations.

Checks: 41 reporting/comparison/view/terminal tests passed; strict mypy passed
for src, tests, and scripts; git diff --check passed. Operator report assertions
and offline repetition passed against a temporary saved fixture. A full-suite
attempt had 40 setup errors because TEST_DATABASE_URL was absent; its initial
10 comparison assertion failures were resolved in the focused suite.

Inspected text output for both commands with and without details at 100 and 48
columns. Borders and section boundaries are readable. Narrow stationary pairs
can wrap identifiers one character per line; values and paired columns remain
complete. Pseudo-terminal tests establish actual ANSI bold and existing view
rank colors; color progression changes belong to ticket 02.

Local review: inspected rendering changes and public CLI assertions; no delegated
Standards/Spec review performed. CodeRabbit: not run, assigned to parent.
Full PostgreSQL/Compose, real export-to-report execution, final Standards/Spec,
and CodeRabbit review remain with parent. No persistent data changed. Parent
spec untouched. Implementation commit is the commit containing this note,
following recovery commit f2cee28. Next action: parent integrates this branch
and runs its reserved integration and review checks.


### Final integration handoff

Both tickets are merged at 001efd307044bc91097104dc232ab3d8e84acf57; local
review fixes are committed at cd93d048ed3ff44042037073eea8c5da9c464cff.
This supersedes earlier pending verification notes. All 138 tests and strict mypy
pass. Post-fix disposable Compose, export/report, offline repeatability, restart,
and retry-protection checks pass. Terminal inspection and identified-cell color
regressions cover ordinary/narrow output and both commands with/without details.
Standards review: one finding resolved. Spec review: one finding resolved.
CodeRabbit: completed, zero findings. See the integration review record for
baseline, reviewed head, command, and limits. No implementation blockers remain.
Next: operator manual acceptance using the updated guide.
