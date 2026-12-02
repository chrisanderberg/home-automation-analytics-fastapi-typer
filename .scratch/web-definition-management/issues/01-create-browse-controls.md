# 01: Create and browse controls

**What to build:** Operators can open configuration from reports, create and browse controls, copy their identifiers, and return to reports for the selected control.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Reports link to a configuration page that lists persisted controls, including those without children or evidence, and explains an empty collection.
- [ ] Operators can create a control with a required chosen identifier and optional name and description. Existing identifier syntax and global uniqueness rules apply.
- [ ] Invalid or duplicate identifiers produce actionable feedback without creating a control.
- [ ] A created control appears in configuration and remains available after refresh and service restart.
- [ ] Operators can select a control, inspect its identifier and metadata, copy its identifier, and navigate to reports with that control selected.
- [ ] Creation registers a definition only; the UI does not imply that it installs or runs external automation.
- [ ] Browser tests against the running service cover creation, browsing, validation, copying, and navigation. Public HTTP tests with real PostgreSQL verify persistence and existing API compatibility.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.
