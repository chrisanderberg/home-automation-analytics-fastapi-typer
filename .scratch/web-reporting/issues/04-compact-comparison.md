# 04: Compare two variants' compact rankings

Status: ready-for-agent
Blocked by: 02: Browse a single variant's compact report.

**What to build:** Let readers choose Before and After evaluation variants within one control and inspect fair shared-population rankings, movement, and exclusions. The parent is the web reporting specification in this feature directory.

- [x] Add Compare variants alongside One variant, with explicit Before and After selections encoded in bookmarkable GET URLs. Explain that input direction is not necessarily chronology. Preserve selections on refresh and reject unknown or cross-control selections clearly.
- [x] Read both variants and resolve selections within one consistent database snapshot per report request; do not combine independently read variant snapshots.
- [x] Include only combinations rankable in both variants and recompute both sets of competition ranks over that common population. Explain why comparison ranks can differ from standalone ranks.
- [x] Render one compact row per combination with Model, Condition, Before rank, After rank, and Movement, sorted by After rank and then model/condition identifiers.
- [x] Derive movement from competition ranks: rank 3 to 1 is ↑2, losses use ↓, and unchanged uses =. Do not imply that movement is percentage-point score change.
- [x] Compute tied-group midpoint colors separately for each variant over the common population. Associate each numeric rank's color with the correct combination and variant; do not add semantic colors to movement.
- [x] List excluded combinations separately with affected variants and all applicable missing/unrankability reasons, and preserve valid boundary-score warnings. Do not fabricate comparison ranks. Distinguish registered empty variants and an empty common population from agreement.
- [x] Verify the independent example where standalone A has Z/X/Y at 90/80/60% and B has X/Y at 80/60%: comparison X/Y ranks are 1/2 on both sides with zero movement, and Z is excluded for absence from B.
- [x] Browser tests cover selections, refresh, control isolation, common-population recomputation, deterministic ordering, exact ties, movement, exclusions, empty/error states, and variant-specific color associations, including equal displayed ranks with different tie-group sizes.
- [x] Preserve complete values and identifier associations with the established responsive bordered-table presentation. Verify keyboard use, inspect desktop/narrow layouts, update usage/manual instructions, and run relevant CLI/service regressions and type checks.
- [x] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Ticket 03 is not a prerequisite. This slice delivers compact comparison with visible diagnostics; paired score/evidence disclosure tables are delivered by ticket 05.


### Completion note, 2026-11-25

Implementation: `06072b3`. Integrated standalone disclosure ticket 03 from
`61ee92f` in merge `4210d7e`; preserved its template, browser coverage, and docs.
Compact comparison uses a separate template and the shared pure comparison and
rank-color calculations. Selection resolution and both evidence populations use
one repeatable-read, read-only transaction and one evidence query.

TDD evidence: the independent X/Y/Z browser test failed before implementation;
the missing-control partial-selection test failed before its validation fix.
Browser coverage includes common ranks, exact ties, direction and movement,
variant-specific tie colors, keyboard selectors/scrolling, refresh, exclusions,
all applicable reasons, boundary warnings, singleton colors, empty populations,
and control isolation. Desktop and 375px screenshots were inspected; selectors
were grouped to keep their labels attached on narrow screens.

Checks: initial full suite passed 142 tests; expanded comparison browser suite
passed 5 tests. Strict `uv run mypy src tests` passed. Combined integration
verification is recorded below. Tests used a disposable PostgreSQL cluster and
per-test databases; existing user databases were not changed.

Local review against `abc94c1`, then integrated `61ee92f`: Standards, zero
outstanding findings; Spec, zero outstanding implementation findings.
The review caught and removed stale README scope text during integration.
CodeRabbit was not run, as requested. No PR or hosting action was performed.

Verification limitation: snapshot isolation was checked by transaction review
and browser refresh behavior; no deterministic concurrent-write interleaving
test was added. Paired comparison details remain ticket 05's scope.
Next action: integrate this branch and continue ticket 05.

Combined verification after integration: full suite 144 passed, one existing
Starlette/httpx deprecation warning; combined browser suite 6 passed; strict
mypy passed for all 25 source files. Full committed scope and merge resolution
were inspected, with no whitespace errors.
