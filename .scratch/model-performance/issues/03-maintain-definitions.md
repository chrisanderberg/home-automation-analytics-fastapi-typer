# 03: Maintain definitions without losing evidence

**What to build:** Edit descriptive metadata, delete unused definitions, and prevent configuration changes from erasing accumulated evidence.

**Blocked by:** 02: Record evidence safely and export it.

**Status:** ready-for-agent

- [x] Provide metadata updates for controls, models, conditions, and variants. Only names and descriptions change; identifiers and ownership remain stable. Return 200 on successful update, 404 for unknown resources, and 422 for attempts to alter immutable identity or ownership.
- [x] Provide deletion with 204 for an unused definition, 404 for an unknown definition, and 409 when evidence references it. Protect control deletion when any descendant has evidence.
- [x] An unused control may be deleted with its unused child definitions. Deleting an unused child leaves other definitions intact. No operation cascades into deleting evidence.
- [x] Enforce deletion protection transactionally with database referential integrity so a race between submission and deletion cannot erase accepted evidence or create orphan counters.
- [x] Through HTTP and exported CSV, prove that renaming a model changes its displayed metadata but neither identifiers nor counters in exports. Exercise evidence-protected deletion for each entity type and successful deletion for unused definitions.
- [x] Exercise a concurrent submission/deletion scenario: either deletion wins and submission fails, or submission wins and deletion fails. No successful submission disappears.
- [x] Keep cumulative evidence separate when the operator defines a new model or variant identity. Implement no reset, historical reinterpretation, or identity-renaming operation.

## Comments

### 2026-10-28 implementation reconciliation

Implementation committed in 763b03a. The latest combined verification passed
37 PostgreSQL-backed tests and strict typechecking. Local Standards and Spec
reviews completed with no outstanding actionable findings.

CodeRabbit completed a review of tickets 01–03 from e9681a8 through 671da76.
Both findings were addressed, followed by 38 passing PostgreSQL-backed tests
and passing strict typechecking. See [review record](../reviews/01-03-coderabbit.md).
