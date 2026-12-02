# 03: Edit definition metadata

**What to build:** Operators can change or clear names and descriptions for every definition type while preserving identity, ownership, and recorded evidence.

**Blocked by:** 02: Create and browse models, conditions, and evaluation variants.

**Status:** ready-for-agent

## Acceptance criteria

- [x] Controls, models, conditions, and evaluation variants expose editable names and descriptions, including the ability to clear either field.
- [x] Identifiers and owning controls cannot be changed through metadata editing; materially changed model behavior or measurement definitions require new identities.
- [x] Saved edits appear in configuration after refresh. Invalid input or a missing definition produces actionable feedback.
- [x] Metadata updates preserve evidence and submission replay behavior, and do not change unrelated definitions.
- [x] Before editing seed-owned metadata, the UI warns that changes can prevent verified scenario cleanup. Such edits remain allowed.
- [x] Browser tests cover editing and clearing metadata across all definition types and the seed warning. Public HTTP tests with real PostgreSQL verify immutability, control isolation, unchanged evidence, and replay behavior.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.

- 2026-12-02: Completed metadata editing in implementation commit `62b44ea`. All four definition types support saving and clearing both metadata fields through the existing PATCH API. Forms expose no identity or ownership inputs and explain when new identities are needed. Every editor shows the seed cleanup warning before saving; edits remain allowed.
- Verification: confirmed the supplied PostgreSQL container was running. Recovered browser test failed against the baseline because editors were absent, then passed with the template changes. Ran `uv run pytest tests/test_web_configuration.py tests/test_maintenance.py tests/test_seed.py -q` against disposable PostgreSQL databases: 25 passed. After adding the actual seed-owned browser case, ran `uv run pytest tests/test_web_configuration.py tests/test_maintenance.py tests/test_demo_cleanup.py -q`: 30 passed. Existing HTTP tests verify invalid metadata, immutable identity/ownership, control isolation, unchanged exported evidence and submission replay. Browser checks cover all four edit/clear flows, refresh persistence, missing-definition feedback and seed warning with allowed edits and refused cleanup. Existing dependency deprecation warnings remain. `git diff --check` passed.
- Local review: reviewed baseline `253e125` through `62b44ea` against this ticket, parent spec, glossary and ADRs 0006/0007. Standards: zero findings. Spec: zero findings. Scoped metadata writes preserve existing persistence semantics; no deletion behavior changed. Updated older browser selectors to distinguish displayed metadata and creation alerts from editor fields and alerts.
- CodeRabbit: not requested and not run. Remaining gaps: none for ticket 03. Merged the latest integration branch before handoff; it was already up to date at `253e125`. Next action: integrate this branch into the feature integration branch.

### Review fixes, 2026-12-02

Implementation commit `2c6cbf0` addresses the accepted CodeRabbit findings affecting these shared forms, creation locks, metadata preservation, and deletion workflows. Acceptance checkboxes remain satisfied; no product scope was removed. See [review dispositions](../coderabbit-findings.md) for each finding and verification limits.

Local Standards/Spec inspection found no remaining identified defects. CodeRabbit actually completed with ten findings on the earlier implementation; all ten were accepted and addressed. No CodeRabbit rerun was performed. The recorded TDD limitation applies: several fixes were implemented after inspection before their regression tests were added.

Latest integration branch merged before handoff, already up to date at `30fad04`. Preserve the implementation worktree for integration. Next action: merge the review-fix branch into the integration branch.

Verification on the final implementation: `TEST_DATABASE_URL=<local-test-service> uv run pytest -q` passed 224 tests in 189.90 seconds, with Starlette deprecation and Pydantic alias warnings. Focused deletion/configuration run passed 28 tests before the final stale-response case; seed/cleanup run passed 20 tests after the lock-order correction. Final full suite includes all four new browser regressions. `uv run mypy src/analytics` passed all 19 source files; `git diff --check` passed. Initial focused failures exposed a changed button label and missing JavaScript explanation, both corrected and verified. No known acceptance blocker remains; dedicated cross-control contention and query-cost measurements remain untested.
