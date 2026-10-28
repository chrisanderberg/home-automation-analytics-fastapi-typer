# Agreed reporting expectations

The user confirmed this shared understanding on 2026-10-28. These notes preserve the clarification record; [the tracked specification](../.scratch/model-performance/spec.md) consolidates it into the specification and acceptance examples.

- Rankings are the ultimate comparison of model-condition performance within a control and evaluation variant.
- When variants change the acceptability criteria, stationary percentages may differ; ranking convergence is the expected validation signal.
- When variants differ only in active-only versus active-and-inactive observation, both rankings and stationary percentages are expected to converge. Recording inactive models is expected to accelerate convergence.
- These convergence expectations are hypotheses to evaluate, not outcomes the implementation must force.
- The service persists submitted aggregate evidence and exports it as CSV. The reporting CLI consumes CSV, calculates scores and rankings, and presents a report.
- The CLI must be able to process exported CSV independently of the running service. Downloading CSV separately or letting the CLI fetch it directly are both acceptable workflows; direct fetching is optional.
- Controls, models, conditions, and evaluation variants are managed through the API initially. A browser interface is deferred.
- Reports show ranking, stationary acceptability, observed acceptability, and the underlying evidence.
- A combination is unranked if either state has no observed holding duration or neither direction has a user-initiated transition. Reports explain this rather than substituting observed acceptability as the score.
- With positive holding duration in both states and transitions observed in only one direction, the combination remains ranked with the resulting 0% or 100% stationary score. Reports identify one-direction-only evidence and show the counts; no artificial transitions or smoothing are added.
- Exactly equal calculated scores share competition ranks, such as 1, 1, 3. Ordering within ties is deterministic; display rounding does not create a tie.
- Deletion of a control, model, condition, or variant is rejected when it has associated evidence. Names and descriptions remain editable, and unused definitions can be deleted.
- A submission adds aggregate counter increments atomically. Identical retries with the same idempotency key do not add evidence again; reusing the key with different data is rejected.
- The control system owns before/after classification, using the model proposal and eligibility immediately before the user action. The analytics service does not perform this classification.
- No periodic report capture, historical snapshot system, or convergence-over-time feature has been agreed.

The glossary defines the agreed terminology. The ADRs record scope and evidence decisions; prototype defaults remain subject to confirmation.

## CSV export boundary

Each control has its own data export endpoint. An export contains evidence only for that control; comparisons across controls are outside the product's meaning.

The CSV has exactly these seven columns:

1. model
2. condition
3. variant
4. acceptable holding time
5. unacceptable holding time
6. acceptable to unacceptable transitions
7. unacceptable to acceptable transitions

Rows represent observed model-condition-variant combinations. Rankings compare model-condition combinations within one variant; variant comparisons are a separate reporting concern. No control column or additional display-name columns are included.

- Model, condition, and variant values are stable, human-readable identifiers, not editable display names.
- Holding durations use integer milliseconds in ingestion and CSV exports. Transition counts are integers. Reports may format durations in more readable units.
- Exports include only combinations with submitted evidence, not the Cartesian product of registered definitions. A control without evidence returns a header-only CSV.
- The CLI supports comparison of two selected variants, showing shared model-condition combinations side by side with ranks, stationary percentages, and their differences.
- Variant comparisons do not declare an automatic convergence verdict.
- A two-variant comparison recomputes both rankings over the same set of model-condition combinations that are rankable in both variants. It separately lists excluded combinations and the reasons for exclusion. Standalone rankings still include all eligible combinations for their selected variant.

## Delivery and operation

- The CLI presents readable terminal tables by default and can write calculated reports as CSV, for both standalone rankings and variant comparisons.
- Calculated report CSVs are distinct from the service's seven-column evidence exports.
- Charts, HTML reports, and a browser interface are outside the initial delivery scope.
- The initial deployment targets the user's own machine or trusted home network, using FastAPI and PostgreSQL through Docker Compose. Application accounts and internet-facing access are outside this scope.

## Next phase

The next step is to review the working specification and then create vertical-slice implementation tickets. Exact route names, header spellings, validation responses, idempotency-key scope, and other mechanical contract details are identified as drafting choices in that specification; they were not approved merely by appearing in a previous prototype.

Reuse the existing model-evaluation project as a reference for domain relationships, transactional ingestion, database ownership constraints, and small analytical examples. Its server-side reporting, cascading evidence deletion, and comparison policies must not override the decisions captured here. No application implementation has been authorized in this clarification session.
