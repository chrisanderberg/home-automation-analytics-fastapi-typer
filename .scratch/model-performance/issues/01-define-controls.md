# 01: Define controls and evaluation definitions

**What to build:** Create, list, and inspect user-defined controls and their models, overlapping conditions, and evaluation variants through a FastAPI API backed by PostgreSQL. Each control can export an empty evidence CSV before any observations have arrived. Establish only the runnable project and migration/test setup this behavior needs.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [x] Provide control collection and item operations, and equivalent child collection/item operations scoped to their control. Creation returns 201, reads return 200, unknown resources return 404, duplicate identifiers return 409, and malformed input returns 422.
- [x] Use stable nonempty human-readable identifiers, with optional names and descriptions. Control identifiers are unique; model, condition, and variant identifiers are unique within their own entity type and control. The same child identifier may be used under different controls.
- [x] Models, conditions, and variants each belong directly to a control; conditions are independent of models and may overlap. No hard-coded control is required.
- [x] Persist definitions through schema migrations against PostgreSQL. Configure the database connection externally and provide a repeatable command for applying migrations and running API tests against an isolated test database.
- [x] Enforce ownership with database constraints as well as request validation. Include a focused direct database constraint test, alongside HTTP tests, demonstrating that a child cannot reference an unknown control. Extend this coverage to aggregate ownership in ticket 02.
- [x] Expose GET /controls/{control}/data.csv. A known control without evidence returns 200 and a header-only CSV; an unknown control returns 404.
- [x] Fix the shared evidence header, in order, as model, condition, variant, acceptable_holding_ms, unacceptable_holding_ms, acceptable_to_unacceptable_transitions, unacceptable_to_acceptable_transitions. This is the same seven-field contract consumed independently by ticket 04.
- [x] Test creating two controls, registering and inspecting their children, duplicate rejection, and empty exports through the HTTP API with real PostgreSQL. Assert actual returned definitions and the exact CSV header, not just status codes.
- [ ] Use prior model-evaluation configuration and migration work as reference; do not bring its server-side ranking or evidence-deleting behavior into this slice.

## Comments

### 2026-10-28 implementation reconciliation

Implementation committed in 76d9cbd, 99ddfc3. The latest combined verification passed
37 PostgreSQL-backed tests and strict typechecking. Local Standards and Spec
reviews completed with no outstanding actionable findings.

The earlier model-evaluation prototype was unavailable. Its reference-work
requirement remains unchecked; the implemented behavior was verified against
the current ticket and specification.

CodeRabbit completed a review of tickets 01–03 from e9681a8 through 671da76.
Both findings were addressed, followed by 38 passing PostgreSQL-backed tests
and passing strict typechecking. See [review record](../reviews/01-03-coderabbit.md).
