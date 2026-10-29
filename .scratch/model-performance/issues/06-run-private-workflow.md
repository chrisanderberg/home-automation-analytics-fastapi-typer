# 06: Run the complete private workflow

**What to build:** Run the private FastAPI/PostgreSQL deployment through Docker Compose and demonstrate the complete path from control configuration to saved evidence and offline reports.

**Blocked by:** 03: Maintain definitions without losing evidence; 05: Compare evaluation variants.

**Status:** ready-for-agent

- [x] Provide a reproducible Docker Compose startup with database readiness, schema migration before API readiness, and persistent PostgreSQL storage. Bind access for private use, with localhost as the default; explain intentional trusted-network access without adding application accounts or public hosting.
- [x] Document prerequisites, configuration, startup, shutdown, migration, CLI installation/use, and the distinction between stopping services and intentionally destroying stored data. Use example configuration rather than embedded personal credentials.
- [x] Demonstrate configuration of two controls through the API, collection under multiple model-condition combinations and two variants, one control’s CSV export, and both terminal and CSV reports from that export.
- [x] Use a small known dataset in an end-to-end acceptance test with real PostgreSQL. Assert exact exported counters and expected ranks/percentages, including the shared-population comparison. Confirm the other control remains isolated.
- [x] Stop the service and prove that the saved CSV still produces the same analytical reports offline. Restart the deployment without removing volumes and verify evidence plus retry protection remain intact.
- [x] Exercise empty exports and at least one invalid submission in the operator workflow. Keep schema/header agreement between service and CLI covered by the end-to-end test.
- [x] Run the complete required checks and fix integration issues. Earlier tickets retain their focused API/CLI tests; this slice adds deployment and interoperability coverage rather than deferring all testing until now.
- [x] Do not add a dashboard, direct-download requirement, historical report storage, or automated convergence decision. Ensure the operating instructions describe the external control system’s responsibility for user-initiated transition measurement.

## Comments

### 2026-10-29 implemented; Docker acceptance pending

Implementation commit: 688932c. Dockerfile, Compose configuration, operator
instructions, repeatable operator/Compose verification scripts, and the HTTP/CLI
end-to-end test are implemented.

All 57 tests and strict typechecking passed. Compose configuration validated
with the actual Compose CLI. The native real PostgreSQL/API workflow passed,
including stopping both processes during offline reporting and verifying retained
evidence and retry protection after restart. Local Standards and Spec reviews
found no code issues. CodeRabbit completed with zero findings. See the
[review record](../reviews/06-coderabbit.md).

At this checkpoint, startup and volume-lifecycle verification were pending
because no Docker daemon was available. The completion record below supersedes
that blocker.

### 2026-10-29 Docker acceptance completed

Installed Ubuntu docker.io 29.1.3 and docker-compose-v2 2.40.3, enabled the Docker
daemon, and added the current user to the docker group. Ran the existing
`scripts/verify_compose.py` with refreshed group membership; it exited 0.

The image built successfully. PostgreSQL readiness, schema migration before API
health, exact exports, terminal/CSV reporting, isolation, invalid input, and
empty exports passed. Reports remained identical while containers were removed.
Recreating the deployment with its retained volume preserved evidence and retry
protection. The check removed only its randomly named test project and volume.

No code changes or integration fixes were required. All ticket acceptance
criteria are now checked. The prior 57-test suite, typechecking, local reviews,
and zero-finding CodeRabbit review still apply to the unchanged implementation.

All six implementation tickets are delivered. Next operator action: follow
`docs/operations.md` to configure and start a persistent private deployment.
