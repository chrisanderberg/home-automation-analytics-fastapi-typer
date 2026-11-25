# Web reporting parity handoff

Prepared 2026-11-24. This is context for a new design/implementation thread, not an approved web specification or implementation ticket.

## User objective

The FastAPI web application currently manages definitions and aggregates evidence; the Typer CLI calculates and presents reports. The user now wants equivalent reporting views in the web application, preserving the reporting behavior, layout decisions, and color semantics developed for the CLI. Keep the existing CLI functional and usable offline. Web-specific interaction and architecture decisions have not been settled.

## Repository baseline and sources

Both applications share this Git repository and Python package. The completed CLI work is on branch `report-formatting`, at `2f320a449c3a20dee88a4200ddb11228825a6a67` when this handoff was written. Do not assume main contains these changes; verify ancestry before beginning in another checkout.

Read AGENTS.md and its referenced guidance first. Before reading specs/tickets, read `docs/agents/issue-tracker.md`; before domain exploration, read `docs/agents/domain.md`, `GLOSSARY.md`, and the ADRs.

The reporting requirements evolved in this order; later presentation decisions supersede earlier ones:

1. `.scratch/model-performance/spec.md`: domain, evidence contract, score calculations, exact ranking, fair comparison.
2. `.scratch/terminal-visualizations/spec.md`: compact grid and comparison list; simpler commands; removal of calculated CSV output.
3. `.scratch/detail-tables/spec.md`: optional score/evidence tables, paired variant columns, diagnostics, narrow-layout grouping.
4. `.scratch/report-formatting/spec.md`: consistent boxed tables, spacing, and the final tied-group midpoint color rule.

Each feature directory contains implementation tickets and review evidence. `docs/manual-testing.md`, `README.md`, and `docs/operations.md` describe current usage.

## Architecture today

- `src/analytics/app.py`: FastAPI factory, definition routes, evidence ingestion and CSV export. Uvicorn runs it; PostgreSQL persists data. Related service modules are definitions, maintenance, and evidence.
- `src/analytics/reporting.py`: Typer entry point, CSV parsing, exact calculations, ranking, and shared-population comparison.
- `view_rendering.py`, `view_details.py`, and `comparison_rendering.py`: presentation.
- `detail_metrics.py`: shared metric labels and unavailable-value convention.
- `rank_colors.py`: shared tied-group midpoint colors.
- `pyproject.toml`: `haa-report` entry point, default Typer/Rich dependencies, optional service dependencies.

Existing commands are `haa-report view INPUT VARIANT` and `haa-report compare INPUT BEFORE AFTER`, with optional `--details`. Old rank/options-based command forms and calculated report CSV output were intentionally removed. CSV still exists as the evidence export/input contract. The CLI needs no running server, database, or network.

ADR 0004 currently assigns calculations/presentation to the CLI and persistence/export to the service. The original spec excluded browser UI and server-side ranking. The user's new objective deliberately extends that scope. Address these decisions explicitly during web design rather than silently treating the old exclusions as either a permanent prohibition or already rewritten architecture. Reusing a shared pure calculation layer may be appropriate; its extraction and web interface are not yet approved design decisions. Avoid duplicated formulas that can diverge between CLI and web.

## Domain and analytical behavior to preserve

- A control is an independent comparison domain. Models, conditions, and evaluation variants belong directly to a control. Never compare across controls.
- Use **condition**, not context. The ranking unit is a **model-condition combination**, not a model alone.
- Conditions can overlap. Evidence is cumulative with no historical time-window selection. Materially changed model behavior or measurement definition uses a new identity.
- External control systems determine acceptability and observation eligibility. The service stores acceptable/unacceptable holding milliseconds and directional user-initiated transition counts. Do not reinterpret automated changes as counted user transitions.
- Let A and U be acceptable/unacceptable durations, AU acceptable-to-unacceptable transitions, and UA the reverse. Stationary acceptability is UA×A / (AU×U + UA×A). Observed acceptability is A/(A+U) when total duration is positive. They are different metrics; rank by stationary acceptability.
- A row is unrankable if A=0, U=0, or both transition counts are zero. Preserve all applicable reasons and available evidence.
- With both durations positive, one-direction-only transition evidence remains rankable at 0% or 100%, with a warning. No artificial smoothing.
- Use exact ratios for ordering and ties. Equal scores share competition ranks such as 1,1,3. Deterministic ties use model then condition identifiers. Rounding to the same displayed percentage must not create a tie.
- Existing percentages use six decimal places; counters retain exact integers. Large counters must not silently lose precision in browser transport or display.
- Unknown/empty data, missing observations, observed-but-unrankable evidence, and an empty comparison population require clear, distinct handling.
- No automatic convergence verdict, confidence estimate, or absolute-quality threshold is implied by the reports.

## The two reporting views

### One variant

Show a grid with models as rows and conditions as columns. Cells contain the combination's global rank across the entire selected variant, not a rank calculated separately per condition.

The grid uses identifiers represented in the selected variant's evidence. The CLI cannot know registered definitions with no exported evidence. Whether a web view additionally displays registered-but-unobserved definitions is a web design question, not existing parity behavior.

An absent combination is an em dash; observed but unrankable evidence is a question mark. One-direction-only evidence keeps its rank and warning marker. Explain the markers and attach diagnostic reasons to the relevant combination.

### Two variants

Compare only combinations rankable in both variants. Recompute both sets of ranks over that common population. Label this shared-population rule; standalone and comparison ranks may legitimately differ.

