# 01: Extract shared calculations while preserving offline reporting

Status: ready-for-agent
Blocked by: None (can start immediately).

**What to build:** Preserve existing offline CLI reporting while making its exact calculations available to server-rendered reports through a pure shared calculation layer. This is the approved prefactoring exception before browser slices begin. The parent is the web reporting specification in this feature directory; ADR 0005 defines the revised calculation boundary.

- [ ] Extract shared evidence calculations, unrankability reasons, exact ranking, and common-population comparison without duplicating formulas or introducing service, database, Typer, or Rich dependencies into pure calculations.
- [ ] Preserve stationary acceptability, observed acceptability, all unrankability reasons, and valid one-direction-only boundary scores with warnings, as defined by the parent specification.
- [ ] Preserve exact ratio ordering and ties, competition ranks, deterministic identifier ordering, six-decimal percentages, exact integer evidence, and unavailable-value behavior.
- [ ] Preserve shared-population comparison semantics and After-rank ordering in CLI presentation; extraction must not accidentally expose the calculation's previous Before ordering as final presentation.
- [ ] Reuse existing tied-group midpoint colors without changing their population, tie-group, or compact/detail associations.
- [ ] Existing view and compare commands, optional details, CSV validation, diagnostics, table presentation, and obsolete-command rejection remain unchanged.
- [ ] Verify offline operation without a running server, database, or network, using the supported public CLI boundary.
- [ ] Run applicable public CLI regressions, including independent arithmetic examples, ties, boundary evidence, color associations, long Unicode identifiers, narrow layouts, and strict type checking. Do not replace these checks with tests of extracted implementation details.
- [ ] Update architecture or usage documentation where calculation ownership changes, retaining the offline reporting contract.
- [ ] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Approved as the first of six slices. No browser functionality is required in this ticket.
