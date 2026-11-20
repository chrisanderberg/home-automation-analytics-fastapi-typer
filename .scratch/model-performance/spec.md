# Model performance analytics

Status: ready-for-agent

The [terminal visualizations spec](../terminal-visualizations/spec.md) supersedes this document's CLI command syntax and report presentation requirements, including calculated report CSV output. Its compact terminal views preserve the analytical rules below.

## Problem Statement

A home-automation operator needs to compare model-condition performance using evidence of user preferences. Observed acceptable holding time alone does not capture user-correction dynamics, and earlier schedule-focused iterations introduced clocks, quarterly partitions, and operational work that do not serve the current comparison task. The operator also needs to inspect whether rankings remain similar across measurement definitions and observation strategies without mixing evidence from different controls.

## Solution

Provide a private FastAPI/PostgreSQL service for user-defined controls, their evaluation definitions, and cumulative binary aggregate evidence. Export one control's evidence as a seven-column CSV. A separate Typer CLI calculates stationary acceptability, produces explainable rankings, and compares selected variants using a shared eligible population. Saved CSV files remain usable without the service.

## User Stories

1. As a control-system integrator, I want to define multiple controls, so that each control has independent evidence and comparisons.
2. As a control-system integrator, I want to define models belonging to a control, so that I can evaluate alternative automation strategies.
3. As a control-system integrator, I want to define overlapping conditions independently of models, so that I can evaluate models in applicable contexts.
4. As a control-system integrator, I want to define evaluation variants for a control, so that I can keep measurement definitions distinct.
5. As an operator, I want to list and inspect controls and their definitions, so that I can configure submissions using existing identifiers.
6. As an operator, I want to edit names and descriptions without changing identifiers, so that I can improve labels without changing evidence identity.
7. As an operator, I want to delete unused definitions, so that I can remove configuration mistakes.
8. As an operator, I want to have deletion rejected when associated evidence exists, so that I can avoid losing accumulated observations.
9. As a control-system integrator, I want to have cross-control references rejected, so that I can keep independent controls isolated.
10. As a control-system integrator, I want to submit holding milliseconds and directional user-transition increments, so that I can persist externally measured preference evidence.
11. As a control-system integrator, I want to submit evidence for inactive models as well as active models under distinct variants, so that I can compare observation strategies.
12. As a control-system integrator, I want to apply all counters in a submission atomically, so that I can avoid partially recorded evidence.
13. As a control-system integrator, I want to retry identical submissions safely, so that I can recover from network failures without double counting.
14. As a control-system integrator, I want to receive a conflict when reusing a submission key for different data, so that I can detect incorrect retries.
15. As an operator, I want to retain counters and retry protection across restarts, so that I can continue collecting evidence reliably.
16. As a control-system integrator, I want to accumulate concurrent submissions without lost updates, so that I can collect evidence from independent requests.
17. As an operator, I want to export evidence for one selected control, so that I can analyze only meaningful within-control comparisons.
18. As an analyst, I want to receive the agreed seven-column CSV with stable identifiers and exact counters, so that I can use saved evidence without additional lookups.
19. As an analyst, I want to see only combinations with submitted evidence, so that I can distinguish unobserved combinations from insufficient evidence.
20. As an analyst, I want to generate reports from a saved CSV while the service is offline, so that I can inspect evidence independently of deployment.
21. As an analyst, I want to rank model-condition combinations within one variant by stationary acceptability, so that I can compare preference-oriented performance.
22. As an analyst, I want to see observed acceptability separately, so that I can distinguish actual holding-time proportions from inferred scores.
23. As an analyst, I want to see underlying durations and transition counts, so that I can inspect the evidence behind each score.
24. As an analyst, I want to see unranked combinations and explanations, so that I can recognize when a score cannot be estimated.
25. As an analyst, I want to see one-direction-only evidence identified alongside its score, so that I can interpret extreme percentages with their supporting counts.
26. As an analyst, I want to have exactly equal scores share ranks, so that I can avoid arbitrary performance distinctions.
27. As an analyst, I want to receive deterministic rankings independent of CSV row order and display rounding, so that I can reproduce results.
28. As an analyst, I want to compare two variants over combinations rankable in both, so that I can avoid rank changes caused only by different comparison populations.
29. As an analyst, I want to see combinations excluded from a variant comparison and why, so that I can understand the comparison limits.
30. As an analyst, I want to see rank and stationary-percentage differences between variants, so that I can investigate the appropriate convergence hypothesis.
31. As an analyst, I want to receive an explanation when no common rankable combinations exist, so that I can avoid interpreting an empty comparison as agreement.
32. As an analyst, I want to view terminal tables or save calculated reports as CSV, so that I can inspect results directly or analyze them further.
33. As an operator, I want to run the service and PostgreSQL through Docker Compose on a private machine or trusted network, so that I can operate the system without a public deployment.
34. As an operator, I want to use new identities for materially changed models and measurement definitions, so that I can keep cumulative evidence comparable.

