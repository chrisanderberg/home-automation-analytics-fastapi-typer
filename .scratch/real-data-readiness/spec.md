# Real-data trial readiness

Status: ready-for-agent
Blocked by: None

## Problem Statement

The prototype supports definition management, aggregate evidence submission, and reports, but the operator needs a dependable way to deploy it on a home network and begin a real-data trial. Backup and recovery are missing, integration documentation contains outdated behavior, and there is no simple indication that new evidence is arriving.

The current implementation also retains each accepted submission's counters for retry comparison and enables default HTTP access logging. These conflict with the project's aggregate-only intent. Duplicate protection needs only a nonce; it must not justify retaining submission contents or fingerprints.

## Solution

Provide a verified Docker Compose deployment for one always-on host on a trusted LAN, accurate integration documentation, daily and pre-upgrade backups to a configured directory, and a tested restore procedure. Add small persistent ingestion summaries per control and a minimal backup-status display.

Keep only accumulated evidence and the minimal nonce records necessary for duplicate protection and scoped deletion. Disable per-request access logging. Validate the prototype with synthetic inputs and known expected aggregates, without recording individual user actions or adding collector flows, UI polish, or legacy migration work.

## User Stories

1. As an operator, I want to deploy the app with Docker Compose on one always-on host, so that I can start a trial without assembling separate infrastructure.
2. As an operator, I want to configure private LAN reachability, so that my intended Home Assistant and Node-RED clients can submit aggregate evidence.
3. As an operator, I want documented host-firewall restrictions, so that only intended collection and administration clients can reach the app.
4. As an operator, I want healthy startup to establish that the app and database are ready, so that I can distinguish deployment failure from lack of observations.
5. As an operator, I want accurate API documentation, so that I can integrate against the behavior actually implemented.
6. As an operator, I want an example that clearly submits increments rather than lifetime totals, so that I do not accidentally inflate evidence.
7. As an API client operator, I want the first accepted nonce to count once, so that retries do not double-count evidence.
8. As an API client operator, I want reuse of an accepted nonce to be a successful no-op regardless of changed submission contents, so that duplicate protection depends only on the nonce.
9. As an operator, I want accepted nonces to survive restarts and backups, so that outages or restoration do not remove duplicate protection for restored evidence.
10. As an operator, I want submission counters and payload fingerprints absent from retained nonce records, so that the service does not accumulate a submission history.
11. As an operator, I want default HTTP access logging disabled, so that running the app does not create per-request histories.
12. As an operator, I want operational errors free of submitted payloads and user-action details, so that diagnosing deployment failures does not undermine aggregate-only operation.
13. As an operator, I want ingestion status per control, so that activity on one control does not hide inactivity on another.
14. As an operator, I want the latest receipt time for new evidence, so that I can see whether the service has recently accepted new data.
15. As an operator, I want an accepted-new-submission count, so that I can see collection progress without a submission timeline.
16. As an operator, I want an ignored-duplicate count, so that I can see retries without retaining their contents.
17. As an operator, I want duplicate retries to leave the latest new-evidence time unchanged, so that replay traffic cannot masquerade as fresh collection.
18. As an operator, I want ingestion summaries to survive app and database restarts, so that restarting does not erase operational context.
19. As an operator, I want backups written to a directory I configure, so that the host can choose the underlying storage independently of the app.
20. As an operator, I want daily scheduled backups, so that recovery does not depend on remembering manual backups.
21. As an operator, I want an explicit backup before an upgrade, so that I retain a recovery point before changing the running app.
22. As an operator, I want seven daily backups retained, so that backup storage has a simple bounded retention policy.
23. As an operator, I want the latest pre-upgrade backup retained until verification, so that ordinary retention does not remove that recovery point prematurely.
24. As an operator, I want backups to cover the complete application database, so that restoration recovers definitions, aggregates, duplicate protection, and application state together.
25. As an operator, I want a tested restore into an empty deployment, so that a backup is demonstrably usable.
26. As an operator, I want the latest successful backup time visible, so that I can assess recoverability.
27. As an operator, I want a failed backup reported without losing the last successful backup time, so that failure does not look like success or erase useful status.
28. As an operator, I want a backup flagged overdue after 26 hours, so that a stopped schedule does not silently go unnoticed.
29. As an operator, I want a clear initial backup state, so that a fresh deployment does not imply protection it has not established.
30. As an operator, I want synthetic end-to-end verification of deployment, replay, restart, and recovery, so that I can assess readiness without recording household activity.
31. As an operator, I want existing definition deletion and demo workflows to remain functional, so that the storage correction does not break the prototype's existing capabilities.

