# 04: Complete the scenario catalog

Status: ready-for-agent
Blocked by: 02: Seed and verify the overview safely.

**What to build:** Give users a complete, deterministic catalog for inspecting reporting behavior through both CLI files and the running web app, with explicit offline-only exceptions. Parent: the seed-data specification in this feature directory.

- [x] Retain the populated overview first and add small, independently hand-checkable named scenarios for ties, diagnostics, comparison populations, precision/layout, intentional empty states, and CLI-only cases.
- [x] Ties cover unique ranks, two tied groups, three-way ties at either end, all-tied and singleton populations, with explicit competition ranks and midpoint colors associated with the correct combination and variant.
- [x] Diagnostics cover absent combinations, every unrankability reason, multiple simultaneous reasons, and rankable one-direction-only boundary scores with warnings, using valid nonzero submissions for service scenarios.
- [x] Comparison examples cover exclusions, standalone ranks differing from common-population ranks, movement, signed score changes, and an empty common rankable population.
- [x] Precision/layout examples include valid large counters beyond browser safe-integer precision, exact unequal scores that round to the same display, and long service-valid identifiers.
- [x] Empty scenarios register definitions without evidence and are labeled intentional. Explain that an empty CSV cannot encode registered definitions; do not fabricate observations to force identical empty-state semantics.
- [x] CLI-only examples cover all-zero observations and Unicode identifiers outside service rules. Listing/generation identify these cases clearly; explicit service loading rejects them and catalog-wide service operations report them as offline-only without claiming they were loaded.
- [x] Each scenario owns independent versioned controls and stable submissions. Single-scenario and `--all` operations generate/load/verify deterministically, report per-scenario progress, and resume interrupted catalog work without double-counting.
- [x] Print usable report links, per-control CSV locations, CLI commands, and independently documented expected results for each applicable case. Keep selection and identifier associations intact.
- [x] Test installed generation/reporting commands, public loading/export equivalence with disposable PostgreSQL, and real browser navigation through emitted links. Check compact/detail content, exact values, warnings, ranks/colors, comparisons, and intentional empty states.
- [x] Keep scenarios reusable by automated tests without deriving expected answers from shared calculation code. Preserve focused independent regression examples where they supply distinct coverage.
- [x] Update the catalog guide and run relevant CLI/service/browser regressions and strict type checks. Complete the committed implementation handoff with reconciled criteria, actual verification, review results, and gaps.

## Comments

Ticket 03 is not a prerequisite. Catalog-wide cleanup integration is verified in ticket 05 after both branches are complete. Do not add random or large stress generators, new analytics, or broader ingestion/identifier rules.


### Completion, 2026-11-26

Implementation: `10c54466495b4b05673c9978c4e73208dfd2b4dd`.
The starting checkout contained required integration commit
`601f0ea5443232d46c92af775ef7f28db3c00d7f`. Merged cleanup integration
`45ed10399a316b009ccabcbba4a78f434f42c343` before completion. The README
overlap preserves cleanup instructions and adds the full catalog guide.
A final merge of `seed-data-integration` reported already up to date.

The seven named scenarios contain twelve independently owned controls,
including the offline-only control. Overview remains first and unchanged.
Ties cover all requested populations, diagnostics distinguish missing evidence
from observed unrankable evidence, comparison includes exclusions and disjoint
populations, precision includes unequal exact scores with equal rounded display,
and empty registers definitions without observations. CLI-only combines Unicode
and all-zero evidence. Installed seed, verify and clean reject explicit CLI-only
selection and skip it honestly with `--all`. Cleanup service implementation
remains the integrated ticket-03 implementation.

Report expectations use literal ranks, percentages, warnings, colors and worked
ratios, without importing analytical calculations into the catalog. Each new
ordinary row is a single complete observation, so its aggregate counters equal
its input counters; this is not an independent calculation oracle. Independent
report assertions and the existing focused regressions supply that check.
Empty CSV output cannot prove registered definitions; the documentation and
printed expectations explain this interface difference.

