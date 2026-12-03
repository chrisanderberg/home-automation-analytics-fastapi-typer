## Agent skills

### Issue tracker

Specs and tickets live in local Markdown under `.scratch/`. Before creating, reading, or updating them, read `docs/agents/issue-tracker.md`.

### Triage labels

Use the default five triage labels. Before triaging work, read `docs/agents/triage-labels.md`.

### Domain docs

This repository has one domain context. Before exploring or changing domain behavior, read `docs/agents/domain.md`.

### Reviews

Before reviewing changes or preparing a PR for review, read `docs/agents/review.md`. Follow its mandatory review completion gate after local review, including CodeRabbit reruns until clean.

### Implementation handoff

Before finishing an implementation task, complete the implementation handoff in `docs/agents/issue-tracker.md`. Require the review completion check in `docs/agents/review.md` before final handoff.

### Portability and privacy

Use repository-relative paths and generic examples in tracked files. Keep personal names, usernames, email addresses, machine-specific home paths, and real credentials out of documentation, fixtures, and commit messages. Keep deployment credentials in ignored local configuration.
