# 07: Expose explicit model, condition, and variant routes

Status: ready-for-agent
Blocked by: 03: Maintain definitions without losing evidence

Replace public `{kind}` route registrations with explicit child collections.
Keep shared implementation internally; no database migration is required.

- [ ] Register separate models, conditions, and variants paths for create, list,
  inspect, metadata update, and delete, each scoped to a control.
- [ ] OpenAPI/Swagger has distinct operations for each collection and no kind
  path or query parameter. Give operations meaningful names and collection tags.
- [ ] Preserve existing concrete URLs, request/response schemas, status codes,
  validation, ownership, evidence protection, and unknown-collection 404 behavior.
- [ ] Verify OpenAPI through HTTP and run existing PostgreSQL-backed API tests,
  typechecking, the full suite, local Standards/Spec reviews, and CodeRabbit.
- [ ] Rebuild the persistent API without removing its volume and verify the
  deployed OpenAPI and existing definitions remain intact.
