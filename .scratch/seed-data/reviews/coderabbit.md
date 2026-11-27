# CodeRabbit seed-data review

Baseline: `1680980e8f5864699e8b479717323ffdfe85ccd8`
Reviewed head: `37fd7676dfbf6c92ab6fac283d9f5c6d6e305cc8`

CodeRabbit CLI authentication was valid. First attempt failed with a recoverable
WebSocket-closed connection error before returning findings. Retrying the same
scope completed successfully: 11 findings, one major and ten minor. No Git remote
was configured; CodeRabbit used its free CLI allowance.

Command:

```sh
coderabbit review --agent --fresh --committed \
  --base-commit 1680980e8f5864699e8b479717323ffdfe85ccd8 \
  --config docs/agents/review.md AGENTS.md GLOSSARY.md \
  docs/adr/0006-register-seed-ownership-for-safe-cleanup.md \
  .scratch/seed-data/spec.md .scratch/seed-data/issues/01-offline-overview.md \
  .scratch/seed-data/issues/02-repeatable-seeding.md \
  .scratch/seed-data/issues/03-owned-cleanup.md \
  .scratch/seed-data/issues/04-scenario-catalog.md \
  .scratch/seed-data/issues/05-packaged-workflow.md
```

Separate agent reviews of the same fixed diff returned zero actionable Standards
findings and zero actionable Spec findings. Those source reviews did not execute
CodeRabbit or independently rerun historical tests.

## CodeRabbit findings

### 1. minor: Present selected cleanup and catalog cleanup as alternatives.

Location: `docs/operations.md:60`

**Present selected cleanup and catalog cleanup as alternatives.**

If the reader runs both commands, Line 59 removes `overview`. This command then stops at the missing `overview` registration and leaves the other scenarios loaded. The README documents this stop behavior. Separate the commands with an explicit “or” instruction.

Disposition: Verified and fixed. Selected cleanup and whole-catalog cleanup are now explicit alternatives.

### 2. minor: Verify the scenario that the preceding command seeds.

Location: `README.md:262`

**Verify the scenario that the preceding command seeds.**

On a clean service, Line 261 loads only `overview`. This command then verifies the whole catalog and fails on the first unloaded scenario. Use `--scenario overview` here, or change the seed command to `--all`.

Disposition: Verified and fixed. The verification command selects the same overview scenario as the preceding seed command.

### 3. minor: Bound the registration race barrier.

Location: `tests/test_seed.py:65`

**Bound the registration race barrier.**

If one `TestClient` raises during startup, the other worker waits indefinitely at `barrier.wait()`. The executor then cannot exit to report the setup failure. Add a timeout to `Barrier(2)` so the test terminates when one worker never arrives.

Disposition: Verified and fixed. Registration barrier now has a ten-second timeout.

### 4. minor: Test individual generation in empty directories.

Location: `tests/test_demo.py:90`

**Test individual generation in empty directories.**

If `generate --scenario ties` exits successfully without writing files, the files from `--all` still satisfy the final comparison. Generate each scenario into a fresh directory, then compare its file set and contents with its portion of the bulk output.

Disposition: Verified and fixed. Each individual generation uses a fresh directory and compares its exact CSV file set and bytes with the bulk subset.

### 5. minor: Require the catalog links before checking browser rendering.

Location: `tests/test_demo_service.py:327`

**Require the catalog links before checking browser rendering.**

If `seed --all` omits the precision link, the CSV checks still pass and the precision browser assertions never run. Assert the expected set of control, mode, and variant targets before navigating. Keep the existing rendering assertions for each target.

Disposition: Verified and fixed. Browser regression requires the exact 19 control/mode/variant targets, without duplicates, before navigation.

### 6. minor: Assert which report commands the full catalog emits.

Location: `tests/test_demo.py:85`

**Assert which report commands the full catalog emits.**

