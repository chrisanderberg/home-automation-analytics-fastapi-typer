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
