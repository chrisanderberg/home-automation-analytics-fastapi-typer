# Seed-data integration review

## Scope

Independent Standards and Spec reviews covered `1680980...23ad6b1` against
the parent seed-data specification and tickets 01–04. Ticket 05 was explicitly
unfinished and excluded from defect counts. These were source reviews; neither
reviewer executed tests or CodeRabbit.

## Standards

Two low-severity judgement calls, no documented-standard violations:

- Scenario selection, service eligibility, and progress/error handling were
  duplicated across commands. Shared selection and service execution now keep
  these rules in one place while retaining separate actions.
- Canonical manifest fingerprinting was duplicated in the client and service.
  Both now use one dependency-free fingerprint function with unchanged encoding.

## Spec

One P2 finding: deleting an intended unused definition made a completed scenario
appear to be valid interrupted work, allowing recreation or cleanup of altered
data. Commit `ca5d934` rejects ordinary deletion of intended seed-owned definitions
with HTTP 409 while retaining verified cleanup and genuine partial recovery.
The implementer reproduced the prior 204 response, then passed 33 targeted tests
and strict typing. Ticket 03 records the exact rationale and verification limits.

## Remaining work

Post-fix full integration run: `uv run pytest -q` passed 187 tests against a
new disposable PostgreSQL cluster, with one existing Starlette/httpx warning.
`uv run mypy src tests migrations` passed 38 files. The cluster was stopped.
Ticket 05 packaged validation remains pending.
Independent re-review of the fixes remains pending. CodeRabbit was not requested.

## Final re-review and packaged results

Independent Standards and Spec re-reviews of `1680980...886c3ef` each found zero
outstanding actionable issues. The lifecycle fix and both duplication fixes
were checked; the new operator workflow was included. Neither reviewer ran
tests; execution evidence is recorded separately in ticket 05.

The parent completed the isolated Docker lifecycle verifier, rebuilt the
authorized clean development deployment, loaded and verified the catalog,
opened all 19 emitted report links in Chromium, inspected representative
desktop/narrow reports, and executed all 19 printed CLI commands successfully.
All feature acceptance criteria are complete. No CodeRabbit execution was
requested or claimed.