## Implementation Decisions

### Architecture and ownership

- FastAPI and PostgreSQL own configuration, aggregate persistence, and CSV export.
- A Typer CLI owns calculations and reports, reading a local CSV file. Direct downloading is optional convenience.
- The external control system owns conditions, acceptability classification, observation eligibility, and measurement. No raw states or event histories are ingested.
- Controls are user-defined. Models, conditions, and evaluation variants belong directly to a control. Conditions may overlap and do not belong to models.
- Cross-control references are rejected by the application and database. No report compares controls.
- Evidence accumulates without time windows. Materially changed models or measurement definitions use new identities.
- Deployment targets a personal machine or trusted home network through Docker Compose. No application accounts or internet-facing access are included.

### B1. Define and maintain independent controls

Provide create, read, list, metadata update, and deletion operations for controls and their models, conditions, and variants. Identifiers are stable and human-readable; names and descriptions can change. Definitions with associated evidence cannot be deleted, including a parent whose descendants have evidence. Unused definitions can be deleted.

### B2. Persist aggregate increments exactly once per submission

Each submission identifies one control, model, condition, and variant and supplies increments to acceptable holding milliseconds, unacceptable holding milliseconds, acceptable-to-unacceptable transition count, and unacceptable-to-acceptable transition count.

Apply supplied counters atomically. Identical retries with the same idempotency key do not add data again. A different submission using that key conflicts. Independent submissions accumulate, including concurrent submissions. Persist both evidence and deduplication state across restarts.

Only the control system can establish that submitted counts represent user actions. The service validates the aggregate contract; it cannot reconstruct or verify event attribution from those counters.

### B3. Export one control's evidence

Each control has its own export endpoint. The CSV has exactly seven columns in this order:

1. model
2. condition
3. variant
4. acceptable holding time
5. unacceptable holding time
6. acceptable to unacceptable transitions
7. unacceptable to acceptable transitions

Dimension values are stable identifiers. Durations are integer milliseconds; counts are integers. Export one row per combination with submitted evidence, across that control's variants. Do not generate unobserved combinations. A known control without evidence returns the header only.

An export must be a consistent database read, not a mixture of partially applied submissions. No control or display-name columns are added. The caller is responsible for preserving which control a saved file belongs to; the file does not encode that identity.

### B4. Rank combinations within a variant

For a row, let `A` and `U` be acceptable and unacceptable holding milliseconds, and `AU` and `UA` the respective directional user-transition counts.

- Observed acceptability is `A / (A + U)` when total duration is positive; otherwise unavailable.
- A row is unranked when `A = 0`, `U = 0`, or both transition counts are zero. Show the reasons and evidence; do not substitute observed acceptability.
- For rankable rows, the directional rates are `AU / A` and `UA / U`.
- Stationary acceptability is `(UA / U) / ((AU / A) + (UA / U))`.
- Rank descending by stationary acceptability. One-direction-only evidence is eligible, producing 0% or 100%, and must be identified in the report.
- Add no artificial transitions or smoothing.
- Equal unrounded scores share competition ranks, such as 1, 1, 3. Order tied rows deterministically by model and condition identifiers. Display rounding does not alter ranking.

Reports include identifiers, rank, stationary percentage, observed percentage, all four evidence counters, and applicable explanations. Unranked rows remain visible.

### B5. Compare two variants fairly

Find the model-condition combinations rankable in both selected variants. Recompute both rankings over that common set. Show both ranks and stationary percentages plus their differences. Separately list combinations excluded because they are absent or unrankable in either variant, with reasons.

