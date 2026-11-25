# 05: Inspect paired comparison scores and evidence

Status: ready-for-agent
Blocked by: 03: Inspect single-variant scores and evidence; 04: Compare two variants' compact rankings.

**What to build:** Let readers expand paired comparison metrics and inspect excluded evidence without losing alignment or changing the compact comparison's snapshot. The parent is the web reporting specification in this feature directory.

- [ ] Add initially collapsed native Scores and Evidence disclosures below compact comparison, rendered in the original HTML response from the same two-variant snapshot. Opening them makes no evidence request.
- [ ] Use one row per model-condition combination and adjacent columns for each metric's Before/After values, labeled with actual variant identifiers. Do not split variants into separate rows.
- [ ] Scores show paired ranks, stationary acceptability, and observed acceptability. Place signed Change (pp), defined as After minus Before stationary acceptability, beside the stationary pair.
- [ ] Evidence shows paired acceptable/unacceptable holding milliseconds and both directional user-initiated transition counts. Preserve six-decimal percentage presentation and exact integers beyond browser safe-integer precision.
- [ ] Keep excluded combinations separate and identifiable, retaining all available evidence/scores and using N/A for unavailable values. Do not fabricate comparison ranks or changes for excluded combinations, including when the common population is empty.
- [ ] Each numeric comparison detail rank matches the compact comparison's rank and color for the same combination and variant. Unavailable ranks remain neutral; scores, counters, changes, and movement acquire no new semantic colors.
- [ ] Keep warnings and all exclusion/unrankability reasons visible outside disclosures, associated with model, condition, and variant.
- [ ] Preserve adjacent variant pairs and the stationary pair/change association at narrow widths using scrollable bordered tables. Retain complete identifiers and values, clear spacing, practical sticky identities, and keyboard access.
- [ ] Browser tests verify positive/negative/zero percentage-point changes, paired headers, exact values, N/A versus zero, exclusion evidence, identity-specific compact/detail color agreement, and unchanged snapshot when opening details after evidence updates.
- [ ] Visually inspect desktop/narrow comparison details, update usage/manual verification instructions, and run relevant CLI/service regressions and type checks.
- [ ] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Both blockers are required: this ticket extends single-variant disclosure behavior and the compact comparison's population/snapshot contract.
