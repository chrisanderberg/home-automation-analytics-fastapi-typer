# 02: Create and browse models, conditions, and evaluation variants

**What to build:** Operators can select a control and create or inspect each of its child definition types, including definitions that have not received evidence.

**Blocked by:** 01: Create and browse controls.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] The selected control exposes separate collections for models, conditions, and evaluation variants, with understandable empty states.
- [ ] Each type supports creation with a required chosen identifier and optional name and description; identifiers can be copied afterward.
- [ ] Browsing reads persisted definitions and includes definitions without evidence. No child creation is required when creating a control.
- [ ] Creation and browsing remain scoped to the selected control. Child identifiers are unique within their collection and control; the same identifier remains valid in other collections or controls.
- [ ] Invalid or duplicate identifiers and missing controls produce actionable feedback without partial writes.
- [ ] Navigation preserves the selected control when returning to its reports.
- [ ] Browser tests exercise creation and browsing for all three types; public HTTP tests with real PostgreSQL verify isolation, validation, and persistence without mocked storage.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.