Standalone variant rankings retain their full eligible population. Comparison rankings are explicitly labeled as rankings over the shared population. An empty common set produces an explanatory result, not a fabricated comparison.

Different acceptability criteria are expected to yield convergent rankings despite potentially different stationary percentages. Active-only versus active-and-inactive observation, with otherwise identical measurement definitions, is expected to yield convergence in both rankings and percentages. Faster convergence from inactive-model observation is a hypothesis, not a guaranteed result or an acceptance-test assertion.

### B6. Generate reports independently

The CLI reads a single control's CSV and produces terminal tables by default or calculated report CSV output. Support both standalone rankings and two-variant comparisons. The evidence CSV and calculated report CSV are different contracts. Reports from the same file and options produce the same analytical results.

### External measurement contract

These are requirements on the producing control system, not functionality to implement in this service or CLI:

- Holding duration accrues according to current acceptability for each eligible combination, whatever caused the classification.
- Only user actions can contribute transitions. For each eligible model, compare the control's before/after states against the same model proposal captured immediately before the action, using pre-action eligibility.
- Acceptable-to-unacceptable and unacceptable-to-acceptable changes increment their respective counters. Unchanged classification increments neither.
- A model proposal or automated control change can switch which holding counter accrues without incrementing a transition.
- Entering/leaving observation eligibility creates no transition. Never infer a transition across an unobserved gap.

### Technical defaults to finalize in tickets

The following technical defaults carry forward from the draft. They are implementation proposals, not product decisions attributed to the user; resolve and record them in the relevant tickets before implementation:

- Use a control-scoped route such as `GET /controls/{control}/data.csv`; keep configuration and ingestion routes similarly control-scoped.
- Use CSV header spellings `model,condition,variant,acceptable_holding_ms,unacceptable_holding_ms,acceptable_to_unacceptable_transitions,unacceptable_to_acceptable_transitions`.
- Scope idempotency keys to the control; include the dimension identifiers and normalized counters in payload matching. Retain keys with cumulative evidence, without expiry in this version.
- Require four explicit nonnegative integer increments, at least one positive. Durations-only and transitions-only updates are permitted by setting the other increments to zero.
- Validate malformed CSV, duplicate combination rows, negative/noninteger counters, and unavailable requested variants explicitly. Do not silently merge files or discard invalid rows.
- Calculate ties from exact score ratios derived from integer counters, avoiding floating-point artifacts. Round only for presentation.
- Define numeric bounds and overflow rejection in the implementation contract; never wrap or silently truncate counters.
- Exact HTTP status mappings, report CSV schemas, and CLI command syntax will be specified in the relevant implementation tickets.

## Testing Decisions

The user confirmed two primary testing interfaces:

1. The service HTTP API backed by real PostgreSQL. Exercise configuration, submissions, retries, concurrency, deletion protection, consistent CSV exports, and restart persistence through production operations. Assert exact counters and observable results.
2. The CLI's CSV input and terminal/report-CSV output. Exercise calculations, rankings, ties, insufficient evidence, comparisons, parsing, and offline operation with small independently calculated fixtures.

Connect these with a small end-to-end scenario that submits evidence, exports it, and generates a report from the resulting file. One narrow lower-level exception directly tests PostgreSQL ownership constraints, because application-level rejection cannot prove the database enforces the same invariant.

Good tests assert externally visible behavior and remain valid through internal refactoring. Avoid mocks of internal helper calls and duplicated tests for every internal layer. Do not introduce extra interfaces solely for tests. The external control system's classification behavior is a documented input contract, not functionality to implement or test as part of this product.

Prior art includes the model-evaluation prototype's ownership and retry integration tests and small reporting examples; the FastAPI aggregation iteration's exact CSV assertions; and the single-binary iteration's hand-checkable analytics fixtures. These are references, not proof that existing implementations satisfy the new specification.

The following acceptance examples will become executable tests when their slices are implemented.

### A1. Control ownership and isolation: B1, B2, B3

Create `living-room` and `bedroom`, each with its own model, condition, and variant. Submit evidence to the first. Its export contains that evidence; the second export is header-only. A submission referencing a dimension belonging only to the other control fails without changing counters. A direct database write violating ownership is rejected too.

