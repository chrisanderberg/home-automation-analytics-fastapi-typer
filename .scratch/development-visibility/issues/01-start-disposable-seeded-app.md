# 01: Start and inspect a disposable seeded app

Status: ready-for-agent
Blocked by: None

## What to build

Provide one documented command that starts an isolated app from the current checkout, loads and verifies a synthetic scenario, and prints links for inspecting the seeded state. Leave the instance running for edits and refreshes. Give each instance its own status and stop commands.

## Acceptance criteria

- [x] From a fresh checkout with prerequisites installed, one command starts real Docker PostgreSQL and a reload-enabled API from the current checkout. It uses no deployment environment file, test database URL, deployment credentials, or Chromium.
- [x] Startup binds the API to an automatically assigned loopback port, applies the normal migrations, waits for readiness, and returns successfully only after seed verification.
- [x] Startup defaults to the overview scenario and accepts another service-compatible scenario from the existing catalog.
- [x] Successful startup leaves the app running and prints seeded report links, configuration, Swagger, evidence CSV export links, and instance-specific status and stop commands.
- [x] Two default instances can run concurrently with separate databases and ports. A template edit appears on refreshing the same seeded report URL. Stopping one removes its processes and database while the other remains usable.
- [x] Generated CSVs and startup logs remain in ignored local output after stop. A failed start reports the failed step and log location and cleans up only the resources it created.
- [x] The agent guide documents start, inspection, status, stop, and prerequisites with actionable remedies. Its source map points to the app factory, shared calculations, report templates, and relevant tests. Packaged deployment verification stays available.

## Comments

2026-12-05. Implementation 3d6c1b1. Verified concurrent overview instances, an alternate empty scenario, report and CSV links, template reload, isolated stop, retained output, and cleanup after a seed failure. Packaged Compose verification also passed.

Standards review of fb3abfb...2e74d8b found no documented-rule violations and two minor observations. Docker calls now have timeouts. The two entry points retain separate lifecycle code for their different lifetimes and diagnostic needs. Spec review found two issues, addressed with teardown artifact retention and concrete Docker prerequisite commands. CodeRabbit completion is recorded separately by the worktree review gate.
