# Local development visibility

Status: ready-for-agent
Blocked by: None

## Problem Statement

A developer or agent starting from a fresh checkout must assemble PostgreSQL, migrations, the API, and synthetic data before inspecting a populated report. The scenario catalog provides known evidence and expected rankings, but the packaged verifier removes its instance and output when it finishes. During development, agents need stable links they can revisit after editing the checkout.

The test suite already exercises real PostgreSQL and uses Playwright for browser checks. Database setup requires a separate maintenance connection, and useful browser evidence is scattered across individual tests and temporary directories. A failing assertion alone can leave an agent guessing whether the problem came from rendering, JavaScript, or an API response.

## Solution

Provide one documented command that starts an isolated local app from the current checkout, seeds a verified scenario, and prints links and instance commands. Provide a targeted test command that can provision its own PostgreSQL server, and preserve browser failure artifacts from synthetic runs. Give agents a short map of the entry points and their verification commands.

## User Stories

1. As a developer, I want one command to start a seeded app from a fresh checkout, so that I can inspect a meaningful report without assembling the runtime by hand.
2. As an agent, I want startup to work without deployment configuration or credentials, so that I can develop in a separate checkout.
3. As an agent, I want the overview scenario loaded by default, so that my first report shows populated ranks and comparison movement.
4. As a developer, I want to select an existing scenario, so that I can reproduce ties, missing evidence, exclusions, or precision cases.
5. As an agent, I want startup to finish only after migrations, API readiness, and seed verification succeed, so that the printed links open a known state.
6. As an agent, I want links to seeded reports, configuration, Swagger, and evidence CSV exports, so that I can inspect the browser, API contract, and underlying counters together.
7. As a developer, I want the app to reload from my current checkout, so that I can edit and refresh the same seeded URL.
8. As a developer, I want startup to work without Chromium, so that I can inspect HTTP responses before installing browser tooling.
9. As a concurrent agent, I want a separate database and automatically assigned port for each instance, so that another agent can seed the same scenario independently.
10. As a developer, I want a printed status command for the specific instance, so that I can check it after the startup command exits.
11. As a developer, I want a printed stop command for the specific instance, so that I can remove its processes and database without touching other instances.
12. As an agent, I want saved CSVs and startup logs to survive shutdown, so that I can inspect the results after cleanup.
13. As an agent, I want failed startup to identify the failed step and log location and clean up its resources, so that I can diagnose and retry it.
14. As a developer, I want to pass a pytest target to a documented command, so that I can run the checks relevant to my change.
15. As an agent, I want automatic test database provisioning when no maintenance connection is configured, so that I can run database tests from a fresh checkout.
16. As a developer, I want an explicit test maintenance connection honored, so that I can keep using an existing setup with the same per-test isolation.
17. As an agent, I want missing prerequisites reported with installation commands, so that I can recover from setup failures directly.
18. As a developer, I want a failed browser test to preserve a trace and screenshot, so that I can inspect the sequence of actions and resulting page.
19. As an agent, I want page errors, failed network requests, and HTTP error responses recorded, so that I can tell which part of the workflow failed.
20. As an agent, I want the failed test to print its artifact directory and include the test name, URL, and viewport, so that I can open the right evidence after the test exits.
21. As a developer, I want passing browser tests to discard their temporary recordings, so that repeated runs keep local output manageable.
22. As an agent, I want a short source map and focused commands for offline reports, browser changes, and database changes, so that I can find the entry point and verify my work.

## Implementation Decisions

- Run the API from the current checkout with reload enabled. Use Docker for real PostgreSQL and the normal application migrations. Bind the development API to loopback on an automatically assigned port.
- Give each instance independent resources and a way to address that instance for status and shutdown. Keep the API running after verified startup. Shutdown removes only that instance's processes and database. Startup failure reports the failed step and log location, then cleans up resources created by that invocation.
- Reuse the deterministic demo catalog and existing seed and verify operations. Default to the overview scenario and support selecting a service-compatible scenario. Print seeded report links, configuration, Swagger, evidence CSV links, and instance-specific status and stop commands. Keep generated CSVs and startup logs in ignored local output after shutdown.
- Accept a pytest target in the documented test command. When the test maintenance connection is unset, provision a disposable PostgreSQL server and remove it when the test command exits, including on failure. Honor a supplied connection and preserve the existing fixture's per-test database creation and cleanup.
- Keep Chromium optional for starting the development app. Document the prerequisites for each workflow and report missing dependencies with the corresponding install commands.
- Use shared capture for all existing Playwright tests. For a failed synthetic test, retain its trace, screenshot, page errors, network failures, and HTTP error responses in a predictable ignored directory. Associate the capture with the failed test, URL, and viewport, and print its location with the failure. Discard temporary recordings for passing tests.
- Document the commands and a source map in the repository's agent instructions. Point to the app factory, shared calculations, report templates, and relevant tests. Keep the existing packaged deployment verification available.

## Testing Decisions

- Exercise the documented development commands and observe their results through the printed URLs, process and database availability, and retained files. Use the existing packaged verifier and demo service tests as prior art for migrations, readiness, known evidence, and seed verification.
- From a fresh checkout with prerequisites installed and without a deployment environment file or test maintenance connection, start two default instances. Inspect a verified seeded report and its evidence export. Change a template and refresh the same report URL to see the edit. Stop one instance, confirm its resources were removed and its output retained, and verify the other instance still works.
- Exercise a startup failure and check the reported failing step, accessible log, and cleanup of resources created by the failed start.
- Run a focused test target with automatic PostgreSQL provisioning and verify cleanup on both success and failure. Exercise the explicit maintenance connection path and confirm that only per-test databases are removed.
- Run a passing and a deliberately failing browser check on synthetic data through the existing Playwright entry point. Verify that the failure prints a usable artifact directory, that the trace and screenshot can be opened, and that browser and request diagnostics identify the test, route, and viewport. Verify that the passing check leaves no temporary recording. Use the existing screenshots and live-service browser tests as prior art.

## Out of Scope

- Live deployment observability, changes to the service logging policy, and captures against household data.
- Worked examples or changes for the external control system's classification of acceptability and observation eligibility.
- Changes to report calculations, evidence ingestion, production API contracts, and persisted schemas.

## Further Notes

The development workflow uses synthetic evidence throughout. The existing seed ownership and report calculation decisions continue to apply. Exact command names and the ignored output directory can be chosen during implementation and must match the published instructions.