### A2. Atomic accumulation and retries: B2

Submit counters `(900000, 100000, 9, 1)` using key K. An identical retry leaves precisely those totals. Reusing K with changed counters is rejected without mutation. A second key with `(100000, 50000, 1, 2)` produces `(1000000, 150000, 10, 3)`. The same behavior holds after restarting the service. Concurrent distinct submissions produce their exact sum; concurrent identical retries count once.

### A3. Validation leaves no partial evidence: B2

A submission with a negative counter or an unknown dimension fails without changing any counter or consuming its key as a successful submission. Do not reject valid aggregate data merely because directional user-transition counts do not alternate or balance: automated classification changes are deliberately not counted as transitions.

### A4. Export shape: B3

After submitting two combinations for one control, export exactly two data rows and the seven-column header. An additional registered but unobserved combination adds no row. Values retain integer milliseconds and counts exactly. Metadata renaming does not change exported identifiers.

### A5. Stationary ranking differs from observed occupancy: B4

Under the same condition and variant, model X has `(A, U, AU, UA) = (900000, 100000, 9, 1)`. Its observed acceptability is 90%, both rates are 0.00001 per millisecond, and its stationary acceptability is 50%.

Model Y has `(100000, 100000, 1, 3)`. Its observed acceptability is 50% and stationary acceptability is 75%. Y ranks above X. This example guards against sorting by observed occupancy.

### A6. Missing and one-direction-only evidence: B4

- `(1000, 0, 1, 0)` is unranked because unacceptable holding duration is zero.
- `(1000, 1000, 0, 0)` is unranked because no user transitions were observed.
- `(1000, 1000, 0, 2)` scores 100% and is labeled one-direction-only evidence.
- `(1000, 1000, 2, 0)` scores 0% and is labeled one-direction-only evidence.

### A7. Ties: B4

With equal holding durations, transition pairs `(AU, UA)` of `(1, 3)`, `(2, 6)`, and `(1, 1)` produce 75%, 75%, and 50%, ranked 1, 1, 3. Reordering CSV rows changes neither ranks nor deterministic output ordering. Distinct scores that format to the same displayed percentage do not become tied.

### A8. Compare the same population: B5

Variant A has Z at 90%, X at 80%, and Y at 60%. Variant B has X at 80% and Y at 60%, with Z absent. Standalone A ranks Z/X/Y as 1/2/3. The comparison ranks X/Y as 1/2 in both variants, with zero rank and percentage differences, and lists Z as excluded because it is absent from B.

### A9. Preserve evidence during configuration changes: B1

After submitting evidence, changing its model's display name succeeds and leaves counters and exported identifiers intact. Deleting that model, its associated condition or variant, or its control is rejected. Deleting an unused definition succeeds.

### A10. Offline reporting: B6

Save a control's evidence CSV, stop the service, and generate both terminal and CSV reports from the saved file. Results match those produced from the same file while the service was available. A header-only input reports no observations; a comparison without jointly rankable combinations explains why no ranking comparison is available.

## Out of Scope

- Schedule analytics, weekly clocks, KDE, quarter partitioning, and session analytics.
- Raw states, raw event histories, acceptability-rule evaluation, or user-action classification inside this product.
- Historical time-window queries, automatic report snapshots, and automatic convergence verdicts.
- Cross-control comparison or combining multiple controls in an evidence CSV.
- Server-side ranking calculations, browser UI, HTML reports, and charts.
- Application accounts, internet-facing deployment, a BDD framework, and generalized software-factory infrastructure.
- A mandatory direct API connection from the reporting CLI; direct CSV downloading may be added as convenience.

## Further Notes

The confirmed glossary and ADRs govern terminology and scope. The existing model-evaluation prototype is reference material for domain relationships, transactions, ownership constraints, and arithmetic examples. Its server-side reporting, cascading evidence deletion, and full-population variant comparisons must be adapted rather than inherited as requirements.

Convergence expectations are hypotheses to investigate. Tests verify computations and comparisons against known inputs, not that real-world variants necessarily converge.

This status means the specification is ready for decomposition into tickets without another triage pass. Application implementation still awaits user authorization. Keep one authoritative tracked specification; earlier planning documents are supporting context.