## Implementation Decisions

- Support Docker Compose on one always-on host on a trusted private LAN. Preserve explicit bind-address configuration and database isolation. No public endpoint, application accounts, or API tokens are part of this trial; access restriction belongs to the host firewall.
- Retain the existing division of responsibility: analytics receives classified aggregate increments; external systems determine acceptability, conditions, eligibility, and user-initiated transitions. No Home Assistant or Node-RED collection flows are built in this work.
- Keep the existing nonce interface through the Idempotency-Key header and control scope. First acceptance commits evidence and the nonce atomically. Reusing an accepted nonce does not compare counters or fingerprints and does not add evidence. Document the successful replay behavior and remove the changed-payload conflict contract.
- Normal request parsing and validation remain applicable. The nonce rule does not introduce a bypass for malformed requests, missing controls, or definitions that have been deleted. A failed first submission must not consume its nonce.
- Persist only the nonce and identifiers necessary for its deduplication and deletion scope. Do not persist per-submission counters, payload copies, payload fingerprints, or submission timestamps. Existing accumulated evidence remains the analytical record.
- Preserve explicit deletion's matching-nonce removal, unrelated nonce protection, and permanently reserved definition identifiers. Keep ordinary deletion and seed ownership protections.
- Adapt seed verification to the reduced nonce representation and observable aggregate state. Do not retain submitted counters or fingerprints merely to preserve the old verification implementation. Deterministic synthetic demo definitions remain permitted; they are not household event histories.
- Persist a fixed-size ingestion summary per control: latest committed receipt of new evidence, accepted-new-submission count, and ignored-duplicate count. New acceptance updates evidence, nonce, and summary consistently; a valid duplicate increments only the duplicate summary count. Failed submissions do not appear as accepted new evidence.
- Receipt time describes service acceptance, not the time of a household action. Display an initial state before any new evidence is accepted. Do not add submission timelines, raw logs, or rejected-request histories.
- Disable Uvicorn's default request access logging in the supported deployment. Operational diagnostics must omit submitted payloads and user-action details; keep useful non-payload startup and failure reporting.
- Backups target a configured directory. Disk, partition, NAS, cloud mounting, and removable-media arrangements are entirely host concerns. Do not inspect or enforce storage topology or add storage-provider integrations.
- Back up the complete application database as a consistent recovery artifact. Include definitions, aggregate evidence, nonce protection, persistent summaries, seed ownership, and identifier reservations. Document separately supplied deployment configuration required for restoration without embedding deployment credentials in tracked files.
- Provide daily scheduling and an explicit pre-upgrade backup operation. Retain seven daily backups and the latest pre-upgrade backup until the upgrade is verified. An unsuccessful attempt must not be presented as a usable backup or displace a successful recovery point.
- Show latest successful backup time, current failure state, an overdue warning after 26 hours without success, and "No successful backup yet" for a fresh deployment. Failure must preserve the previous success time. Do not present a failed or unreadable backup destination as healthy.
- Define and document the operator path for backup, restore into an empty deployment, pre-upgrade backup, and upgrade verification. Exact command names, schedule implementation, and status transport are implementation choices.
- Verify the current container image, schema initialization, health checks, persistent-volume lifecycle, and application/database restarts together. Include restoration and subsequent successful aggregate submission and replay in the recovery check.
- Correct outdated documentation about reporting, deletion, nonce behavior, and deployment. Provide a minimal aggregate submission example and explain responses and retry rules without expanding into collector implementation.
- This is an unused prototype. Existing development data does not need preservation. No legacy-schema migration, old-backup remediation, or backward compatibility for the rejected payload-retention design is required. Future real-data upgrades still use the agreed pre-upgrade backup procedure.

## Testing Decisions

