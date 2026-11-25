# 04: Compare two variants' compact rankings

Status: ready-for-agent
Blocked by: 02: Browse a single variant's compact report.

**What to build:** Let readers choose Before and After evaluation variants within one control and inspect fair shared-population rankings, movement, and exclusions. The parent is the web reporting specification in this feature directory.

- [ ] Add Compare variants alongside One variant, with explicit Before and After selections encoded in bookmarkable GET URLs. Explain that input direction is not necessarily chronology. Preserve selections on refresh and reject unknown or cross-control selections clearly.
- [ ] Read both variants and resolve selections within one consistent database snapshot per report request; do not combine independently read variant snapshots.
- [ ] Include only combinations rankable in both variants and recompute both sets of competition ranks over that common population. Explain why comparison ranks can differ from standalone ranks.
- [ ] Render one compact row per combination with Model, Condition, Before rank, After rank, and Movement, sorted by After rank and then model/condition identifiers.
- [ ] Derive movement from competition ranks: rank 3 to 1 is ↑2, losses use ↓, and unchanged uses =. Do not imply that movement is percentage-point score change.
- [ ] Compute tied-group midpoint colors separately for each variant over the common population. Associate each numeric rank's color with the correct combination and variant; do not add semantic colors to movement.
- [ ] List excluded combinations separately with affected variants and all applicable missing/unrankability reasons, and preserve valid boundary-score warnings. Do not fabricate comparison ranks. Distinguish registered empty variants and an empty common population from agreement.
- [ ] Verify the independent example where standalone A has Z/X/Y at 90/80/60% and B has X/Y at 80/60%: comparison X/Y ranks are 1/2 on both sides with zero movement, and Z is excluded for absence from B.
- [ ] Browser tests cover selections, refresh, control isolation, common-population recomputation, deterministic ordering, exact ties, movement, exclusions, empty/error states, and variant-specific color associations, including equal displayed ranks with different tie-group sizes.
- [ ] Preserve complete values and identifier associations with the established responsive bordered-table presentation. Verify keyboard use, inspect desktop/narrow layouts, update usage/manual instructions, and run relevant CLI/service regressions and type checks.
- [ ] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Ticket 03 is not a prerequisite. This slice delivers compact comparison with visible diagnostics; paired score/evidence disclosure tables are delivered by ticket 05.
