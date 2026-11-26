# 01: Generate an offline overview scenario

Status: ready-for-agent
Blocked by: None (can start immediately).

**What to build:** Let a user discover and generate a deterministic populated overview, then inspect its standalone and comparison reports with the existing offline CLI. Parent: the seed-data specification in this feature directory.

- [x] Install `haa-demo` with `list` and `generate` commands while preserving existing `haa-report` behavior and offline operation.
- [x] Define the overview in a reusable catalog with scenario identity/version, descriptions, control/model/condition/evaluation-variant definitions, stable observation keys and payloads, expected aggregate evidence, and independently specified report expectations.
- [x] Make the overview small and hand-checkable, with populated standalone rankings, signed stationary score changes, and rank movement across two evaluation variants.
- [x] Generate deterministic evidence CSV per control into a selected output location. Preserve the existing CSV contract and exact integers; never combine independent controls in one CSV.
- [x] Print generated file locations, usable standalone/comparison CLI commands, actual variant identifiers, and expected scores, ranks, colors, movement, and diagnostics.
- [x] Generation and catalog listing require no service, database, or network. Keep catalog loading independent of service-only dependencies.
- [x] Support explicit scenario selection and catalog-wide generation without introducing unsupported service commands as apparent working features.
- [x] Test the installed command and reporting boundaries with independently worked expected values. Verify repeated generation produces equivalent evidence and the emitted commands produce the documented reports.
- [x] Document the offline overview workflow with generic examples and repository-relative artifact locations. Run relevant CLI regressions and strict type checks.
- [x] Complete the repository implementation handoff: reconcile checkboxes, record dated implementation commits, checks actually run, separate review results and gaps, and commit tracker changes.

## Comments

Approved first vertical slice. The scenario representation must support later public-API loading without maintaining a second dataset. Service loading and cleanup are outside this ticket.

### Completion, 2026-11-25

Implemented in `46dfe858a8e5abefc8994632d6b3a96186839696`.
Only ticket 01 is implemented. The catalog defines one versioned control, three
models, one condition, two variants, stable observation keys and payloads,
literal aggregate expectations and independently worked report expectations.
Generation aggregates observation payloads; it does not generate evidence from
report expectations. No service operations or legacy compatibility were added.

Verification actually run:

- TDD: installed catalog test failed before the entry point existed, then passed.
  Installed generation/report test failed before generate existed, then passed.
- `uv run pytest tests/test_demo.py tests/test_reporting.py tests/test_comparison.py tests/test_view.py tests/test_rank_colors.py tests/test_table_terminal.py -q`:
  101 passed. Includes repeated generation, literal CSV, emitted shell commands
  with spaces in paths, standalone scores, comparison movement and signed changes,
  invalid selection and output errors.
- `uv run mypy src tests/test_demo.py`: strict checks passed, 16 source files.
- `uv build --wheel`: passed. Installed wheel into a disposable environment
  without service extras; list and generate passed, and import discovery confirmed
  fastapi, sqlalchemy and psycopg absent. All three installed-command tests also
  passed with PATH pointing at that wheel environment.
- `git diff 17a1d1b..HEAD --check`: passed.
- `git merge seed-data-integration`: already up to date at
  `17a1d1bdf9a0eef129a233b14ac9a0b1ceb6f9c7`.

Separate self-review evidence: reviewed the complete implementation diff from
17a1d1b to 46dfe85 against this ticket, the parent spec, repository guidance and
ADRs 0004–0006. Standards: zero findings; offline imports remain independent of
service packages, tracked examples are generic. Spec: zero findings within this
slice; checked deterministic per-control output, versioned catalog definitions,
explicit selection, emitted commands and worked expectations. The three equal
holding-duration examples give 3/4, 1/2 and 1/4 stationary probabilities, while
observed acceptability remains 1/2. Self-review is not independent review.

CodeRabbit: not requested and not run. Final independent review belongs to the
parent agent, with whole-feature baseline 1680980. No service, database, browser,
container or deployment checks were run or claimed for this offline slice.
Running service and data were untouched. Later catalog and lifecycle tickets
remain out of scope. No known ticket-01 blocker remains. Next action: parent
independent review and integration of this branch.
