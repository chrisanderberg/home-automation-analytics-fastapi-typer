# 03: Edit definition metadata

**What to build:** Operators can change or clear names and descriptions for every definition type while preserving identity, ownership, and recorded evidence.

**Blocked by:** 02: Create and browse models, conditions, and evaluation variants.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Controls, models, conditions, and evaluation variants expose editable names and descriptions, including the ability to clear either field.
- [ ] Identifiers and owning controls cannot be changed through metadata editing; materially changed model behavior or measurement definitions require new identities.
- [ ] Saved edits appear in configuration after refresh. Invalid input or a missing definition produces actionable feedback.
- [ ] Metadata updates preserve evidence and submission replay behavior, and do not change unrelated definitions.
- [ ] Before editing seed-owned metadata, the UI warns that changes can prevent verified scenario cleanup. Such edits remain allowed.
- [ ] Browser tests cover editing and clearing metadata across all definition types and the seed warning. Public HTTP tests with real PostgreSQL verify immutability, control isolation, unchanged evidence, and replay behavior.

## Context

Parent specification: Web definition management. Use its agreed domain boundaries, browser and public HTTP testing seams, and scope exclusions.

## Comments

- 2026-12-02: Published from the user-approved five-ticket breakdown. This ticket records planned work; implementation has not started.
