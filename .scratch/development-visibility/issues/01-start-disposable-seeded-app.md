# 01: Start and inspect a disposable seeded app

Status: ready-for-agent
Blocked by: None

## What to build

Provide one documented command that starts an isolated app from the current checkout, loads and verifies a synthetic scenario, and prints links for inspecting the seeded state. Leave the instance running for edits and refreshes. Give each instance its own status and stop commands.

## Acceptance criteria

- [ ] From a fresh checkout with prerequisites installed, one command starts real Docker PostgreSQL and a reload-enabled API from the current checkout. It uses no deployment environment file, test database URL, deployment credentials, or Chromium.
- [ ] Startup binds the API to an automatically assigned loopback port, applies the normal migrations, waits for readiness, and returns successfully only after seed verification.
- [ ] Startup defaults to the overview scenario and accepts another service-compatible scenario from the existing catalog.
- [ ] Successful startup leaves the app running and prints seeded report links, configuration, Swagger, evidence CSV export links, and instance-specific status and stop commands.
- [ ] Two default instances can run concurrently with separate databases and ports. A template edit appears on refreshing the same seeded report URL. Stopping one removes its processes and database while the other remains usable.
- [ ] Generated CSVs and startup logs remain in ignored local output after stop. A failed start reports the failed step and log location and cleans up only the resources it created.
- [ ] The agent guide documents start, inspection, status, stop, and prerequisites with actionable remedies. Its source map points to the app factory, shared calculations, report templates, and relevant tests. Packaged deployment verification stays available.
