# Shared review criteria

Use these criteria for local code reviews and CodeRabbit. The local code-review
skill controls its own agent orchestration; this document supplies repository
context and review criteria.

## Establish scope

1. Identify the reviewed base and head. For a PR, use its target/head diff; for a
   local review, record the fixed baseline and commits under review.
2. Read `docs/agents/issue-tracker.md`, then the exact ticket named by the user or
   PR description and its parent specification. Check each acceptance criterion
   against the diff and relevant surrounding code. Future tickets are outside
   this change's scope unless explicitly included.
3. Read `AGENTS.md`, `GLOSSARY.md`, relevant `docs/adr/` decisions, and any
   `CODING_STANDARDS.md` or `CONTRIBUTING.md` applicable to changed files.
4. Report missing context explicitly. If there is no originating specification,
   label the Spec review unavailable rather than inventing requirements.

## Report two separate assessments

- Standards: cite the documented rule and affected file/hunk for violations.
  Label code-smell observations as judgement calls, with a concrete maintenance
  cost and a proportionate remedy. Repository standards override these heuristics.
- Spec: identify missing or partial requirements, incorrect behavior, and scope
  creep. Quote the relevant acceptance criterion and explain a triggering case.

Keep the two assessments separate, with finding counts and the most severe
issue within each. Distinguish observed failures from suspected risks. Passing
tests are evidence, not proof that every requirement is met. Avoid repeating
formatting or typing findings already enforced by tooling.

## Code-smell baseline

These heuristics mirror the local code-review skill's Fowler baseline. Flag
only instances with a concrete cost in the reviewed change.

- Mysterious Name: a name conceals purpose. Suggest a name that states it.
- Duplicated Code: repeated logic requires synchronized edits. Share the logic.
- Feature Envy: behavior depends chiefly on another object's data. Move it closer.
- Data Clumps: recurring groups of fields belong together. Consider a small type.
- Primitive Obsession: a primitive obscures a domain concept. Model that concept.
- Repeated Switches: repeated dispatch on the same type. Centralize dispatch.
- Shotgun Surgery: one change requires scattered edits. Gather related behavior.
- Divergent Change: one module changes for unrelated reasons. Separate responsibilities.
- Speculative Generality: abstractions serve no current requirement. Simplify them.
- Message Chains: callers navigate internals. Expose the operation they need.
- Middle Man: a layer only forwards calls without useful responsibility. Remove it.
- Refused Bequest: inheritance supplies behavior an implementer rejects. Consider composition.

## Project checks

Apply only checks relevant to the changed behavior and selected ticket. Read
exact routes, status codes, numeric bounds, and arithmetic examples from that
ticket rather than treating implementation choices as requirements.

For service and migration changes, trace the complete transaction. Check
control ownership in requests and database constraints, integer overflow,
rollback of counters and deduplication together, replay equivalence, concurrent
updates, lock ordering, and deletion racing with submission. Accepted evidence
and successful retry records must survive restarts and configuration edits.
Check migrations from the prior schema, not only creation of an empty database.

For exports, verify a consistent committed snapshot, deterministic ordering,
exact integer counters, and the agreed CSV contract. Unobserved combinations
must remain distinct from recorded combinations with insufficient evidence.

For reporting changes, check the glossary and ADRs before assessing calculations.
Use independent worked examples for stationary acceptability, exact ties,
unrankable inputs, and shared-population comparisons. Respect the separation
between service persistence and offline reporting.

For tests, prefer the agreed HTTP API with real PostgreSQL and CLI CSV/output
interfaces. Direct SQL ownership-constraint tests are the narrow exception.
Check that assertions establish the requested behavior, including failures and
concurrency outcomes, rather than merely mirroring implementation. Report
verification that was not run separately from verification that failed.

## Prepare review context

Use the PR template to name the exact tracked ticket and parent specification,
summarize acceptance criteria for this change, and record verification and known
gaps. Ensure referenced files are included in the pushed repository. CodeRabbit
cannot read local skill files under a developer's home directory or this chat.

Configuration lives in `.coderabbit.yaml`. The assertive profile requests more
feedback; the criteria above keep that feedback tied to requirements and
concrete defects. Configuration prepares future reviews; it does not itself run
CodeRabbit or establish that the hosted integration is connected.

## Mandatory CodeRabbit completion gate

Check the installed CLI with `coderabbit review --help` and authentication with
`coderabbit auth status` before assuming a PR or remote is needed. Local review
can use a fixed baseline and additional instruction files. Pass this document,
the relevant glossary/ADRs, and only the tickets in scope via the supported
`--config` option. Scope the diff explicitly so reviewing configuration alone
cannot be mistaken for reviewing the implementation.

Record the baseline, reviewed head, command, result, and disposition of findings
in the ticket comments or a review record. Address actionable findings and run
checks appropriate to any fixes before the final commit. A configured service,
a launched command, and a completed review are different states; report the
actual state. If authentication, quota, or another prerequisite blocks review,
report its exact cause and the single action needed to resume. Do not substitute
the local code-review skill for CodeRabbit without saying so.

Every review runs CodeRabbit after local Standards and Spec review and local fixes. Keep the full task baseline fixed. Fix findings, run relevant checks, commit, and rerun until a completed fresh review reports zero findings. The coordinator owns this obligation across delegated work and interruptions. Authentication, quota, and connection failures leave review incomplete.

Use the repository-root commands below:

```sh
python3 scripts/review_gate.py start --base TASK_BASE --config docs/agents/review.md GLOSSARY.md SPEC TICKETS
python3 scripts/review_gate.py run
python3 scripts/review_gate.py check
python3 scripts/review_gate.py install-hook
```

Replace the context placeholders with the actual specification, tickets, and relevant ADRs. Pin scope before local review; the start command refuses to replace an existing scope. Use a new worktree for a new task. The run command always reviews the full committed diff with `--fresh`. Commit all code, documentation, and tracker updates before the final run. Record final completion evidence in the worktree Git directory, not a new tracked commit that would invalidate review.

The checker requires a completed zero-finding result, unchanged review instructions, the same baseline, current tree, and a clean working tree. A later content change requires another run. Run it before final handoff and before marking a PR ready. The pre-push hook runs the same check for each non-deletion revision and rejects revisions other than checked HEAD. Intermediate commits remain allowed.

Install the hook on each clone; existing hook configuration requires explicit integration rather than replacement. Local hooks can be bypassed and are not server-side branch protection. No remote or CI is currently configured; required merge enforcement must be wired when hosting is introduced.
