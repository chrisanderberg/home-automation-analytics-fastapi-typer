# Seed data design interview

Design discussion only; not an approved specification or implementation ticket.

## Settled decisions

Confirmed 2026-11-25, Q1–Q3:

- Support repeatable manual inspection in the browser and CLI, with scenarios reusable by automated tests and documented expected ranks, colors, warnings, and comparisons.
- Provide a deterministic scenario collection covering ordinary rankings, ties, missing and unrankable combinations, boundary warnings, and variant comparisons. Randomized or large stress datasets are not the default.
- Seed clearly identified demo controls alongside existing data in the existing service. Reruns must leave evidence unchanged. Any cleanup must be restricted to seeder-owned data and never clear unrelated controls or the database.

Confirmed 2026-11-25, Q4–Q7:

- Use one scenario collection for offline CLI CSV generation and equivalent loading through the public service API. Verify exported evidence against generated CSV evidence. All-zero observations are explicitly CLI-only edge cases because ingestion rejects them.
- Use stable versioned demo identifiers and observation keys. Verify existing definitions/evidence on reruns, resume partial seeds without double-counting, and stop on conflicting definitions or changed evidence. Changed scenario definitions receive new versioned identities.
- Add an explicit supported cleanup command that removes a seeded scenario and its evidence only after reliable ownership verification. An identifier prefix alone is insufficient. Q8–Q11 subsequently settled this contract, recorded in ADR 0006.
- Successful seeding prints direct standalone/comparison URLs, matching CLI commands and CSV paths, and expected outcomes per scenario. Present a populated overview first and label intentional empty scenarios clearly.

Confirmed 2026-11-25, Q8–Q11:

- The service persists seed registrations containing scenario version, content fingerprint, and owned controls. Register ownership and create initial controls atomically. Do not adopt pre-existing controls based on matching identifiers or contents.
- Rerun and cleanup refuse conflicts caused by later changes to definitions, evidence, or observation submissions. Cleanup verifies the seed manifest and deletes within one transaction, preventing concurrent writes from bypassing verification. No force-delete option.
- Each named scenario owns its own controls and can be seeded, verified, or removed independently. Support one scenario or the whole catalog, report progress per scenario, and resume interrupted catalog runs safely. Cleanup operates only on explicitly selected verified scenarios.
- Seeding is explicit. Ordinary application startup does not populate or reset data. Document the start-service, seed-examples, open-report workflow.

Confirmed 2026-11-25, Q12–Q14:

- Initial catalog: populated overview with score/rank movement; tie populations including singleton/all-tied; diagnostics with missing/unrankable/boundary-warning evidence; comparison exclusions and empty common populations; precision/layout with large counters, rounded-but-unequal scores and long identifiers; explicitly empty scenarios; CLI-only all-zero and broader Unicode identifier cases. Keep examples small, hand-checkable, and accompanied by independent expected outcomes.
- Provide a dedicated haa-demo command with list, generate, seed, verify, and clean. Generation is offline. Service operations accept a URL and explicit scenario selection or --all. Successful seeding verifies outcomes and prints links/CLI commands. Replace the old operator seed implementation with the shared workflow rather than maintaining duplicate datasets.
- Verify through installed commands, public HTTP with disposable PostgreSQL, and browser checks of printed links. Cover offline generation, export equivalence, retries/partial loads, conflicts, ownership, cleanup, concurrency, and unrelated-data preservation. Specify expected analytical results independently of calculation code.

Confirmed 2026-11-25, Q15 correction:

- The application has never been released to production. Existing development data is disposable; no legacy-demo migration, adoption mechanism, compatibility mode, or legacy-detection output is required.
- Replace the old seed workflow with the new catalog and use a clean development database when implementing and validating the release setup. Do not preserve obsolete demo controls or introduce migration artifacts for them.
- This one-time development reset does not change the new workflow's normal ownership, conflict, explicit-seeding, or scoped-cleanup guarantees.

## Existing API findings

- The current operator seed creates two demo controls but populates only one; the other intentionally tests isolation with no evidence.
- Definition creation currently expects fresh identifiers, so the operator seed is not rerunnable.
- Observation ingestion is additive. Identical idempotency keys and payloads are safe to replay; conflicting payloads are rejected.
- The public API cannot delete controls with evidence and has no evidence-reset endpoint. Cleanup therefore requires an explicit design choice rather than an assumed existing capability.
- Public ingestion cannot create an observation with all four counters zero. Offline CSV can represent it; shared scenarios must respect the ingestion boundary.
- Existing browser tests contain richer examples, but there is no reusable manual scenario catalog or offline-only generator.

## Specification handoff

The user confirmed Q1–Q15 and the complete design summary, then requested
to-spec. The [seed-data specification](seed-data/spec.md) records that agreement.
No implementation, ticket creation, or database reset has been performed.
