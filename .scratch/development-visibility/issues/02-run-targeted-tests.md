# 02: Run targeted tests with disposable PostgreSQL

Status: ready-for-agent
Blocked by: None

## What to build

Provide a documented command that takes a pytest target and makes real PostgreSQL tests runnable from a fresh checkout. Reuse an explicitly configured test maintenance connection when supplied.

## Acceptance criteria

- [x] The command accepts a pytest target and reports the test result with the corresponding exit status.
- [x] With the test maintenance connection unset, a targeted database test runs against a disposable PostgreSQL server without deployment configuration. The command removes the server when the test run exits, including when a test fails.
- [x] With the test maintenance connection supplied, the command uses it and preserves the existing per-test database creation, migration, and cleanup. Only the databases created for tests are removed.
- [x] Missing prerequisites are reported with actionable installation commands, including Chromium for browser tests.
- [x] The agent guide documents focused commands for offline reporting, database changes, and browser changes.

## Comments

2026-12-05. Implementation 46b7d82. Verified targeted database and browser runs, offline tests without Docker, automatic cleanup after passing and failing runs, and preservation of a supplied maintenance database. Checked prerequisite messages and mypy.

Standards review of fb3abfb...2e74d8b found no documented-rule violations and two minor observations. Docker calls now have timeouts. The two entry points retain separate lifecycle code for their different lifetimes and diagnostic needs. Spec review found two issues, addressed with teardown artifact retention and concrete Docker prerequisite commands. CodeRabbit completion is recorded separately by the worktree review gate.
