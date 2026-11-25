# 02: Browse a single variant's compact report

Status: ready-for-agent
Blocked by: 01: Extract shared calculations while preserving offline reporting.

**What to build:** Let readers select a control and evaluation variant and inspect a compact, server-rendered ranking grid with complete diagnostics. The parent is the web reporting specification in this feature directory.

- [x] Serve Jinja reporting pages in the existing service with a control selector and explicit variant selection. Encode selections in bookmarkable GET URLs and preserve them on refresh.
- [x] Read selections and evidence from a consistent database snapshot for each HTML report request. Fresh requests reflect newly committed evidence; there is no polling or background refresh.
- [x] Scope every selection and evidence lookup to one control, including directly entered URLs. Distinguish unknown identifiers from registered variants without evidence, and present clear errors or empty states accordingly.
- [x] Render models as rows and conditions as columns, using identifiers represented in the selected variant's evidence rather than all registered definitions. Rank globally across all rankable combinations in that variant.
- [x] Display an em dash for missing combinations, a question mark for observed but unrankable evidence, and the existing warning marker beside valid one-direction-only ranks. Display every applicable reason associated with model, condition, and variant.
- [x] Color every numeric rank with the shared tied-group midpoint rule. Missing/unrankable cells stay neutral, warning ranks stay colored, and the legend explains relative position rather than absolute quality.
- [x] Keep legends and diagnostics visible. Use bordered tables, bold headers, row and column dividers, attached headings, and clear section spacing. Preserve complete identifiers and values with container scrolling and practical sticky identifying columns.
- [x] Support keyboard selection and table scrolling. Respect reduced motion for CSS view transitions; limited JavaScript may enhance navigation without a frontend framework or a reporting JSON API.
- [x] Establish browser tests against the real service and isolated disposable PostgreSQL, with definitions/evidence prepared through public HTTP interfaces. Cover selection, bookmark restoration, refresh, control isolation, empty/error states, marker meanings, exact ties, warning ranks, and identity-specific color associations.
- [x] Inspect desktop and narrow presentation and update usage/manual verification instructions for the delivered page. Preserve existing service and CLI behavior and run relevant regressions and type checks.
- [x] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Scores and Evidence disclosure sections belong to ticket 03. Comparison behavior belongs to ticket 04; this slice must be independently usable without unfinished comparison controls.


### 2026-11-24 completion

Implementation: `0af2a9b` adds `/reports`, Jinja rendering, snapshot reads,
explicit scoped selectors, global grid ranks, shared colors, diagnostics, and
Playwright browser coverage. The handoff commit also moves screenshots to
pytest temporary storage. Integration baseline `1a453f0` was merged before
implementation and rechecked before handoff.

Verification actually run:
- Browser red/green cycles: selection failed before the route existed; grid
  assertions failed before grid rendering. Final browser run: 2 passed against
  a real Uvicorn service and per-test disposable PostgreSQL databases.
- Existing regressions: 138 passed with one upstream TestClient deprecation warning.
- Strict types: `uv run mypy src tests/test_web_report.py` passed.
- Desktop 1440px and narrow 375px screenshots inspected. Keyboard selection and
  table focus exercised; reduced-motion media enabled during narrow inspection.
- Full-suite combined invocation ended with signal 143 without a summary;
  separate browser and existing-regression runs completed successfully.

Local review, baseline `1a453f0` through implementation and handoff changes:
Standards: zero outstanding findings. Reviewed transaction scope, parameterized
queries, autoescaping, offline dependency separation, and public test setup.
Spec: zero implementation findings. Every report query shares one read-only
repeatable-read transaction. No detail or comparison controls were added.
The full committed implementation diff was inspected, not merely the working diff.
CodeRabbit: not requested and not run.

Verification limits: no concurrent-write browser stress test, exhaustive browser
color-population matrix, or long-identifier scrolling assertion was added in this
slice. Existing CLI color regressions cover the shared color calculation; browser
coverage verifies specific model/condition/variant associations and refresh.
Next action: integrate this branch, then implement ticket 03 independently.
