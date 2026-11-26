# Repeatable demo data for CLI and web reporting

Status: ready-for-agent
Blocked by: None

## Problem Statement

Users need useful, predictable evidence to inspect the CLI and web reports. The current operator seed requires fresh identifiers, populates only one of its two demo controls, and leaves an intentionally empty example that looks like a failed setup. Richer cases exist inside automated tests but are not available as a coherent manual catalog. There is no offline-only fixture generator or supported repeatable lifecycle for loading, verifying, and removing examples.

The application is still under development and has never been released to production. Existing development data is disposable. The desired result is a clean release workflow, without legacy-demo migrations, compatibility modes, or duplicate seed implementations.

## Solution

Provide one deterministic scenario catalog and an installed `haa-demo` command with `list`, `generate`, `seed`, `verify`, and `clean` operations. Users can generate evidence CSV files without a service, load matching scenarios into the existing service, inspect direct report links and matching CLI commands, and compare results with independently documented expectations.

Seeding is explicit and repeatable. Each scenario has stable versioned identities and a service-side ownership record. Interrupted work can resume without double-counting. Conflicting data causes a clear failure. Explicit cleanup removes only verified scenario-owned data, leaving unrelated controls untouched. Replace the old seed workflow and validate the setup against a clean development database.

## User Stories

1. As a developer, I want a catalog of named examples, so that I can choose the report behavior I need to inspect.
2. As a report reader, I want the first example to contain useful evidence, so that a successful setup immediately produces a meaningful report.
3. As a report reader, I want deliberately empty scenarios labeled clearly, so that I do not mistake them for failed seeding.
4. As an offline CLI user, I want to generate CSV examples without a server or database, so that I can inspect reports anywhere.
5. As a developer, I want CLI examples and browser evidence derived from the same scenario definitions, so that I can compare interfaces reliably.
6. As a developer, I want deterministic output, so that repeating a scenario produces the same evidence and expectations.
7. As a report reader, I want small, hand-checkable examples, so that I can understand why each score or rank appears.
8. As a report reader, I want expected scores, ranks, colors, warnings, and movement documented, so that I can distinguish defects from intended behavior.
9. As a developer, I want to load a scenario through the public API, so that seeding exercises supported service behavior.
10. As a developer, I want an explicit service URL, so that I can target my intended local instance.
11. As a developer, I want to select one scenario or the complete catalog, so that I can keep focused inspection small or prepare all examples.
12. As a developer, I want successful seeding to verify the resulting evidence, so that completion means the examples are usable.
13. As a report reader, I want direct standalone and comparison links, so that I can open the relevant view without reconstructing selections.
14. As a CLI user, I want matching commands and CSV locations printed, so that I can reproduce the same report in the terminal.
15. As a developer, I want rerunning a completed seed to leave evidence unchanged, so that retries do not inflate counters.
16. As a developer, I want interrupted seeding to resume, so that a network interruption does not require a database reset.
17. As a developer, I want progress reported per scenario, so that a partial catalog run has a clear recovery point.
18. As a developer, I want incompatible existing definitions or evidence reported as conflicts, so that seeding cannot silently overwrite or accept unexpected data.
19. As a developer, I want changed scenario content to receive new versioned identities, so that stable retry keys retain their meaning.
20. As a developer, I want the service to retain scenario ownership, so that cleanup does not depend on local receipt files surviving.
21. As a developer, I want existing controls protected from accidental adoption, so that matching names alone cannot grant cleanup permission.
22. As a developer, I want an explicit cleanup operation for selected scenarios, so that I can remove examples without wiping the database.
23. As a developer, I want cleanup to reject scenarios modified by other clients, so that it cannot erase later observations unknowingly.
24. As a developer, I want verification and deletion protected from concurrent writes, so that a passing precheck cannot become stale before cleanup.
25. As a developer, I want unrelated controls to survive every seed and cleanup operation, so that examples can coexist with other work.
26. As a report reader, I want ordinary rankings and rank movement examples, so that I can inspect both standalone and comparison views.
27. As a report reader, I want ties, all-tied populations, and singleton examples, so that I can inspect competition ranks and midpoint colors.
28. As a report reader, I want missing, unrankable, and one-direction-only examples, so that markers and all diagnostics can be checked.
29. As a report reader, I want exclusions and empty comparison populations, so that I can inspect the shared-population rule.
30. As a report reader, I want large counters, nearly equal scores, and long identifiers, so that precision and layout defects are visible.
31. As an offline CLI user, I want explicitly labeled CLI-only edge cases, so that CSV capabilities are covered without pretending the service accepts them.
32. As a maintainer, I want scenarios reusable by automated tests with independently specified expectations, so that shared data does not create circular correctness checks.
33. As an operator, I want startup to leave data untouched, so that starting or restarting the app never seeds or resets evidence implicitly.
34. As a developer preparing the first release, I want obsolete development examples replaced without migration machinery, so that the application has one clear supported demo workflow.

