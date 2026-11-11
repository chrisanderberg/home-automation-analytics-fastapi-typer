# 04: Rank model-condition combinations from CSV

**What to build:** Provide an independently usable Typer CLI that reads one control’s saved evidence CSV and produces explainable rankings for one selected variant in terminal or report-CSV form, without a service connection.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [x] Provide haa-report rank INPUT --variant VARIANT --format terminal|csv, with terminal as the default and output written to stdout. Send errors to stderr with a nonzero exit status. Include the minimal independent package/test setup this runnable CLI requires.
- [x] Consume exactly the shared seven-column evidence contract: model, condition, variant, acceptable_holding_ms, unacceptable_holding_ms, acceptable_to_unacceptable_transitions, unacceptable_to_acceptable_transitions. Dimension fields contain nonempty identifiers; counters are nonnegative integers through 9223372036854775807.
- [x] Reject malformed headers/rows, duplicate model-condition-variant rows, negative or fractional counters, and an unavailable requested variant in a nonempty file. Do not discard invalid rows or silently combine them. A header-only file is a successful no-observations result, not an unknown-variant error.
- [x] Calculate observed acceptability as A/(A+U) when duration exists. A row is unranked if either holding duration is zero or both user-transition counts are zero, with all applicable reasons visible.
- [x] For rankable rows, calculate stationary acceptability as (UA*A)/(AU*U+UA*A). Use exact integer ratios for ordering and equality, with intermediate arithmetic that does not overflow; round only presentation. Do not add smoothing or invented transitions.
- [x] Keep 0% and 100% one-direction-only estimates ranked and identify their limited evidence explicitly. Include underlying counters, observed percentage, and stationary percentage rather than replacing the score with occupancy.
- [x] Use descending scores, competition ranks, and model/condition identifier ordering within ties. Put unranked rows after ranked rows in identifier order. CSV row order and display rounding must not affect results.
- [x] Report CSV columns are model, condition, variant, rank, stationary_acceptability_pct, observed_acceptability_pct, the four evidence-counter columns, status, and reasons. Status is ranked, one_direction_only, or unranked. Use empty cells for unavailable values, semicolon-separated reasons, and six decimal places for available percentages. Terminal output presents the same information readably.
- [x] Cover the hand-calculated 50%-versus-75% stationary example, missing exposure, absent transitions, both one-direction-only cases, and 1/1/3 ties from the spec through CLI input/output tests. Add distinct scores that round to the same display percentage and shuffled input rows.
- [x] Run without PostgreSQL, network access, or a running service. Tests assert analytical fields and explanations rather than brittle terminal whitespace. Historical reporting calculations are reference material; no server-side dependency is introduced.

## Comments

### 2026-10-28 completed

Implementation commit: acfaa6e. The follow-up handoff commit records the review,
clarifies imported identifier validation, and adds its regression coverage.

All acceptance criteria are implemented. Ten CLI tests and the full 48-test
suite passed; strict typechecking passed. Independent installation without
service dependencies also passed with socket access forbidden.

Local Standards and Spec reviews reported no findings. CodeRabbit completed
with one proposed validation restriction, declined because the ticket specifies
nonempty imported identifiers rather than the API creation grammar. The README
and a regression test now make that distinction explicit. See the
[review record](../reviews/04-coderabbit.md) for commands and disposition.

Historical reference code was unavailable; analytical expectations use the
current spec's independent worked examples. No implementation blocker remains.
Next task: ticket 05, Compare evaluation variants.
