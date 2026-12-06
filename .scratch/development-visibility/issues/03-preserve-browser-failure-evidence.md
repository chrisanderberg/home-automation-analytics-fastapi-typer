# 03: Preserve browser failure evidence

Status: ready-for-agent
Blocked by: None

## What to build

Give developers and agents inspectable evidence when an existing Playwright test fails against synthetic data. Keep capture in shared test setup and support the existing pytest entry point.

## Acceptance criteria

- [x] Shared capture applies to all existing Playwright tests running against synthetic data.
- [x] Failed tests retain an openable trace and screenshot plus diagnostics for page errors, network failures, and HTTP error responses in a predictable ignored directory.
- [x] Failure output points to the artifact directory, and the capture identifies the test name, URL, and viewport.
- [x] Passing tests discard temporary recordings.
- [x] A deliberately failing browser check demonstrates retained, usable artifacts. A passing check demonstrates cleanup.
- [x] The agent guide explains how to locate and inspect failure artifacts.

## Comments

2026-12-05. Implementation 0da1316. Verified a passing browser probe discards recordings and a deliberate failure retains a valid trace, screenshot, page errors, request failures, and HTTP error responses. A separate teardown-only failure probe also retained a valid trace, PNG, and diagnostics. The first integrated suite run passed 249 tests and failed the keyboard layout check.

Standards review of fb3abfb...2e74d8b found no documented-rule violations and two minor observations. Docker calls now have timeouts. The two entry points retain separate lifecycle code for their different lifetimes and diagnostic needs. Spec review found two issues, addressed with teardown artifact retention and concrete Docker prerequisite commands. CodeRabbit completion is recorded separately by the worktree review gate.
