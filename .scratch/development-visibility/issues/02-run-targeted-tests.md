# 02: Run targeted tests with disposable PostgreSQL

Status: ready-for-agent
Blocked by: None

## What to build

Provide a documented command that takes a pytest target and makes real PostgreSQL tests runnable from a fresh checkout. Reuse an explicitly configured test maintenance connection when supplied.

## Acceptance criteria

- [ ] The command accepts a pytest target and reports the test result with the corresponding exit status.
- [ ] With the test maintenance connection unset, a targeted database test runs against a disposable PostgreSQL server without deployment configuration. The command removes the server when the test run exits, including when a test fails.
- [ ] With the test maintenance connection supplied, the command uses it and preserves the existing per-test database creation, migration, and cleanup. Only the databases created for tests are removed.
- [ ] Missing prerequisites are reported with actionable installation commands, including Chromium for browser tests.
- [ ] The agent guide documents focused commands for offline reporting, database changes, and browser changes.
