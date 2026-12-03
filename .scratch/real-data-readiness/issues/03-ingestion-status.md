# 03: Persistent ingestion status per control

**What to build:** Operators can see whether new aggregate evidence is arriving for each control without retaining a submission history.

**Blocked by:** 01: Nonce-only duplicate protection.

**Status:** ready-for-agent

## Acceptance criteria

- [x] Expose and display only the agreed per-control ingestion summaries: latest receipt of committed new evidence, accepted-new-submission count, and ignored-duplicate count.
- [x] A new accepted submission updates its evidence, nonce, and summary consistently. A valid duplicate increments only the duplicate count and does not refresh the new-evidence receipt time.
- [x] Failed submissions do not appear as accepted evidence; concurrent duplicate requests cannot double-count acceptance.
- [x] Display a clear initial state before a control receives evidence. Label receipt time as service acceptance rather than household action time.
- [x] Summaries persist across app and database restarts and remain isolated between controls.
- [x] Do not add rejection histories, per-submission timestamps, payloads, fingerprints, timelines, or extra ingestion metrics.
- [x] Browser and public HTTP tests with real PostgreSQL cover initial states, acceptance, changed-content replay, failures, isolation, concurrency, and summary persistence. Use independent expected aggregate values.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.


### 2026-12-02 implementation handoff

- Prepared base confirmed at `cd877aa`; implementation commit `34cdde5` adds migration 0005, the public per-control ingestion-status endpoint, and the configuration display. Integration through `65106dd` merged as `77a6454`.
- Summary columns belong to controls and are included in complete database backups. The control lock serializes acceptance and duplicates; evidence, nonce, and summary commit or roll back together. No submission history or extra metrics were added.
- Actual red-green checks: the HTTP summary test failed with 404 before implementation, then passed; the Chromium test failed on the missing initial-state text, then passed after display implementation.
- Checks run with isolated real PostgreSQL databases: evidence/configuration/deletion suite, 48 passed; evidence/seed/demo-cleanup suite, 38 passed. After integration merge, evidence plus ingestion browser tests, 19 passed. `uv run mypy src` passed for all 20 modules; `git diff --check` passed.
- `uv run python scripts/verify_compose.py` passed on the implementation before integration, including identical summaries after API and PostgreSQL container recreation with retained storage. The standalone native-PostgreSQL restart script was extended but not run because native server binaries are unavailable.
- Local review against `cd877aa` through `77a6454`: Standards, no outstanding findings; Spec, no outstanding findings. Checked control locking, rollback, duplicate receipt stability, deletion scope, fixed-size persistence, API isolation, and browser labels. Removed a duplicate import introduced by integration merge.
- CodeRabbit was not run, as directed; deferred to the parent final review. Backup/restore acceptance remains ticket 04's responsibility; its complete database backup must include these control columns. Next action: integrate this branch and run the combined backup/recovery review.
- Post-merge Compose verification also passed, including the integrated logging assertions and persistent ingestion summaries across app/database recreation.
- Final integration advance through `18ad45c` merged as `9a751e9`. Extended the packaged application recovery test with exact ingestion-summary equality after restoring into a separate empty deployment. `uv run pytest tests/test_backup.py::test_application_recovery -q` passed, including restored nonce protection and continued collection. Mypy and whitespace checks passed again. Local review of the recovery assertion and merge found no additional issues.
