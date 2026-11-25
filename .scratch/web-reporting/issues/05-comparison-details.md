# 05: Inspect paired comparison scores and evidence

Status: ready-for-agent
Blocked by: 03: Inspect single-variant scores and evidence; 04: Compare two variants' compact rankings.

**What to build:** Let readers expand paired comparison metrics and inspect excluded evidence without losing alignment or changing the compact comparison's snapshot. The parent is the web reporting specification in this feature directory.

- [x] Add initially collapsed native Scores and Evidence disclosures below compact comparison, rendered in the original HTML response from the same two-variant snapshot. Opening them makes no evidence request.
- [x] Use one row per model-condition combination and adjacent columns for each metric's Before/After values, labeled with actual variant identifiers. Do not split variants into separate rows.
- [x] Scores show paired ranks, stationary acceptability, and observed acceptability. Place signed Change (pp), defined as After minus Before stationary acceptability, beside the stationary pair.
- [x] Evidence shows paired acceptable/unacceptable holding milliseconds and both directional user-initiated transition counts. Preserve six-decimal percentage presentation and exact integers beyond browser safe-integer precision.
- [x] Keep excluded combinations separate and identifiable, retaining all available evidence/scores and using N/A for unavailable values. Do not fabricate comparison ranks or changes for excluded combinations, including when the common population is empty.
- [x] Each numeric comparison detail rank matches the compact comparison's rank and color for the same combination and variant. Unavailable ranks remain neutral; scores, counters, changes, and movement acquire no new semantic colors.
- [x] Keep warnings and all exclusion/unrankability reasons visible outside disclosures, associated with model, condition, and variant.
- [x] Preserve adjacent variant pairs and the stationary pair/change association at narrow widths using scrollable bordered tables. Retain complete identifiers and values, clear spacing, practical sticky identities, and keyboard access.
- [x] Browser tests verify positive/negative/zero percentage-point changes, paired headers, exact values, N/A versus zero, exclusion evidence, identity-specific compact/detail color agreement, and unchanged snapshot when opening details after evidence updates.
- [x] Visually inspect desktop/narrow comparison details, update usage/manual verification instructions, and run relevant CLI/service regressions and type checks.
- [x] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Both blockers are required: this ticket extends single-variant disclosure behavior and the compact comparison's population/snapshot contract.

### Completion 2026-11-25

Implemented paired native Scores/Evidence disclosures, exact values, signed
stationary changes, separate excluded tables, and common-population rank colors.
All details use the original server response. Usage and manual checks updated.
Implementation is the commit containing this handoff, `feat: add paired comparison details`.

Verification actually run:
- Confirmed required integration c407b57072dd68ec813558699b1c377686b7dba2 is an ancestor.
- TDD browser score slice failed on missing disclosures, then passed after rendering.
  Additional evidence/exclusion/snapshot coverage passed on its first run; it was
  added after the shared template implementation rather than a separate red cycle.
- `uv run pytest tests/test_web_report.py`: 7 passed using real HTTP, Chromium,
  and isolated databases in a new disposable PostgreSQL cluster.
- `uv run pytest`: 145 passed, one existing Starlette/httpx deprecation warning.
- `uv run mypy src tests`: passed, 25 files.
- Inspected Playwright desktop 1440px and narrow 375px screenshots with both
  disclosures open. Checked keyboard disclosure and scroll-region focus.
- `git diff --check`: passed.

Local review against c407b57072dd68ec813558699b1c377686b7dba2:
Standards: zero outstanding findings. Spec: zero outstanding feature findings.
Reviewed templates, browser assertions, documentation, and tracker against ticket 05.
CodeRabbit: not run, as instructed. No PR or external publishing.

Gaps: deterministic concurrent-write verification and the integrated matrix remain
in ticket 06 as planned. No feature-specific verification deferred there. TDD
process deviation for the additional coverage is recorded above. Persistent data
was not modified. Next action: integrate this commit, then implement ticket 06.
