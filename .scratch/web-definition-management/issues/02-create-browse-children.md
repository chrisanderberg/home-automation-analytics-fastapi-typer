# 02: Create and browse models, conditions, and evaluation variants

**What to build:** Operators can select a control and create or inspect each of its child definition types, including definitions that have not received evidence.

**Blocked by:** 01: Create and browse controls.

**Status:** ready-for-agent

## Acceptance criteria

- [x] The selected control exposes separate collections for models, conditions, and evaluation variants, with understandable empty states.
- [x] Each type supports creation with a required chosen identifier and optional name and description; identifiers can be copied afterward.
- [x] Browsing reads persisted definitions and includes definitions without evidence. No child creation is required when creating a control.
- [x] Creation and browsing remain scoped to the selected control. Child identifiers are unique within their collection and control; the same identifier remains valid in other collections or controls.
- [x] Invalid or duplicate identifiers and missing controls produce actionable feedback without partial writes.
- [x] Navigation preserves the selected control when returning to its reports.
- [x] Browser tests exercise creation and browsing for all three types; public HTTP tests with real PostgreSQL verify isolation, validation, and persistence without mocked storage.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.


- 2026-12-02: Implemented in `ebbfae5`. Selected controls list persisted models, conditions and evaluation variants, including empty collections. Each collection supports chosen identifiers, optional metadata, copy feedback and creation through the existing HTTP API. Report navigation retains the control.
- Verification: the initial browser test failed on missing child collections. The implementation then exposed a Jinja dictionary-key collision and a form-property collision; both were corrected. Final run of `uv run pytest tests/test_web_configuration.py tests/test_definitions.py tests/test_web_report.py -q` against disposable PostgreSQL passed all 28 tests. Browser checks used Chromium against a live service. Existing HTTP tests verify collection/control isolation, invalid and duplicate identifiers, missing controls and optional metadata; restart coverage now checks all three child types. The new browser validation check also covers a control removed while its creation form is open.
- `uv run mypy src/analytics` passed for 19 files. `git diff --check` passed.
- Local review of baseline `1bde1e3` through `ebbfae5`: Standards, 0 remaining findings; Spec, 0 remaining findings. Checked selected-control scoping, escaped metadata, API reuse, validation feedback and ticket boundaries.
- CodeRabbit was not requested and was not run. Limitations: browser coverage uses Chromium; clipboard denial fallback is not automated. Restart coverage recreates the application against the same database, not the PostgreSQL process. One existing Starlette TestClient deprecation warning remains.
- Latest integration tip merged before handoff, already up to date. No later-ticket functionality or PR included. Next action: integrate this branch into the integration branch.

### Review fixes, 2026-12-02

Implementation commit `2c6cbf0` addresses the accepted CodeRabbit findings affecting these shared forms, creation locks, metadata preservation, and deletion workflows. Acceptance checkboxes remain satisfied; no product scope was removed. See [review dispositions](../coderabbit-findings.md) for each finding and verification limits.

Local Standards/Spec inspection found no remaining identified defects. CodeRabbit actually completed with ten findings on the earlier implementation; all ten were accepted and addressed. No CodeRabbit rerun was performed. The recorded TDD limitation applies: several fixes were implemented after inspection before their regression tests were added.

Latest integration branch merged before handoff, already up to date at `30fad04`. Preserve the implementation worktree for integration. Next action: merge the review-fix branch into the integration branch.

Verification on the final implementation: `TEST_DATABASE_URL=<local-test-service> uv run pytest -q` passed 224 tests in 189.90 seconds, with Starlette deprecation and Pydantic alias warnings. Focused deletion/configuration run passed 28 tests before the final stale-response case; seed/cleanup run passed 20 tests after the lock-order correction. Final full suite includes all four new browser regressions. `uv run mypy src/analytics` passed all 19 source files; `git diff --check` passed. Initial focused failures exposed a changed button label and missing JavaScript explanation, both corrected and verified. No known acceptance blocker remains; dedicated cross-control contention and query-cost measurements remain untested.
