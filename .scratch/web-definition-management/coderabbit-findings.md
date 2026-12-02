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