The compact comparison is one table with model, condition, BEFORE rank, AFTER rank, and movement. Sort by AFTER rank, best first, with deterministic model/condition ties. BEFORE/AFTER means input direction, not necessarily chronology.

Movement is ↑ places gained, ↓ places lost, or = unchanged, derived from competition ranks. For example, rank 3 to 1 means ↑2. List excluded combinations separately with the affected variant and reasons. An empty common population is not evidence of agreement.

Worked population example: variant A has Z/X/Y at 90/80/60%, and B has X/Y at 80/60%. Standalone A ranks Z/X/Y as 1/2/3. Comparison ranks X/Y as 1/2 on both sides, with zero movement, and excludes Z because it is absent from B.

## Details and table presentation

The compact visualization comes first. Optional details add two logical tables:

- Scores: rank, stationary acceptability, observed acceptability.
- Evidence: both holding durations in milliseconds and both directional user-initiated transition counts.

For comparisons, each model-condition combination occupies ONE row. Each metric has adjacent columns for the two variants, labeled with actual variant identifiers. Do not switch to separate BEFORE and AFTER rows. Put signed stationary Change (pp) beside the stationary pair; it means AFTER minus BEFORE in percentage points.

Keep excluded combinations identifiable and separate while preserving their available evidence/scores. They do not acquire fabricated comparison ranks or changes. `N/A` means unavailable, never measured zero. Attach warnings and all exclusion/unrankability reasons to model, condition, and variant below the tables.

The user specifically rejected plain pipe-separated output and crowded sections. All tables now use complete outer borders, bold headers, vertical column dividers, and horizontal row dividers. Distinct whitespace separates tables, legends, diagnostics, populations, and the transition to details. Keep headings attached to their tables.

Preserve these readability goals in the web design without copying terminal box-drawing characters literally. In the CLI, wide tables split between metric groups and repeat identifying columns; paired variant values stay together, as do stationary scores and their change. Complete long Unicode identifiers and exact numbers take priority over silent truncation. Responsive web behavior needs design, but must retain these associations and information.

## Final color rule: tied-group midpoint

This rule was explicitly drawn and confirmed by the user. It replaces all earlier highest-rank, per-variant-extrema, and rank-number-only scale proposals.

Use a gradient with green at 0, yellow at 0.5, and red at 1. Each eligible combination occupies an equal-sized slot from best to worst. A tied group spans all its members' slots and receives the color at the midpoint of that span.

For population N, competition rank r, and group size k, normalized position is (r−1+k/2)/N.

Confirmed examples for N=4:

| Ranks | Sample positions from green end |
| --- | --- |
| 1,2,3,4 | 12.5%,37.5%,62.5%,87.5% |
| 1,1,3,3 | rank 1:25%; rank 3:75% |
| 1,1,1,4 | rank 1:37.5%; rank 4:87.5% |
| 1,2,2,2 | rank 1:12.5%; rank 2:62.5% |
| All tied | 50%, yellow |

A singleton is also yellow. The best/worst finite group need not be exactly endpoint green/red. Yellow means middle population position, NOT average score or absolute quality.

For standalone view, use all rankable combinations in that variant. For comparison, use the common rankable population, but compute each variant's tie groups independently. The same displayed rank can have different colors between variants if tied-group sizes differ.

Color EVERY numeric rank, including compact and detail tables. Repeated rank occurrences for the same combination and variant within a report must match. Splitting a table must not change its colors. Missing/unrankable/excluded ranks stay neutral; valid one-direction-only ranks are colored. Scores, counters, changes, and movement indicators do not inherit new semantic color rules. Text and indicators must remain understandable without color.

## Validation evidence and lessons

Current integrated CLI baseline: 138 tests passed against isolated real PostgreSQL, strict mypy passed, disposable Docker workflow passed including offline reports and restart persistence. Standards and Spec review findings were fixed. CodeRabbit completed with zero findings at the pre-fix integration head; later local-review fixes were tested locally. Exact scopes are recorded in `.scratch/report-formatting/reviews/integration.md`.

Do not mistake this for user manual acceptance of all current output or proof of future web behavior.

Existing approved seams are public CLI input/output and HTTP requests backed by real PostgreSQL, with a narrow direct SQL ownership-constraint exception. Browser interaction/rendering verification for the new feature should be agreed during its design.

Important regressions already encountered:

- Color tests that compare only an unordered collection of colors can miss colors assigned to the wrong variant. Assert model/condition/variant and compact/detail associations.
- Narrow tables can silently drop wide Unicode characters or movement values. Test complete rendered identifiers and values at realistic and extreme widths.
- Plain formatting differs from actual colored terminal behavior. Visual inspection and real public-interface tests both matter.
- The manual guide must change alongside implementation, including markers and expected output.
- Use disposable databases/projects for validation. Never clear the user's persistent local development data.

## Workflow expectations for the new thread

Use the user's installed main flow explicitly: grill-with-docs for open design decisions, then to-spec, to-tickets with approval, and implement or implement-spec. Do not jump from interview answers straight into an unsolicited spec or implementation.

Keep scope to equivalent web reporting. Do not assume a real-home integration, deployment redesign, new analytics, or unrelated next feature. Reconcile ticket checkboxes and completion notes, run the required reviews, distinguish an actual CodeRabbit run from configuration/local review, and commit completed implementation handoffs. Tracked files must use generic examples and repository-relative paths, with no personal terminal identities or real credentials.

Open web choices include navigation/control and variant selection, where calculations execute and how they are shared, report data endpoints, detail disclosure, responsive layout, and browser test coverage. These need design with the user; this handoff deliberately does not choose them.
