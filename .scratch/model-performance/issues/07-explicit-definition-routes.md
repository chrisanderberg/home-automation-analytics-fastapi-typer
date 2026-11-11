# 07: Expose explicit model, condition, and variant routes

Status: ready-for-agent
Blocked by: 03: Maintain definitions without losing evidence

Replace public `{kind}` route registrations with explicit child collections.
Keep shared implementation internally; no database migration is required.

- [x] Register separate models, conditions, and variants paths for create, list,
  inspect, metadata update, and delete, each scoped to a control.
- [x] OpenAPI/Swagger has distinct operations for each collection and no kind
  path or query parameter. Give operations meaningful names and collection tags.
- [x] Preserve existing concrete URLs, request/response schemas, status codes,
  validation, ownership, evidence protection, and unknown-collection 404 behavior.
- [x] Verify OpenAPI through HTTP and run existing PostgreSQL-backed API tests,
  typechecking, the full suite, local Standards/Spec reviews, and CodeRabbit.
- [x] Rebuild the persistent API without removing its volume and verify the
  deployed OpenAPI and existing definitions remain intact.

## Comments

### 2026-10-30 completed

Implementation commit: 23ecf99. All acceptance criteria are implemented.
The full suite passed 58 tests, and strict typechecking passed. Local Standards
and Spec reviews and CodeRabbit completed with zero findings.

Rebuilt the persistent API without removing the database or volume. Verified
all fifteen explicit operations in the deployed OpenAPI and a successful /docs
response. Before/after data snapshots match; the live deployment currently has
zero controls. Existing integration tests exercise populated definitions and
evidence protection. See [review record](../reviews/07-coderabbit.md).

Next action: refresh http://127.0.0.1:8000/docs and continue manual testing using
the models, conditions, and variants groups. No kind input is needed.
