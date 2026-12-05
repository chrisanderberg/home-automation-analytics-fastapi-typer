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

- Historical CodeRabbit round 1 completed on `cbe979d` against the fixed main baseline with 15 findings. Dispositions:
  - Readiness-label change rejected: `docs/agents/issue-tracker.md` explicitly says to keep the five readiness labels and determine completion from checked acceptance and dated notes. `ready-for-agent` is not a delivery-state label. This applies to the terminal spec and all five CRUD tickets.
  - PostgreSQL 14 restore compatibility rejected: the supported deployment pins PostgreSQL 17 in `compose.yaml`, and the restore command runs `psql` inside that same db container. An older host client is never used. Supporting older replacement images is outside the specification. Existing restore tests exercise the supported version.
  - Manual retention clarified: manual dumps are intentionally outside daily retention; the operations guide now explicitly tells operators to remove unwanted manual dumps.
  - Fixed scheduled backup failure reporting when docker is absent; regression invokes the real command with an empty executable search path.
  - Restored offline reports without a service URL; workflow verification now omits URL for both local report steps.
  - Strengthened ingestion-status HTTP checks, initial duplicate-count assertion, and successful deletion-preview checks.
  - Added bounded CLI and PTY execution, PTY cleanup on startup failure, explicit UTF-8 fixture reads, and database deadlines in the deletion race.
  - Browser fixture assertions now inspect the mode value. Concurrent report checks wait for committed writer progress between reads while retaining snapshot-consistency assertions.
  - Validation and the next full-baseline CodeRabbit result are pending. No scope reduction or review-rule suppression was applied.

- Round 1 fix validation: full pytest yielded 237 passed and four failures caused by SQLAlchemy URL encoding of new psycopg test timeout options. Changed only those options to psycopg's connection formatter; all four affected cases then passed. Strict mypy passed across 47 files and diff checks passed. No remaining local Standards or Spec issue identified in the fixes. Full-baseline CodeRabbit rerun remains required.

- Historical CodeRabbit round 2 completed on `c8cdb27`, same baseline, with nine findings. Fixed completed-dump preservation after uncertain status updates, seed error preservation, hidden deletion confirmation labels, invalid comparison-test setup, PTY deadlines/cleanup, and scheduling-test diagnostics/timing margins. Added command-boundary failure checks and browser visibility assertions.
- Rejected the legacy migration finding: the parent readiness specification explicitly states, "This is an unused prototype. Existing development data does not need preservation. No legacy-schema migration, old-backup remediation, or backward compatibility for the rejected payload-retention design is required." Reintroducing saved payloads and backfill would contradict that approved scope. Future real-data upgrades remain supported through their agreed procedure.
- Clarified rather than relaxed the gate: only zero findings with outcome `completed` qualify. `completed_with_warnings` remains blocked even with no reported unreviewed files, as now stated in runner documentation and failure output and covered by the command tests. No warning result was treated as clean.

- Round 2 validation: 67 targeted tests passed across scheduling, seeding, browser CRUD, comparison, terminal rendering, and review gate; strict mypy passed all 47 files and diff checks passed. Local reinspection found no remaining Standards or Spec defect in these fixes. Full-baseline CodeRabbit rerun remains required.

- Historical CodeRabbit round 3 completed on `07d115f`, same baseline, with 13 findings. The repeated migration request remains rejected under the explicit unused-prototype requirement; the migration now documents that assumption at its definition. Fixed directory fsync before backup success, comparison selector recovery after errors, evidence row identity/count checks, Unicode field completeness, registration-race winner matching, independent context-fingerprint invalidation, and Git test isolation. Browser tests now reach scroll regions through Tab and await the actual old preview handler before checking the new dialog. Terminal tests require footers before checking spacing. Compose teardown failures now report diagnostics and preserve an existing test-body failure.
- The backup durability fix synchronizes the destination directory after the final rename and before status publication or pruning. Failed synchronization retains the completed dump and follows the existing failure path. The full suite is being rerun before the next CodeRabbit round.

- Round 3 validation completed: full pytest 244 passed with two warnings; strict mypy passed 47 files and whitespace checks passed. Local reinspection found no remaining Standards or Spec defect in these fixes. The next full-baseline CodeRabbit run is required before handoff.

- Historical CodeRabbit round 4 completed on `7b3f522` with seven test findings. Added explicit unrankable diagnostics, corrected-overflow counter checks, rendered score-label order, Git environment isolation, backup subprocess deadlines, Docker-assigned loopback ports, and bounded daemon server teardown. Targeted run: 113 passed, one scheduling failure due to the dynamically assigned port changing on restart. Re-read the assigned port after restart; both scheduling tests then passed. Strict mypy and whitespace checks passed. No remaining local findings in these changes; full-baseline CodeRabbit rerun pending.

- Historical CodeRabbit round 5 completed on `93db7c6` with 18 findings. Deletion tokens now include definition metadata, evidence, children and nonce count, avoiding nonce materialization and excluding ingestion receipt summaries. A duplicate-retry preview regression passes. Strengthened the identified CLI diagnostics, encoding, identity, counter, label, timeout, scope-pinning, race-response, parity and text-visibility checks. Registration races now require a successful response; they retain the approved public-request test boundary instead of inserting internal transaction hooks to force response timing.
- Validation: full run 244 passed and one Unicode-test assertion failure. Corrected header-fragment inclusion; Unicode and registration race passed. The stronger layout check required scrolling the actual text bounds instead of the padded cell; its final rerun passed. Strict mypy and whitespace checks passed. No remaining local Standards or Spec issue identified. CodeRabbit must rerun against the unchanged main baseline.

- Historical CodeRabbit round 6 completed on `f23931d` with eight findings. Fixed failed same-day backup retry and rejected reused review-completion events. Strengthened cleanup preservation/removal checks, migration evidence-before-replay checks, surviving deletion counters, and portable Docker shim invocation. Replaced the timing-dependent registration loop with a deterministic HTTP middleware response hold after the endpoint completes; replacement finishes through a separate public request before releasing and checking the original response. This does not patch persistence internals. Validation: 50 targeted tests passed, strict mypy 47 files passed, whitespace checks passed. No remaining local findings in these fixes; next full-baseline CodeRabbit pending.

- Historical CodeRabbit round 7 completed on `0de0f17` with four findings. Fixed interrupted HTTP error-body conversion and added a truncated-503 command regression. Each child clipboard check now clears the clipboard first. Concurrent report evidence changes scores, and expected scores/change are independently computed from displayed evidence.
- The requested transaction-commit test hook is rejected under seed-data spec Q14/Q16 public HTTP and command boundaries, which prohibit new persistence seams. `seeds.register` constructs `result` under transaction locks before exiting the connection context and returns that captured value; there is no post-commit read to intercept. The deterministic middleware test holds delivery after construction, proves cleanup/replacement completed before delivery, and verifies the original response. This tests the supported observable contract without pretending to exercise a post-commit read that does not exist.

- Round 7 targeted HTTP/browser suites passed; strict mypy passed 47 files and whitespace checks passed. No remaining local defect identified. The next fresh full-baseline CodeRabbit result remains required.
