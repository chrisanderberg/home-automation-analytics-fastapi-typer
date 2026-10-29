# 06: Run the complete private workflow

**What to build:** Run the private FastAPI/PostgreSQL deployment through Docker Compose and demonstrate the complete path from control configuration to saved evidence and offline reports.

**Blocked by:** 03: Maintain definitions without losing evidence; 05: Compare evaluation variants.

**Status:** ready-for-agent

- [ ] Provide a reproducible Docker Compose startup with database readiness, schema migration before API readiness, and persistent PostgreSQL storage. Bind access for private use, with localhost as the default; explain intentional trusted-network access without adding application accounts or public hosting.
- [x] Document prerequisites, configuration, startup, shutdown, migration, CLI installation/use, and the distinction between stopping services and intentionally destroying stored data. Use example configuration rather than embedded personal credentials.
- [x] Demonstrate configuration of two controls through the API, collection under multiple model-condition combinations and two variants, one control’s CSV export, and both terminal and CSV reports from that export.
- [x] Use a small known dataset in an end-to-end acceptance test with real PostgreSQL. Assert exact exported counters and expected ranks/percentages, including the shared-population comparison. Confirm the other control remains isolated.
- [ ] Stop the service and prove that the saved CSV still produces the same analytical reports offline. Restart the deployment without removing volumes and verify evidence plus retry protection remain intact.
- [x] Exercise empty exports and at least one invalid submission in the operator workflow. Keep schema/header agreement between service and CLI covered by the end-to-end test.
- [ ] Run the complete required checks and fix integration issues. Earlier tickets retain their focused API/CLI tests; this slice adds deployment and interoperability coverage rather than deferring all testing until now.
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

The unchecked startup, volume-restart, and complete-checks criteria remain
pending because this workspace has no Docker daemon. The image has not been
built and the Compose volume lifecycle has not run. This ticket is not yet fully
accepted; configuration validation is not deployment verification.

Next action: provide Docker Engine and Compose with a running daemon accessible
to this user, then run `uv run python scripts/verify_compose.py`. Fix any failures
and reconcile the remaining acceptance criteria afterward.
