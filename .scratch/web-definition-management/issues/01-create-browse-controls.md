# 01: Create and browse controls

**What to build:** Operators can open configuration from reports, create and browse controls, copy their identifiers, and return to reports for the selected control.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] Reports link to a configuration page that lists persisted controls, including those without children or evidence, and explains an empty collection.
- [x] Operators can create a control with a required chosen identifier and optional name and description. Existing identifier syntax and global uniqueness rules apply.
- [x] Invalid or duplicate identifiers produce actionable feedback without creating a control.
- [x] A created control appears in configuration and remains available after refresh and service restart.
- [x] Operators can select a control, inspect its identifier and metadata, copy its identifier, and navigate to reports with that control selected.
- [x] Creation registers a definition only; the UI does not imply that it installs or runs external automation.
- [x] Browser tests against the running service cover creation, browsing, validation, copying, and navigation. Public HTTP tests with real PostgreSQL verify persistence and existing API compatibility.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.

- 2026-12-02: Implemented in `7c1ecc0`. Configuration reuses persisted control listing and the existing creation API. Added report navigation, optional metadata, browser validation, duplicate feedback, copy with a manual-copy fallback, and selected-control report navigation. No child management or deletion work included.
- Verification: red creation test failed on the missing configuration link, then passed. Red copy test failed on the missing button. Subsequent validation caught an HTML pattern escaping error, corrected before completion. Final configuration suite: 3 passed. Combined configuration, definitions, and report run: 25 passed and that one validation failure; rerunning all 3 configuration tests after the fix passed. Existing definitions and report tests all passed. `uv run mypy src/analytics` passed for 19 files; `git diff --check` passed.
- Persistence verification uses a fresh application instance against the same real PostgreSQL database through public HTTP endpoints. Browser tests use a running uvicorn service and Chromium. PostgreSQL 17 test infrastructure uses per-test databases created and removed by the existing fixture.
- Local review against baseline `1155218`: Standards, 0 findings; Spec, 0 findings after the validation fix. Reviewed escaping of metadata, database-backed listing, API reuse, selection preservation, and scope boundaries. No schema or existing API behavior changed.
- CodeRabbit: not requested and not run. Remaining gaps: clipboard automation covered Chromium with permission granted; denied clipboard access has manual-copy feedback but no automated test. Restart coverage recreates the application, not the database process. Latest integration tip merged before handoff, already up to date.

### Review fixes, 2026-12-02

Implementation commit `2c6cbf0` addresses the accepted CodeRabbit findings affecting these shared forms, creation locks, metadata preservation, and deletion workflows. Acceptance checkboxes remain satisfied; no product scope was removed. See [review dispositions](../coderabbit-findings.md) for each finding and verification limits.

Local Standards/Spec inspection found no remaining identified defects. CodeRabbit actually completed with ten findings on the earlier implementation; all ten were accepted and addressed. No CodeRabbit rerun was performed. The recorded TDD limitation applies: several fixes were implemented after inspection before their regression tests were added.

Latest integration branch merged before handoff, already up to date at `30fad04`. Preserve the implementation worktree for integration. Next action: merge the review-fix branch into the integration branch.

Verification on the final implementation: `TEST_DATABASE_URL=<local-test-service> uv run pytest -q` passed 224 tests in 189.90 seconds, with Starlette deprecation and Pydantic alias warnings. Focused deletion/configuration run passed 28 tests before the final stale-response case; seed/cleanup run passed 20 tests after the lock-order correction. Final full suite includes all four new browser regressions. `uv run mypy src/analytics` passed all 19 source files; `git diff --check` passed. Initial focused failures exposed a changed button label and missing JavaScript explanation, both corrected and verified. No known acceptance blocker remains; dedicated cross-control contention and query-cost measurements remain untested.