## Implementation Decisions

- Add a dedicated installed `haa-demo` entry point. Keep `haa-report` as the offline reporting interface with its existing behavior. Provide `list`, `generate`, `seed`, `verify`, and `clean`; endpoint spelling and internal module names are implementation choices.
- Maintain one deterministic catalog containing scenario names, versions, descriptions, control/model/condition/evaluation-variant definitions, ordered observation submissions with stable keys, expected aggregate evidence, and independently specified report expectations. Keep catalog loading and offline CSV generation independent of service/database availability.
- `list` explains each scenario and whether it supports service loading or only offline CSV. `generate` writes reproducible per-control evidence CSV files to a selected output location and prints matching CLI commands and expectations. Do not combine controls in one CSV; controls are independent comparison domains.
- `seed`, `verify`, and `clean` target a supplied service URL and require an explicit scenario selection or `--all`. A CLI-only scenario is never submitted to the service: explicit unsupported selection fails clearly, while catalog-wide service operations identify those cases as offline-only rather than implying they were loaded.
- Successful seeding verifies definitions and aggregate evidence through public interfaces, exports the per-control evidence CSV, and checks equivalence with offline-generated evidence. Compare evidence values and identities rather than depending on incidental row ordering. Print usable standalone/comparison links, actual variant identifiers, generated/exported file locations, matching CLI commands, and expected outcomes. Present a populated overview before intentionally empty cases.
- Verification detects mismatched definitions, evidence, observation submissions, scenario versions, or fingerprints. Report the affected scenario and conflict without overwriting or silently adopting data. Failed operations return a non-success command result with actionable diagnostics; interrupted catalog runs report which scenarios completed.
- Persist seed registrations in the service with scenario identity/version, content fingerprint, owned controls, and enough manifest/submission information to verify partial and complete states and safe cleanup. A local receipt alone, a naming prefix, or matching aggregate values is not ownership evidence. ADR 0006 records this lifecycle boundary.
- Register ownership and create the scenario's initial controls atomically. Reject any pre-existing control that would collide, even if its data appears identical. Concurrent attempts cannot register the same controls to different scenarios. Schema constraints and transactions must preserve ownership and control isolation.
- Load definitions and additive observation submissions through supported public service operations. Stable, versioned observation keys permit replay of identical submissions without incrementing counters again. Changed payloads or scenario content cannot reuse those identities silently.
- Resume only a valid partial seed: existing definitions and recorded submissions must be a consistent subset of the selected manifest, and accumulated evidence must agree with those submissions. Add missing intended work; do not treat merely matching final totals as proof that the recorded submission history is correct. Rerunning a complete seed is a verified no-op for evidence.
- Changed scenario content receives new versioned identities. Seeding does not silently replace an older version. Each named scenario owns its own control or controls and can be loaded, verified, and cleaned independently; catalog-wide operations report progress per scenario rather than requiring one transaction for the entire catalog.
- Add dedicated service support for explicit seed cleanup. Verify ownership, definitions, evidence, and submissions against the persisted manifest, then remove the selected scenario's owned data and registration within one transaction. Valid partial seeds must also be cleanable. Do not add an unrestricted evidence-delete facility or weaken ordinary deletion protection for non-seed data.
- Coordinate cleanup with observation ingestion and definition changes so a concurrent write cannot land between verification and deletion unnoticed. Unexpected additions or edits cause refusal; there is no force-clean option. Stable-key replay of an intended identical submission remains compatible with the manifest. Never delete unrelated controls or rely on a prefix to decide ownership.
- Seed data coexists with other data in the existing service. Normal startup, restart, and reporting do not seed, reset, or clean anything automatically. Provide a documented start-service, seed-examples, open-report workflow.
- Replace the old operator seed implementation and its hard-coded demo dataset with the shared catalog workflow. Update dependent operator verification and documentation to use the supported examples. Do not retain a legacy adoption command, migration, compatibility branch, or legacy-detection messages.
- Existing development data may be reset for the clean implementation/release-validation setup, as explicitly authorized by the user. This is a one-time development operation, not behavior of normal `seed` or `clean` commands. Do not build data-preservation machinery for obsolete examples. Persistent seed metadata still requires appropriate schema setup for new installations.
- Preserve existing analytical and ingestion contracts: cumulative evidence, independent controls, model-condition ranking units, exact counters and ratios, user-initiated directional transitions, shared-population comparison, and existing display/color semantics. This feature supplies data and lifecycle tooling; it does not change score formulas or report behavior.
- Keep example names and documentation generic and repository-relative. No real credentials or personal identifiers belong in fixtures or tracked artifacts.