Checks actually run:

- Red/green evidence: the installed catalog test first failed because the named
  scenarios were absent. Cleanup's CLI-only test failed because it contacted
  the unavailable service instead of rejecting offline selection, then passed
  after the selection guard. The browser missing-marker assertion exposed that
  a wholly unobserved model is omitted from the grid. Diagnostics now has
  observed absent/away and missing absent/occupied combinations; the literal
  question-mark/em-dash assertions pass.
- `TEST_DATABASE_URL=<disposable cluster> uv run pytest -q`: 184 passed,
  one existing Starlette/httpx deprecation warning. Includes CLI, HTTP,
  ownership, cleanup concurrency, service restart and Chromium regressions.
- Added the catalog interruption/resumption and individual-selection test after
  that suite was collected. Ran it together with complete-catalog browser and
  catalog cleanup tests using installed commands from the wheel-only environment:
  3 passed. Thus all 185 current tests passed, with the final test run separately.
- `uv run mypy src tests`: passed, 33 source files checked.
- `uv build --wheel`: passed. Installed that wheel into a disposable environment
  without service extras. Confirmed fastapi, psycopg and sqlalchemy were absent.
  Ran all five installed offline command tests with that environment first on
  PATH: 5 passed. All emitted report commands run successfully, and generating
  individual scenarios reproduces every catalog CSV byte for byte.
- Public service checks cover the whole catalog, unchanged seed reruns, verify,
  individual selection, a conflict after overview completes, resumption without
  changing overview evidence, whole-catalog cleanup and unrelated-control
  preservation. Browser navigation opens every emitted URL and checks selected
  controls/variants, literal tie ranks/colors, missing and unrankable markers,
  diagnostics, comparison movement and signed changes, empty common population,
  intentional empty evidence and the exact 9007199254740993 counter.
- Initial parallel verification encountered a browser action timeout and a
  service-start deadline failure. Both passed on a targeted rerun; the later
  complete suite also passed. No production behavior was changed for timeouts.
- `git diff 45ed103..HEAD --check`: passed. Inspected the complete implementation
  diff, including all tests and documentation, and verified the implementation
  commit and clean working tree before this tracker update.

Local self-review, baseline `45ed10399a316b009ccabcbba4a78f434f42c343`
through implementation `10c54466495b4b05673c9978c4e73208dfd2b4dd`:
Standards: no remaining findings. Checked public seams, no new direct SQL or
private mocks, portable fixtures/docs, stable identities and preserved cleanup.
Spec: no remaining ticket-04 findings after correcting the missing-marker case.
This is self-review, not independent review. CodeRabbit was not run, as requested.
No subagents or PR were created.

All database writes targeted a separately initialized disposable PostgreSQL
cluster. Local development data was untouched. Docker deployment and release
workflow replacement remain ticket 05; no new Docker deployment validation is
claimed. No known ticket-04 blocker remains. Next action: parent integrate this
branch and perform whole-feature independent reviews from `1680980`.


### CodeRabbit corrections, 2026-11-26

Implementation and review dispositions: `0409e97eef7810717116fd015f8e10c1674b9995`.
Findings 3–11 are addressed; acceptance checkboxes remain satisfied. Registration
now returns the accepted transaction state, validates transportable manifest text,
and reuses identity sets. Public regressions cover cleanup/replacement, committed
replay, exact command/link targets and fresh individual output directories.
See `../reviews/coderabbit.md` for each disposition and red/green evidence.

Actual verification: 191 tests passed on isolated PostgreSQL, including installed
CLI and Chromium; strict typing passed for 34 files; full diff whitespace check
passed. Local self-review found no remaining Standards or Spec issues in scope.
No new CodeRabbit run was performed. Concurrency does not force every schedule;
Docker and wheel packaging were not rerun. Latest integration at `3ae5fdf` was
merged and already up to date. Development data was untouched; the temporary
cluster is stopped. Parent handles findings 1–2 and the final CodeRabbit run.
