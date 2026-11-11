# 05: Compare evaluation variants

**What to build:** Compare two selected variants from one control’s saved evidence CSV, reranking over their common eligible population and explaining why other combinations are excluded.

**Blocked by:** 04: Rank model-condition combinations from CSV.

**Status:** ready-for-agent

- [x] Provide haa-report compare INPUT --left VARIANT --right VARIANT --format terminal|csv using the same validated evidence input and output/error conventions as ranking. Reject identical selected variants and unavailable variants in a nonempty input.
- [x] Use only model-condition combinations rankable in both variants to compute comparison ranks. Recompute competition ranks separately for each variant over that identical population; leave standalone ranking behavior unchanged.
- [x] Show both stationary percentages and ranks. Define rank_change as right rank minus left rank, and stationary_change_pp as right percentage minus left percentage. Label the latter as percentage points, not relative percent change.
- [x] List every combination in the union of the selected variants. Excluded rows show side-specific absence or unrankability reasons. Keep comparison ranks and changes unavailable for excluded rows; retain available percentages and evidence for inspection.
- [x] Report CSV columns are model, condition, left_variant, right_variant; then left_ and right_-prefixed rank, stationary_acceptability_pct, observed_acceptability_pct, each of the four evidence counters, status, and reasons; then rank_change, stationary_change_pp, comparison_status, and exclusion_reasons. Comparison status is compared or excluded. Missing sides use status absent and unavailable fields are empty. Use the ranking report’s percentage formatting.
- [x] Present compared rows first in deterministic left-rank/model/condition order, then excluded rows in identifier order. Terminal and CSV formats communicate the same results and explicitly identify ranks as shared-population ranks.
- [x] Verify the spec’s Z/X/Y versus X/Y example: standalone left ranks 1/2/3, but shared comparison ranks X/Y as 1/2 on both sides with zero differences, and excludes Z as absent on the right.
- [x] Cover missing evidence, zero exposure, no transitions, one-direction-only eligible rows, ties, and no common rankable combinations. Empty comparison is an explained result, never an assertion of convergence.
- [x] Produce no automatic convergence verdict or material-change threshold. Preserve the distinction between comparing rankings across acceptability criteria and comparing both rankings and percentages across observation strategies.

## Comments

### 2026-10-28 completed

Implementation commit: d17cdb3. All acceptance criteria are implemented.

Eight comparison CLI tests and the full 56-test suite passed. Strict
typechecking passed. The CLI test also runs with socket access blocked.

Local Standards and Spec reviews each reported zero findings. CodeRabbit
completed against f7bfe24 through d17cdb3 with zero findings. See the
[review record](../reviews/05-coderabbit.md) for the command and verification.

No implementation blocker remains. Next task: ticket 06, Run the complete
private workflow.
