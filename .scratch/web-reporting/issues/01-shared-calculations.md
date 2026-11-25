# 01: Extract shared calculations while preserving offline reporting

Status: ready-for-agent
Blocked by: None (can start immediately).

**What to build:** Preserve existing offline CLI reporting while making its exact calculations available to server-rendered reports through a pure shared calculation layer. This is the approved prefactoring exception before browser slices begin. The parent is the web reporting specification in this feature directory; ADR 0005 defines the revised calculation boundary.

- [x] Extract shared evidence calculations, unrankability reasons, exact ranking, and common-population comparison without duplicating formulas or introducing service, database, Typer, or Rich dependencies into pure calculations.
- [x] Preserve stationary acceptability, observed acceptability, all unrankability reasons, and valid one-direction-only boundary scores with warnings, as defined by the parent specification.
- [x] Preserve exact ratio ordering and ties, competition ranks, deterministic identifier ordering, six-decimal percentages, exact integer evidence, and unavailable-value behavior.
- [x] Preserve shared-population comparison semantics and After-rank ordering in CLI presentation; extraction must not accidentally expose the calculation's previous Before ordering as final presentation.
- [x] Reuse existing tied-group midpoint colors without changing their population, tie-group, or compact/detail associations.
- [x] Existing view and compare commands, optional details, CSV validation, diagnostics, table presentation, and obsolete-command rejection remain unchanged.
- [x] Verify offline operation without a running server, database, or network, using the supported public CLI boundary.
- [x] Run applicable public CLI regressions, including independent arithmetic examples, ties, boundary evidence, color associations, long Unicode identifiers, narrow layouts, and strict type checking. Do not replace these checks with tests of extracted implementation details.
- [x] Update architecture or usage documentation where calculation ownership changes, retaining the offline reporting contract.
- [x] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Approved as the first of six slices. No browser functionality is required in this ticket.

### Implementation handoff, 2026-11-24

Implemented in `3f182625bd8902dd8d28264f1b5bb181e07b9233`.
Moved the existing evidence model, exact arithmetic, diagnostics, ranking, and
common-population comparison unchanged into `analytics.calculations`, which
imports only the standard library. CSV validation and terminal rendering stay
in the CLI. The view renderer now imports shared report fields directly.
After-rank presentation ordering and existing shared rank colors are unchanged.
README documents calculation ownership and the offline contract.

Verification actually run:

- `uv run pytest tests/test_reporting.py tests/test_view.py tests/test_comparison.py tests/test_rank_colors.py tests/test_table_terminal.py -q`: 98 passed before extraction and 98 passed after extraction. These public CLI regressions cover arithmetic, diagnostics, validation, ties, boundary evidence, color associations, Unicode identifiers, and narrow terminal layouts without a running service or database.
- `uv run mypy src`: strict checking passed for all 12 source files after extraction.
- `git diff --check`: passed.
- `git merge web-reporting-integration`: already up to date with `93c7efdcbf6168ec4ff2bf7aa81cca90717c24c3`.

Local review against baseline `93c7efdcbf6168ec4ff2bf7aa81cca90717c24c3`
and implementation commit above: Standards, zero findings; Spec, zero findings.
Reviewed the extraction diff for unchanged formulas, exact integer formatting,
all unrankability reasons, warning behavior, comparison exclusions, explicit
After-rank sorting, and unchanged color populations and associations.
This was a self-review; no independent agent review was run.
CodeRabbit was not requested and was not run.

The approved prefactoring exception used existing behavioral regressions; no
new behavior or implementation-detail tests were introduced. No browser or
service tests were run because this slice adds neither browser behavior nor
persistence changes. No known gaps within ticket 01. Later tickets remain
outside this implementation. Next action: merge this branch into the integration
branch before starting dependent browser work.

Integration verification correction: the committed diff exposed an extra EOF
blank line. Removed it and checked `git diff --check 93c7efd` against the full
change; the earlier bare check covered only uncommitted changes. No behavioral
code changed.
