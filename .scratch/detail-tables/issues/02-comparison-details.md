# 02: Show comparison details with paired variant columns

**What to build:** Make the existing compare command's optional details readable as separate score and evidence tables with one row per model-condition combination and adjacent variant columns for each metric. Show stationary percentage-point changes beside the scores, preserving exclusions and all available evidence.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] Without the details option, the existing compact comparison remains unchanged. With details, show the compact comparison first, followed by score and evidence tables instead of name/value blocks.
- [x] Use one row per model-condition combination, not separate BEFORE and AFTER rows. For each metric place both variant values in adjacent columns labeled with their actual variant identifiers.
- [x] The score table contains both variants' ranks, stationary acceptability percentages, and observed acceptability percentages. The evidence table contains both variants' four evidence counters with readable headings and explicit millisecond/count units.
- [x] Place a signed Change (pp) column beside the stationary score pair. Explain that change is AFTER minus BEFORE, and that variant ordering does not imply observation chronology. Preserve exact calculation and six-decimal percentage precision.
- [x] Retain shared-population ranks and AFTER rank ordering, with deterministic model/condition tie ordering. Keep excluded combinations identifiable and separate while preserving each side's available scores and evidence; do not fabricate comparison ranks or differences for exclusions.
- [x] Put warnings, exclusion explanations, and all applicable unrankability reasons below the tables. Each explanation identifies its model, condition, and variant, including one-direction-only evidence.
- [x] Use a clear unavailable-value marker and legend. Distinguish absent evidence and uncomputable values from actual zero counters or valid zero-percent scores.
- [x] On narrow terminals, split between metric groups, repeating model and condition. Keep each variant pair together and keep the stationary score pair with its change column. Wrap full identifiers and headings without silent truncation and preserve complete numeric values.
- [x] Preserve deterministic output, exact counters, existing precision, ties, empty/shared-population explanations, input validation, and offline operation. Redirected output contains no color escapes even under color-forcing environment settings.
- [x] Update help, current usage documentation, manual-testing instructions, and comparison operator-workflow assertions. Preserve the currently implemented standalone view behavior.
- [x] CLI tests verify paired row/column associations, positive/negative/zero score changes, ties, exclusions, absent and unrankable sides, warnings, long identifiers, large counters, narrow grouping, and plain redirection. Adapt export/report and offline repeatability checks.
- [x] Inspect actual terminal output at ordinary and narrow widths and record whether variant comparisons and associated diagnostics are readable.

## Validation and scope

Follow the approved detail-tables specification. Use the existing public CLI input/output seam with independent worked examples. Assert that the correct values belong to the correct combination, metric, and variant; avoid unrelated substring checks and tests of private helpers. Existing comparison, layout, forced-color, and operator-workflow tests provide prior art.

This ticket is independently deliverable and does not require the single-variant tables. Reuse existing presentation helpers when suitable, but do not change analytics, service contracts, compact default output, or introduce new commands or output formats. Sequential implementation is recommended to coordinate shared code, not imposed as a dependency.

## Comments

The user approved this two-ticket breakdown through to-tickets. Implementation has not started.

### Implementation handoff, 2026-11-20

Implemented in the commit containing this note on the assigned branch, based on
integration baseline 954163c826d4a7f2dd8db1be5f106c411cb8ff42. Comparison details
now use command-specific paired metric tables. Each metric group repeats model
and condition; stationary values and signed change remain together. Groups are
printed separately even when a wider terminal could accommodate several.

Verification:
- TDD: stationary row association test failed against old output, then passed.
- CLI reporting/view/comparison suite: 24 passed before the final long-identifier
  test; comparison suite including that addition: 11 passed.
- Strict mypy over src and scripts passed.
- Operator report assertions passed with the documented CSV fixture, then passed
  again with saved-output comparison. No live HTTP export was run here.
- Full pytest attempted: database tests could not set up because DATABASE_URL
  was unset, yielding 40 errors. These are not passing database checks.
- Inspected actual CLI output at 100 and 48 columns. Variant pairs and stationary
  change are readable; narrow identifying headers fold onto multiple lines.
  Numeric cells remain whole, even if an extremely narrow terminal cannot fit
  the minimum pair width. Long model/condition folding and full 64-bit counters
  have CLI coverage.
- Latest detail-tables integration merge reported already up to date.

Remaining verification: parent must run real PostgreSQL/HTTP and Compose
workflows. Long variant header folding is implemented but lacks a dedicated
automated association assertion. Local review and CodeRabbit have not run and
remain pending parent. No PR was created and the parent specification was not
edited. Acceptance checks indicate implemented behavior, not completed parent
integration/review verification.

Final focused verification: 25 CLI tests passed; strict mypy passed. The broad
CLI coverage checkbox remains open for a dedicated long-variant header association
test and parent export/report integration verification.


### Integration merge verification

Merged implementation commit 2cc8b3092e199357460a2e3f2c0772e4e188f65e into
integration with merge commit 4f26df5c4bb8d7cba0b2fab32348346d8026e50d.
Added a public CLI test reconstructing both wrapped long variant headings and
asserting each remains associated with its distinct stationary score and change.
The test passed without an implementation change. The comparison suite passed
12 tests, the full suite passed 66 tests against isolated real PostgreSQL,
and strict mypy passed for 23 source files. This closes the earlier header and
HTTP/export/report verification gaps. The test database seam uses TEST_DATABASE_URL.
Compose verification, local review, and CodeRabbit remain pending parent execution.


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
