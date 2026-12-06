# 03: Preserve browser failure evidence

Status: ready-for-agent
Blocked by: None

## What to build

Give developers and agents inspectable evidence when an existing Playwright test fails against synthetic data. Keep capture in shared test setup and support the existing pytest entry point.

## Acceptance criteria

- [ ] Shared capture applies to all existing Playwright tests running against synthetic data.
- [ ] Failed tests retain an openable trace and screenshot plus diagnostics for page errors, network failures, and HTTP error responses in a predictable ignored directory.
- [ ] Failure output points to the artifact directory, and the capture identifies the test name, URL, and viewport.
- [ ] Passing tests discard temporary recordings.
- [ ] A deliberately failing browser check demonstrates retained, usable artifacts. A passing check demonstrates cleanup.
- [ ] The agent guide explains how to locate and inspect failure artifacts.
