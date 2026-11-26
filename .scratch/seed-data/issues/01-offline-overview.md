# 01: Generate an offline overview scenario

Status: ready-for-agent
Blocked by: None (can start immediately).

**What to build:** Let a user discover and generate a deterministic populated overview, then inspect its standalone and comparison reports with the existing offline CLI. Parent: the seed-data specification in this feature directory.

- [ ] Install `haa-demo` with `list` and `generate` commands while preserving existing `haa-report` behavior and offline operation.
- [ ] Define the overview in a reusable catalog with scenario identity/version, descriptions, control/model/condition/evaluation-variant definitions, stable observation keys and payloads, expected aggregate evidence, and independently specified report expectations.
- [ ] Make the overview small and hand-checkable, with populated standalone rankings, signed stationary score changes, and rank movement across two evaluation variants.
- [ ] Generate deterministic evidence CSV per control into a selected output location. Preserve the existing CSV contract and exact integers; never combine independent controls in one CSV.
- [ ] Print generated file locations, usable standalone/comparison CLI commands, actual variant identifiers, and expected scores, ranks, colors, movement, and diagnostics.
- [ ] Generation and catalog listing require no service, database, or network. Keep catalog loading independent of service-only dependencies.
- [ ] Support explicit scenario selection and catalog-wide generation without introducing unsupported service commands as apparent working features.
- [ ] Test the installed command and reporting boundaries with independently worked expected values. Verify repeated generation produces equivalent evidence and the emitted commands produce the documented reports.
- [ ] Document the offline overview workflow with generic examples and repository-relative artifact locations. Run relevant CLI regressions and strict type checks.
- [ ] Complete the repository implementation handoff: reconcile checkboxes, record dated implementation commits, checks actually run, separate review results and gaps, and commit tracker changes.

## Comments

Approved first vertical slice. The scenario representation must support later public-API loading without maintaining a second dataset. Service loading and cleanup are outside this ticket.
