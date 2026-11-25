# 03: Inspect single-variant scores and evidence

Status: ready-for-agent
Blocked by: 02: Browse a single variant's compact report.

**What to build:** Let readers expand score and evidence tables beneath a single-variant grid without changing the report snapshot. The parent is the web reporting specification in this feature directory.

- [x] Place initially collapsed native Scores and Evidence disclosures after the compact report. Render their contents in the original report response from the same snapshot; opening either disclosure makes no evidence request.
- [x] Scores show model/condition identity, rank, stationary acceptability, and observed acceptability. Evidence shows model/condition identity, both holding durations in milliseconds, and both directional user-initiated transition counts.
- [x] Preserve recorded unrankable combinations and their available metrics; represent unavailable values as N/A rather than zero or fabricated ranks. Do not create observations for absent combinations.
- [x] Render percentages with six decimal places and counters as exact integers, including values beyond JavaScript safe-integer precision. Do not route these values through browser numeric conversion.
- [x] Every numeric detail rank matches its compact grid rank and color by model, condition, and variant. Keep warning ranks colored and unavailable ranks neutral.
- [x] Keep legends, warnings, and all reasons visible outside disclosures and clearly associated with the affected combination and variant.
- [x] Use the established bordered table presentation and spacing; preserve complete long identifiers and values on narrow screens with horizontal scrolling. Disclosures and tables are keyboard usable.
- [x] Browser tests verify content, exact large counters, percentages, N/A versus zero, marker/reason associations, and compact/detail rank-color consistency. Update evidence through the public API between page load and disclosure opening to prove details retain the original snapshot; refresh must then show current evidence.
- [x] Visually inspect desktop/narrow disclosures, update manual verification and usage instructions, and run relevant CLI/service regressions and type checks.
- [x] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

This ticket can proceed independently of compact comparison work once ticket 02 is complete.


### Completion, 2026-11-25

Implemented in `861993a` with the ticket reconciliation in the following handoff
commit. Native Scores and Evidence disclosures reuse the original ranked rows
and color mapping. Exact strings stay server-rendered; opening details makes no
request. A separate single-details template keeps this change modular for the
parallel comparison work.

Verification:
- Red: the public-browser test failed because no disclosures existed, after
  correcting an all-zero observation rejected by the HTTP contract.
- Green: all 141 tests passed with disposable PostgreSQL, including existing
  offline CLI and service regressions. After strengthening keyboard scrolling
  and partial-metric coverage, all three browser tests passed again.
- `uv run mypy src tests migrations` passed for 28 source files.
- Browser assertions cover exact 9007199254740993 counters, six-decimal scores,
  unavailable versus zero metrics, absent definitions, warning rank/color
  associations, unchanged details after an API update, refresh, and actual
  horizontal movement by keyboard with full long identifiers retained.
- Inspected Playwright desktop and 375px screenshots. Borders, disclosure
  spacing, diagnostics, and horizontal scrolling retain complete content.
  Detail model headers scroll with the table so long identifiers cannot cover
  numeric cells on narrow screens.
- `git diff --check` passed. Local review against `abc94c1`: Standards zero
  findings; Spec zero remaining findings. Corrected a stale README statement
  during review. CodeRabbit was not run, as instructed.
- Merged latest `web-reporting-integration`, still `abc94c1`; already up to date.

No remaining ticket blockers. No persistent user database changes, PR, hosting,
or subagents. Next action: integrate this branch alongside ticket 04 and run the
combined browser suite.