If `generate --all` emits only the overview commands, this loop still passes. The later literal report test opens CSVs directly, so it does not catch the missing commands. Assert the expected scenario, report mode, and variant combinations before executing the emitted commands.

Disposition: Verified and fixed. Installed generation requires the exact 20 control/report-mode/variant command targets, without duplicates, before executing them.

### 7. major: Return the registration that this POST accepted.

Location: `src/analytics/seeds.py:94`

**Return the registration that this POST accepted.**

This call opens a new transaction after the insert commits. If cleanup removes the registration and another POST reuses the scenario and version before this read, the first POST returns `200` with the replacement manifest and fingerprint. Build the response from the accepted registration in the registration transaction. Keep state validation consistent and preserve successful retries of an identical manifest. ([psycopg.org](https://www.psycopg.org/psycopg3/docs/basic/usage.html?utm_source=openai))

Disposition: Verified and fixed. POST constructs its accepted manifest, fingerprint and validated state inside the registration transaction. Identical retries lock the registration; state validation locks sorted controls, matching cleanup order. A public concurrency regression failed with 404 before the fix and passed afterward. It also rejects a successful response containing a replacement manifest.

### 8. minor: Build the definition ID sets once per control.

Location: `src/analytics/seeds.py:41`

**Build the definition ID sets once per control.**

Line 43 rebuilds each ID set for every submission. A manifest with 10,000 models and one submission per model visits model IDs about 100 million times before any database work. Reuse the sets from the duplicate-ID check for submission membership checks.

Disposition: Verified and fixed. Definition identity sets are constructed once per control and reused for duplicate and submission-reference validation. No timing threshold or benchmark claim.

### 9. minor: Reject NUL in manifest text before the JSONB insert.

Location: `src/analytics/seeds.py:79`

**Reject NUL in manifest text before the JSONB insert.**

An escaped NUL in a nonempty submission key passes request validation. PostgreSQL rejects the decoded character in `jsonb`, and `register` does not handle that database error. Validate manifest strings before insertion and return a client validation error. ([postgresql.org](https://www.postgresql.org/docs/14/datatype-json.html?utm_source=openai))

Disposition: Verified and fixed. Manifest validation rejects NUL strings before persistence. HTTP regression first returned 500, then 422 after the fix.

### 10. minor: Confirm the observation committed before testing replay.

Location: `tests/test_demo_service.py:74`

**Confirm the observation committed before testing replay.**

If the first POST fails without storing the observation, the test can still pass: `verify` sees a partial seed, then `seed` creates the missing observation. Assert that the expected row is already present before retrying. The final assertions can then distinguish replay from first-time insertion.

Disposition: Verified and fixed. The lost-response regression now requires the exact committed observation row in the public CSV export before invoking replay.

### 11. minor: Reject submission keys that cannot be sent as `Idempotency-Key`.

Location: `src/analytics/seeds.py:19`

**Reject submission keys that cannot be sent as `Idempotency-Key`.**

A key containing a line feed passes this field and can be stored in a registration. A compliant HTTP request cannot deliver that exact key as a header value. If a client substitutes another value, `validate_state` rejects the recorded key. Apply the observation API's key rules before registration so clients can correct the manifest without first cleaning it. ([rfc-editor.org](https://www.rfc-editor.org/rfc/rfc9110.html?utm_source=openai))

Disposition: Verified and fixed against the actual observation transport. The endpoint only enforces nonempty keys; manifest validation additionally rejects forbidden header controls, edge whitespace that parsers strip, and characters outside the header byte range. Interior space/HTAB and Latin-1 header bytes remain accepted, with real Uvicorn observation/replay coverage. No invented key-length limit or ASCII-only restriction.


## Findings 3–11 implementation handoff, 2026-11-26

Branch: `t3/seed-data-race-validation`. Starting HEAD and confirmed ancestor:
`3ae5fdf2f7678a30e0666d253297951739af4089`, the integration branch at handoff.
All nine scoped findings were verified and addressed; none was rejected.
Findings 1–2 remain assigned to the parent. Existing ticket 02/03 lifecycle and
ticket 04 catalog acceptance checkboxes remain satisfied with these corrections.

Red/green evidence uses public HTTP against a freshly initialized isolated
PostgreSQL 18 cluster. Before fixes, NUL metadata returned 500 instead of 422,
a newline submission key returned 200 instead of 422, and competing registration
and cleanup returned 404 from POST. Each regression passed after its fix.
The concurrency test checks 80 competing public request pairs and rejects both
missing-registration responses and replacement manifests on successful POSTs.
It does not force every internal schedule. Source inspection verifies registration
row locking followed by sorted control locking, held through validation and
response construction. Existing tests cover identical retries and changed-state
conflicts. No mocks or new SQL verification seams were added.

Checks actually run: targeted seed, installed CLI, service, cleanup and Chromium
suite passed 36 tests. The added real-Uvicorn legal-header/replay test passed
separately. Strict `uv run mypy src tests` passed for 34 files after correcting
the nested manifest fixture annotation. Initial setup attempts used an unavailable
`python` executable and the wrong PostgreSQL library directory; corrected to
`python3` and the extracted architecture-specific libraries before reproductions.

Local self-review inspected the complete implementation diff against the starting
head. Standards: no remaining findings; Spec: no remaining findings in this scope.
These are source-review conclusions, separate from CodeRabbit. No CodeRabbit
rerun, PR, subagent, development-data modification or deployment operation was
performed. Docker/wheel packaging was not rerun. The full suite result and commit
identities follow below. Next action: parent integrates and runs final CodeRabbit.

Final verification: `TEST_DATABASE_URL=<isolated-cluster> uv run pytest -q`
passed 191 tests in 87.78 seconds. Warnings: existing Starlette/httpx deprecation
and a Pydantic field-alias warning during concurrent app setup. No test failures.
`git diff --check` passed; latest `seed-data-integration` merge reported already
up to date. The cluster was stopped after verification. Code and dispositions
are committed together as `Fix seed registration response race and validate manifests`.


## Completed follow-up review and fixes, 2026-11-26

The parent integrated `0409e97` and `0b7573f`, then fixed documentation findings
1–2 in `bd9e039750afa85a43b9c615516fb4932666fd77`. All original 11 findings
are addressed. Using the same command above, CodeRabbit completed a fresh review
of baseline `1680980e8f5864699e8b479717323ffdfe85ccd8` through that full head.
The CLI exited 0 with `review_completed` and two minor findings:

- `tests/test_demo_service.py`: graceful server shutdown could time out without
  reaping the process. Verified and fixed by killing and waiting before
  re-raising `TimeoutExpired`.
- `src/analytics/seeds.py`: a registration removed between INSERT and SELECT
  shared the changed-manifest conflict message. Verified and fixed by returning
  a separate 409 instructing the caller to retry the same manifest. An existing
  mismatched manifest retains the original content-conflict response.

Validation after these two corrections: 20 seed/service tests passed against a
new disposable PostgreSQL cluster, including public concurrency, restart,
installed commands and catalog browser tests. Strict `uv run mypy src tests`
passed all 34 files. The first test attempt had 19 setup errors because the
cluster could not create its default Unix socket; configuring a socket directory
inside the disposable cluster resolved setup. No application assertion failed.
The earlier integrated implementation passed the 191-test full suite. The two
final corrections received source inspection and targeted tests, but no further
CodeRabbit pass. Tests do not force the missing-registration interleaving or
server shutdown timeout. No remaining actionable finding is known.

The independent Standards and Spec reports above apply to their stated earlier
head. They are not new independent reviews of these fixes. Docker packaging and
the running development service were not rebuilt after the CodeRabbit fixes.
The disposable test database was stopped. Existing acceptance checkboxes remain
satisfied; current deployed code is older than the branch. Next action: rebuild
the development service from this branch before exercising the fixes there.
