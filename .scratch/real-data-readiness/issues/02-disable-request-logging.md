# 02: Disable request logging

**What to build:** The packaged service operates without per-request access histories or payload-bearing operational diagnostics.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [x] Disable default HTTP access logging in the supported container deployment.
- [x] Operational startup and failure diagnostics remain usable without submitted payloads or individual user-action details.
- [x] Synthetic successful and rejected requests produce no per-request access records in captured service output and do not expose submitted payloads.
- [x] Document the logging behavior and preserve deployment health checks without introducing a request timeline, diagnostic event journal, or alternate payload logger.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.

- 2026-12-02 completion: Implementation commit `dc20393e245ec60b7bf9a18747b96ff0dd2a56e4` disables packaged access logging and adds fixed, payload-free failure diagnostics bounded to one message per category per process. README and operations documentation describe the behavior and health checks remain enabled. Resumed from prepared base `75bff13058cb1778bacbd4eeb116f67fc3702dbe` by fast-forward merging the existing implementation branch.
- Verification on resumed branch: `uv run python scripts/verify_compose.py` passed against its disposable Compose PostgreSQL deployment. This exercised 201/409/422/404/204 responses, a payload-bearing database error returning 500, absence of marker/access records/tracebacks, startup output, two database-outage requests with one fixed diagnostic, container health, full app/database restart with retained volume, offline reports, persisted seed ownership, cleanup, unrelated control preservation, and reseeding. Disposable containers and volume were removed. `uv run mypy src/analytics/diagnostics.py` and `git diff --check` passed. The existing local test database container was confirmed on loopback port 55439 but was not used by the isolated Compose check.
- Local review: reviewed `75bff13..dc20393` against this ticket, its specification, repository review criteria, glossary, and domain decisions. Standards: zero findings. Spec: zero findings. Logging retains only fixed process-level failure categories and no request contents or identifiers. No additional coding standards or contribution file was present. No implementation edits were needed during resumption.
- CodeRabbit: not run in this child task; parent will perform the final integrated review. Full pytest/browser suites were not rerun because this resumption changes only handoff documentation and the packaged check covers the logging boundary. Prior agent's claimed run was not treated as independently verified evidence; the packaged check above was rerun here. No outstanding acceptance gaps for ticket 02. Other readiness tickets remain outside scope.
- Integration: merged latest local `real-data-readiness-integration` at `75bff13058cb1778bacbd4eeb116f67fc3702dbe` with no additional changes. Next action is parent integration and CodeRabbit review. Original implementation and resumed worktrees remain available for merging.

- Final integration update: integration advanced during verification. Merged `cd877aabd31353fed10fa4c43631b43dd28a9e55` in merge commit `44c4474b5e9c35d990613e9726cc496378c34636`, including ticket 01 nonce-only changes, without conflicts. The packaged pass above predates this final merge; post-merge diagnostics mypy and diff whitespace checks passed. Parent should run combined acceptance verification on the integrated head before final approval.

- 2026-12-04 historical audit: Reviewing the entire change from main `034df98be5c630ce1c5606a1a10184b71b738971` identified PostgreSQL error details as an additional source of submitted values. The accompanying Compose correction suppresses SQL error messages, statements, and parameter logging. Packaged verification now checks both API and database logs; operations documentation explains the diagnostic tradeoff.
- Verification recovered from the interrupted audit: full pytest completed with 240 passed and two warnings; disposable Compose verification passed, including payload-bearing errors, outage diagnostics, restart persistence, reporting, and seed cleanup. Strict mypy was rerun successfully across 47 source files; whitespace checks passed. Local Standards review has zero remaining documented violations or actionable smells. Local Spec review has zero remaining confirmed findings after this correction. Host timer and firewall checks remain deployment-host work.
- Full-baseline CodeRabbit is the next required step and is not yet complete. Its final receipt will remain under the worktree Git directory so recording completion does not alter reviewed content. The baseline remains fixed at main above across all fixes and reruns.
