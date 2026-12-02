# Web definition management

Status: ready-for-agent
Blocked by: None

## Problem Statement

Operators can view analytics reports in the browser but must use the API to manage controls, models, conditions, and evaluation variants. They need a web workflow for setup and ongoing maintenance, including deliberately deleting definitions and their associated data. The current ordinary deletion API refuses evidence-backed deletion, so it cannot support that workflow by itself.

## Solution

Provide a configuration page linked from reports where operators can create, browse, update, and delete definitions. Operators select a control to manage its models, conditions, and evaluation variants, and can return to that control's reports.

Support explicit deletion of associated evidence with a preview, clear warnings, and confirmation. Keep ordinary API deletion protected, preserve seed ownership restrictions, and permanently reserve deleted identifiers so delayed submissions cannot populate a replacement definition.

## User Stories

1. As an operator, I want to open configuration from reports, so that I can manage definitions where I already inspect results.
2. As an operator, I want to browse all controls, so that I can find the control I need to configure.
3. As an operator, I want to create a control without adding children immediately, so that I can set up analytics incrementally.
4. As an operator, I want to select a control before managing its child definitions, so that changes apply to the intended comparison domain.
5. As an operator, I want to create models for a control, so that my external system can submit evidence for distinct automation strategies.
6. As an operator, I want to create conditions for a control, so that my external system can identify the contexts of observations.
7. As an operator, I want to create evaluation variants for a control, so that different measurement definitions have separate evidence.
8. As an operator, I want to choose each definition's identifier, so that I can reference it from my external configuration.
9. As an operator, I want to supply an optional name and description, so that definitions are understandable beyond their identifiers.
10. As an operator, I want to copy identifiers, so that I can transfer them accurately into the external system.
11. As an operator, I want to browse definitions without evidence, so that incomplete setup remains visible.
12. As an operator, I want creation errors to explain invalid, existing, or reserved identifiers, so that I can correct my input.
13. As an operator, I want to change or clear a name and description, so that metadata stays useful as my setup evolves.
14. As an operator, I want identifiers and control ownership to remain fixed during editing, so that metadata changes do not redirect existing evidence.
15. As an operator, I want materially changed model behavior or measurement definitions to use new identities, so that unlike evidence stays separate.
16. As an operator, I want to return to reports for the selected control, so that I can inspect its results after configuration.
17. As an operator, I want to delete an unused definition after a simple confirmation, so that I can remove setup mistakes.
18. As an operator, I want an explicit option to delete a definition with evidence, so that I can intentionally remove unwanted accumulated data.
19. As an operator, I want a deletion preview to identify the definition and affected evidence count, so that I understand what will be removed.
20. As an operator, I want evidence-backed deletion to require typing the identifier, so that a mistaken click does not authorize data loss.
21. As an operator, I want control deletion to show child counts and remove its children together, so that I can remove the whole configuration deliberately.
22. As an operator, I want deletion of a model, condition, or variant to preserve unrelated definitions and evidence, so that cleanup stays within its stated scope.
23. As an operator, I want matching submission retry records removed with deleted evidence, so that retries do not report remembered success for deleted definitions.
24. As an operator, I want deleted identifiers to remain reserved across restarts, so that delayed submissions cannot be attributed to a replacement definition.
25. As an operator, I want changed data to invalidate a deletion confirmation, so that I never authorize deletion using an outdated preview.
26. As an operator, I want failed deletion to leave all affected data intact, so that an error cannot leave a partially deleted configuration.
27. As an operator, I want a reminder to stop or update external submissions before deletion, so that I can avoid sending observations for missing definitions.
28. As an operator, I want seed-owned deletion restrictions explained, so that I know when verified scenario cleanup is required.
29. As an operator, I want a warning before editing seed-owned metadata, so that I understand the effect on verified scenario cleanup.
30. As an API client operator, I want ordinary deletion to retain its evidence protections, so that existing scripts do not silently gain destructive behavior.
31. As an API client operator, I want access to the same explicit preview-and-confirm deletion workflow, so that intentional cleanup follows the same rules as browser operations.

## Implementation Decisions

- Definitions describe identities and optional metadata. The external control system continues to own executable model behavior, condition detection, acceptability rules, observation eligibility, and measurement.
- Extend the existing server-rendered web application and definition-management service. Reuse existing creation, listing, retrieval, and metadata-update behavior where it satisfies this spec. No separate frontend framework is required by this design.
- Configuration is a separate page linked from reports. Child management is scoped to the selected control; return navigation preserves that control context.
- Browse persisted definitions rather than deriving configuration lists from evidence. Empty controls and definitions without observations remain visible.
- Creation requires an operator-chosen identifier and accepts optional name and description. Preserve existing identifier syntax and uniqueness scopes: controls are global; child identifiers are unique within their collection and control.
- Updates change or clear name and description only. Identifiers and owning controls are immutable. Metadata edits preserve evidence and retry records.
- Ordinary API deletion continues to refuse evidence-backed deletion. Add an explicit preview-and-confirm API workflow for destructive deletion, used by the browser and available to external clients. Exact route names and transport fields remain implementation choices.
- A deletion preview identifies the definition type and identifier and counts affected evidence records. A control preview also reports child counts. Evidence counts represent accumulated model-condition-variant records, not a count of raw events.
- Evidence-backed deletion warns that associated data will be deleted and requires typing the identifier before enabling "Delete definition and data". Definitions without evidence use a simple confirmation.
- The dialog reminds operators to stop or update external submissions. Deletion does not control the external automation.
- Deleting a model removes every evidence row referencing it across conditions and variants within its control. Deleting a condition or evaluation variant applies the equivalent matching rule. Other definitions and unrelated evidence remain intact.
- Deleting a control removes all its child definitions, evidence, and submission retry records. Child deletion removes only matching submission retry records; each accepted submission belongs to one model-condition-variant combination.
- Delete definitions, matching evidence, and matching retry records atomically. Failure leaves all affected state intact. Subsequent submissions referencing a deleted definition fail rather than returning a remembered success.
- Persist minimal reservations for deleted identifiers within their original scope. Reservations survive service restarts and prevent recreation. This rule applies to ordinary definition deletion as well as explicit destructive deletion; verified seed scenario cleanup retains its separate lifecycle contract.
- Validate confirmation against the affected state atomically with deletion. New children, new evidence rows, or changed evidence counters require a fresh preview and confirmation. Equal record counts alone are insufficient to establish unchanged data. Coordinate this with concurrent submissions using the service's transaction and locking conventions.
- Existing seed-owned definitions retain ordinary deletion restrictions, including through the explicit destructive workflow. Explain the restriction and direct operators to verified scenario cleanup. Metadata edits remain allowed, with a warning that altered metadata can prevent cleanup.
- Introduce persistent identity reservations through a migration that preserves existing definitions, evidence, retry records, and seed ownership. The storage representation and confirmation mechanism are implementation choices.

