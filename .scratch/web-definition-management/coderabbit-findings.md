# CodeRabbit review findings

Review completed successfully against baseline 1155218354110a1fd3fc698f7512a8d719f10f3b and committed head a05b6a8. Ten findings: two major and eight minor. Validate each against current code; record disposition and checks.

1. Minor: tests/test_deletion.py replay preservation test should compare surviving CSV before and after replay, not only line count and changed-payload 409.
2. Minor: configuration deletion dialog allows Cancel/Escape while confirmation request is in flight. Disable dismissal and display pending state until response settles; restore on failure.
3. Minor: late preview response for a cancelled dialog can overwrite the next dialog. Track opening/request identity and ignore stale success and failure responses.
4. Minor: configuration forms default to native GET if JavaScript fails, leaking metadata into URL without saving. Prevent GET fallback, explain JavaScript requirement, and enable submission only after handlers attach.
5. Major: global advisory lock 741903 serializes unrelated controls, including a preview waiting on ingestion for one control blocking deletion/seed creation for others. Evaluate control-scoped advisory locks consistently across control creation, deletion and seed registration, ordered for multi-control manifests.
6. Major: ordinary DELETE builds and hashes entire evidence and retry snapshot just to return 409. Use evidence existence check for ordinary deletion; retain full snapshot for preview and explicit confirmation. Preserve reservation and missing-definition behavior.
7. Minor: seed reservation test should assert DELETE 204 and specific permanently-reserved rejection, rather than possibly passing due to live-control collision.
8. Minor: race test should assert initial observation 204 and preview evidence count one before workers start.
9. Minor: HTML textarea parsing removes a leading LF from stored descriptions. Add a sacrificial newline after opening textarea to preserve description on name-only save; cover regression.
10. Minor: browser stale-preview test creates a child immediately after clicking Delete control. Wait for preview to render before mutation to avoid test race.

Command used: `coderabbit review --agent --committed --base-commit 1155218354110a1fd3fc698f7512a8d719f10f3b --config docs/agents/review.md GLOSSARY.md docs/adr/0002-external-cumulative-evidence.md docs/adr/0006-register-seed-ownership-for-safe-cleanup.md docs/adr/0007-reserve-deleted-definition-identifiers.md .scratch/web-definition-management/spec.md .scratch/web-definition-management/issues/*.md`.

## Disposition, 2026-12-02

All ten findings independently confirmed and accepted. Prepared worktree started clean at integration commit 30fad04.

1. Compare surviving CSV byte-for-byte before and after replay, retaining row-count and conflict checks.
2. Disable Cancel, prevent Escape, show pending text, and restore dismissal on failure. Added browser regression.
3. Associate preview results and failures with the dialog opening; ignore stale responses. Added delayed-response browser regression.
4. Forms use POST and initially disabled submit buttons. Attach handlers before enabling submission; show the JavaScript requirement until initialization completes. Added JavaScript-disabled browser coverage.
5. Creation, deletion, and seed registration use the same control-derived advisory key. Seed manifests acquire distinct actual lock keys in sorted order before registration and parent locks. Cleanup keeps its existing registration-then-parent order and never waits for an advisory lock. Hash collisions can serialize unrelated controls but cannot reverse advisory lock ordering.
6. Ordinary DELETE checks definition existence and uses a limited evidence-existence query. Full snapshots remain exclusive to preview/confirmation. Missing-definition handling and atomic reservations remain intact.
7. Assert successful initial DELETE and the specific permanent-reservation rejection.
8. Assert initial observation success and one preview evidence record before racing.
9. Add a sacrificial textarea newline. The browser regression failed with the leading newline missing, then passed and verified preservation after a name-only save.
10. Wait for the preview confirmation button to become enabled before mutating the control.

Local review of fixes: Standards and Spec, no remaining identified defects. No additional local review agents or CodeRabbit rerun used. The completed CodeRabbit run and original command above remain the review provenance.

Verification limits: only the newline slice and JavaScript explanation correction have recorded red-to-green runs in this worktree; the other fixes were implemented after code inspection and checked with regression tests. Dedicated blocked-ingestion cross-control timing coverage and query-cost instrumentation were not added. Preview/confirmation still materialize their affected snapshots. Existing dependency deprecation warnings remain.

Verification on the final implementation: `TEST_DATABASE_URL=<local-test-service> uv run pytest -q` passed 224 tests in 189.90 seconds, with Starlette deprecation and Pydantic alias warnings. Focused deletion/configuration run passed 28 tests before the final stale-response case; seed/cleanup run passed 20 tests after the lock-order correction. Final full suite includes all four new browser regressions. `uv run mypy src/analytics` passed all 19 source files; `git diff --check` passed. Initial focused failures exposed a changed button label and missing JavaScript explanation, both corrected and verified. No known acceptance blocker remains; dedicated cross-control contention and query-cost measurements remain untested.