The initial catalog covers:

- **Overview:** populated standalone rankings, signed stationary score changes, and rank movement between two evaluation variants.
- **Ties:** unique ranks, two tied groups, three-way ties at either end, all-tied and singleton populations, with explicit expected competition ranks and tied-group midpoint colors.
- **Diagnostics:** absent combinations, observations unrankable for each applicable reason, combinations with multiple reasons, and rankable one-direction-only scores at 0% and 100% with warnings. Use service-valid nonzero submissions for shared examples.
- **Comparison populations:** exclusions, recomputed common-population ranks that differ from standalone ranks, and an empty common rankable population.
- **Precision and layout:** valid large integer counters beyond browser safe-integer precision, exact scores that round to the same displayed percentage but are unequal, and long service-valid identifiers.
- **Empty:** registered variants without evidence, clearly labeled as intentional and distinct from a missing combination or unrankable observation. Offline documentation explains that an empty CSV cannot convey the existence of registered definitions; do not fabricate evidence to erase that interface difference.
- **CLI-only edge cases:** all-zero observations and Unicode identifiers outside the service's accepted identifier format. Keep these explicit exceptions to cross-interface parity; do not broaden ingestion or identifier rules to accommodate them.

## Testing Decisions

- Q14 explicitly confirmed the test boundaries: installed command input/output, public HTTP backed by disposable real PostgreSQL, and browser interactions with the emitted report links. Prefer these highest observable boundaries over private helper tests or mocks of persistence.
- Test catalog generation and reporting together through installed `haa-demo` and `haa-report` commands, including offline execution without a running service or database. Check generated evidence and expected results using independently specified literals or worked examples, not values calculated by the implementation under test.
- Test service lifecycle through public requests and commands: atomic registration/control creation, safe complete reruns, valid partial-state resumption, stable submission retries, changed-payload conflicts, altered definitions/evidence, unregistered identifier collisions, and persistence across service restarts.
- Test successful cleanup of complete and partial scenarios; refusal after unexpected definition or observation changes; refusal to adopt matching unregistered controls; and preservation of unrelated data. Exercise concurrent seed attempts and writes racing with cleanup and verify public outcomes and resulting data. Do not add direct SQL test seams beyond the repository's existing narrow ownership-constraint exception.
- Compare offline-generated evidence with public CSV exports after loading. For shared scenarios, verify expected standalone/comparison ranks, tie colors, warnings, exclusions, movement, score changes, exact counters, and six-decimal display through existing reporting interfaces.
- Open emitted URLs through browser automation and verify selected control/variants and visible expected compact/detail content. Include populated overview, diagnostics, empty states, long identifiers, and paired comparison cases. Confirm intentional empty and CLI-only cases are described honestly rather than reported as failed loads or false parity.
- Existing public CLI tests, HTTP tests with per-test isolated PostgreSQL databases, and Playwright tests against a real Uvicorn service are the prior art. Reuse their setup patterns and selected catalog inputs without replacing independent regression expectations with results derived from shared calculation code.
- Automated validation uses disposable databases/deployments. Separately validate the documented clean local installation and seed workflow against the packaged application, including the Docker-built service, so passing source-level tests is not mistaken for updating or validating a deployed container. Check that the running instance actually serves the emitted report links.
- Run relevant existing CLI/service/browser regressions and strict type checks. Record actual commands, results, independent review scope, and any verification limits. A clean application release workflow is the target; do not claim production deployment or validation that was not performed.

## Out of Scope

- Legacy-demo migrations, adoption of old controls, preservation of obsolete development fixtures, compatibility modes, or duplicate old/new seed catalogs.
- Automatic startup seeding, background observation generation, randomized examples as the default, large stress-data generators, or real-home integration.
- New analytics, changed ranking/color rules, modified evidence semantics, relaxed identifier rules, or accepting all-zero HTTP observations.
- General-purpose deletion of evidence, force cleanup, automatic overwrite of conflicts, or database-wide reset as a normal demo command.
- A separate demo service/database as the standard user workflow, a browser data-management UI, or deployment redesign.
- Production rollout, unrelated application features, or a new authentication system. Seed ownership establishes data provenance and cleanup scope; it is not a substitute for service access control.

## Further Notes

The [design interview](../seed-data-design.md) records Q1–Q15 and the user's explicit rejection of legacy preservation. ADR 0006 captures the accepted ownership and cleanup contract; existing domain ADRs remain in effect. No new glossary term is required for these implementation lifecycle details.

The user confirmed the complete design and requested to-spec. This document publishes that agreement only. No seed implementation, data reset, or ticket creation is performed by this specification step.