## Testing Decisions

- The user confirmed two existing seams: browser interaction with a running service, and the public HTTP API backed by real PostgreSQL. Prefer these over internal helper tests or mocked persistence.
- Good tests assert observable outcomes using independently specified examples: definitions visible through the API and UI, exported evidence, request responses, and successful or rejected follow-up submissions. They should not mirror query structure or private implementation details.
- Test configuration navigation and all four definition types in the browser, including empty setup, optional metadata, edits and clearing fields, copyable identifiers, validation feedback, and return navigation to reports.
- Test simple deletion, evidence warnings, affected counts, typed confirmation, cancellation, seed restrictions, and seed metadata warnings through browser interactions.
- Exercise stale preview behavior in the browser by changing data through the public API before confirmation. Confirm that the UI requests a new confirmation rather than silently deleting the changed data.
- Use HTTP integration tests for each deletion scope with multiple controls and unrelated combinations. Verify matching evidence disappears, unrelated evidence and definitions survive, and control deletion removes its full scope.
- Verify matching retry records are removed through observable API behavior, including rejected submissions for deleted definitions. Verify unrelated retry keys retain their original replay and conflict behavior.
- Verify ordinary API deletion still rejects evidence-backed definitions and explicit deletion cannot bypass seed protections.
- Test invalid, existing, and reserved identifiers, including reservation persistence across service restart and isolation between child collections and controls.
- Exercise submissions racing deletion and data changing after preview, including counter-only changes with unchanged row counts. Assert atomic outcomes and preservation of all data when deletion fails.
- Test migration from the prior schema with existing data, not only an empty database. Verify existing definitions, exports, replay behavior, and seed ownership survive the upgrade.
- Prior art includes existing definition HTTP tests, maintenance tests for metadata preservation and deletion races, seed ownership and cleanup tests, and Playwright report tests against a live service. Reuse their database isolation and service setup.
- Retain report and verified seed cleanup regression coverage, including the existing clean-and-reseed lifecycle.
- These are planned checks. No implementation tests have been run for this specification task.

## Out of Scope

- Executing automation models or configuring condition detectors, acceptability rules, or measurement logic in analytics.
- Editing identifiers, moving definitions between controls, or sharing child identities across controls.
- Editing or reclassifying historical evidence.
- Archival, restoration, or an undo mechanism for deleted data.
- Reusing identifiers removed through definition deletion.
- Adding seed scenario cleanup to the configuration CRUD workflow or bypassing seed ownership protections.
- Changing report calculations or the offline CSV reporting contract.
- Implementing application code as part of this specification task.

## Further Notes

The design was confirmed after questions Q1 through Q19. The user subsequently confirmed the browser and public HTTP testing seams. Readiness describes the specification; it does not authorize implementation.

[ADR 0007](../../docs/adr/0007-reserve-deleted-definition-identifiers.md) records permanent identifier reservation and its tradeoff. [ADR 0006](../../docs/adr/0006-register-seed-ownership-for-safe-cleanup.md) remains authoritative for verified seed cleanup. Existing domain terminology remains sufficient; no glossary additions are required.

Operators should stop ingestion before attempting deletion of actively changing data, because each affected-state change invalidates confirmation. No automatic retry may silently broaden the deletion they confirmed.

## Comments

- 2026-12-02: Recorded and confirmed design decisions Q1 through Q19 and the identifier-reservation ADR. No application code changed.
- 2026-12-02: User confirmed browser and HTTP integration testing seams. Synthesized the agreed design into the to-spec template and published it to the local tracker with status ready-for-agent. Implementation remains a separate task.

- 2026-12-02: Implementation authorized through implement-spec and completed on web-definition-management-integration. All five ticket acceptance checklists are satisfied. Implementation commits: 7c1ecc0, ebbfae5, 62b44ea, 7a4e69a, 8124f11; review fixes: a05b6a8 and 2c6cbf0, integrated through 2ab4d93. Final full suite: 224 passed; mypy passed. Local Standards review found one low issue, fixed; Spec review found none. CodeRabbit completed with ten findings, all addressed; no rerun. See review.md and coderabbit-findings.md for verification limits and dispositions. No acceptance blocker remains. Next action: run the migrated service and use configuration from reports.