- The user confirmed three seams: browser/public HTTP with real PostgreSQL; packaged deployment and backup/restore commands; and narrow inspection of persisted artifacts and service output to establish absence of prohibited retention and logs.
- Good tests exercise externally observable behavior with synthetic inputs and independently known expected aggregates. Do not mirror internal helpers or mock persistence. Artifact inspection is a deliberate exception because successful HTTP responses cannot prove that payloads were not retained.
- Browser and HTTP tests cover per-control status, initial states, new acceptance, replay counts, changed-content nonce reuse, failures, control isolation, and persistence across restart. A changed-content replay must leave aggregate evidence and latest new-evidence receipt unchanged.
- Verify atomicity and concurrent duplicate handling through the public API. Preserve deletion scope, reservation behavior, and unrelated nonce protection. Verify synthetic seed creation, verification, cleanup, and reseeding remain usable.
- Packaged tests build the image and exercise a disposable Compose deployment with database health, schema initialization, LAN binding configuration, aggregate submission, report display, and full app/database restart. Do not treat only recreating an application object as the packaged restart check.
- Backup tests exercise actual commands against a temporary configured directory, including daily scheduling behavior, pre-upgrade preservation, seven-backup retention, failures, and restoration into a separate empty deployment. No NAS or different physical disk is required by the test.
- Verify restored definitions, aggregate exports, nonce replay behavior, summaries, seed ownership, and reservations. Exercise continued collection after restoration.
- Backup-status tests cover no prior success, success, failure after success, and the 26-hour overdue boundary. Exercise scheduling and time boundaries with controlled test conditions rather than waiting a day.
- Inspect persisted schema/data and generated backup artifacts for absence of per-submission counters, payload copies, fingerprints, and timestamps. Aggregate evidence counters and summary receipt time remain explicitly allowed.
- Inspect service output after representative successful and rejected synthetic requests to verify disabled access logging and absence of submitted payloads. Do not introduce raw request capture as a diagnostic feature to perform these tests.
- Existing prior art includes Playwright configuration/report tests, HTTP definition/evidence/deletion tests with isolated PostgreSQL databases, seed cleanup tests, disposable Compose verification, and full-process restart verification. Extend these setups rather than adding a parallel test framework.
- No implementation tests have been run for this specification task. The tests above are planned acceptance verification.

## Out of Scope

- Individual user-action logging, raw device-state storage, submission payload histories, payload fingerprints, request timelines, or diagnostic replay journals.
- Building Home Assistant or Node-RED collection flows, classifiers, durable client queues, or automation models.
- Public hosting, application account management, API tokens, and internet-facing deployment.
- Storage-provider integrations, NAS configuration, cloud credentials, mounting filesystems, or enforcing separate backup media.
- UI polish, new analytical features, changed ranking calculations, and extra ingestion metrics beyond the agreed summaries.
- Preserving disposable development data, supporting old payload-backed schemas, or remediating historical backups.
- Implementing this design as part of the specification-writing task.

## Further Notes

The user confirmed the consolidated design and subsequently approved the testing seams. This spec replaces the interview draft; readiness means the design is ready for implementation planning, not that implementation has begun.

The nonce-only decision deliberately replaces the current changed-payload conflict behavior. It also requires reconciling seed verification's reliance on saved submissions under [ADR 0006](../../docs/adr/0006-register-seed-ownership-for-safe-cleanup.md). Preserve ownership safety and aggregate verification while removing reliance on stored submission contents; do not silently weaken cleanup protections. Definition identity reservations remain governed by [ADR 0007](../../docs/adr/0007-reserve-deleted-definition-identifiers.md).

Ingestion summaries establish receipt health only; they do not establish correctness of external measurement. Backup artifacts contain the same permitted application state as the live database. Host storage reliability and access policy remain operator responsibilities.

## Comments

- 2026-12-02: Confirmed private Compose deployment, firewall protection, backup/recovery, and per-control ingestion summaries.
- 2026-12-02: User clarified nonce-only deduplication and rejected retained submission counters and fingerprints. Default per-request logging must be disabled.
- 2026-12-02: User clarified that the prototype has no legacy data to preserve. Backups use only a configured directory; storage placement is entirely a host concern.
- 2026-12-02: Consolidated design and testing seams confirmed. Published the full specification as ready-for-agent. No application code changed.

- 2026-12-03: Implementation authorized via implement-spec and completed on real-data-readiness-integration through 37a1060. All six ticket acceptance checklists are satisfied. Review fixes are in f245f92. Final pytest: 230 passed; full mypy: 52 files passed; packaged backup/schedule checks: 3 passed. Local Standards review: zero findings. Local Spec review: three findings addressed. CodeRabbit completed with three findings, all addressed; no rerun. See review.md for dispositions and limits. Next action: deploy using the documented commands, then activate and verify the timer and enforce the host firewall before real-data collection.

- 2026-12-03: Fresh full-baseline CodeRabbit rerun completed with zero findings at `dafeb350a2bea75dde79b7520d3eda471915c976`, exit code 0. See review.md for command, attempt history, and verification limits. No fixes needed. Prior 230-test and 52-file mypy results were not rerun for this tracker-only handoff. Operator timer and firewall verification remain the next action.
