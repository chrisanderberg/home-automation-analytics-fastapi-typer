# Issue tracker: local Markdown

Specs and tickets live as Markdown files under `.scratch/`.

## Conventions

- One feature per directory: `.scratch/<feature>/`.
- Spec: `.scratch/<feature>/spec.md`.
- Implementation tickets: `.scratch/<feature>/issues/<NN>-<slug>.md`, numbered from `01`, one file per ticket.
- Record triage state near the top as `Status: <label>` using `triage-labels.md`.
- Record dependencies as `Blocked by: <ticket references>` or `None`.
- Append discussion under `## Comments`.

When a skill says to publish to the issue tracker, write the corresponding local file. When it says to fetch a ticket, read the referenced file.

## Wayfinding operations

For `/wayfinder`, keep the map in `.scratch/<effort>/map.md` and one child ticket per file under `issues/`.

- Record `Type:` as `research`, `prototype`, `grilling`, or `task`.
- Record blocking ticket numbers in `Blocked by:`.
- Select the lowest-numbered unresolved, unclaimed ticket whose blockers are resolved.
- Set `Status: claimed` before working on it.
- Append the resolution under `## Answer`, set `Status: resolved`, and link the answer from the map's decisions so far.

## Implementation handoff

For implementation tasks, follow the implement skill and finish the tracker work
before the final handoff:

- Reconcile every acceptance checkbox with the implementation and verification.
  Leave unmet requirements unchecked and explain them under `## Comments`.
- Append a dated completion note with implementation commits, checks actually
  run, separate local-review and CodeRabbit results, and remaining gaps.
- Keep the five triage labels as readiness labels. Determine delivered work from
  acceptance checkboxes and completion notes; do not invent completion labels.
- Include tracker changes in the task's commit. Verify the commit exists and
  inspect the working tree before reporting completion.
- Before final handoff, run the mandatory completion checker described in `review.md`. Commit tracker changes before the final review; keep the resulting clean receipt outside tracked files. An external review blocker means implementation handoff is incomplete.
- End with the implemented scope, verification, commit, remaining blocker if
  any, and one concrete next action. For a blocked action, name the exact
  prerequisite needed to resume it rather than offering a generic continuation.
