# Web reporting design interview

Design discussion only; not an approved specification or implementation ticket.

## Settled decisions

Confirmed 2026-11-24, Q1–Q5:

- Preserve existing analytical behavior, populations, markers, precision, paired comparison columns, and rank colors. Adapt navigation and layout for the browser. Include both compact views and optional score/evidence details; no new analytics, historical filters, or confidence claims.
- Use the selected variant's evidence to determine grid membership. Registered definitions without evidence do not add rows or columns. Distinguish an empty variant, missing combinations, and observed-but-unrankable evidence.
- Serve fresh report HTML on requests, including refreshes and selection changes. Render compact results, details, and diagnostics from the same snapshot. Use Jinja templates and CSS view transitions, with limited JavaScript where useful; no frontend framework or live updates in this scope. HTMX/WebSockets are possible future work, not a commitment.
- Add reporting pages and control/variant selection only; definition management remains through the existing API.
- Extract shared pure Python calculations for the server and offline CLI, reuse rank colors, and read both comparison variants from one consistent database snapshot. See ADR 0005.

Confirmed 2026-11-24, Q6–Q10:

- Offer a control selector followed by One variant and Compare variants modes. Store report selections in bookmarkable GET URLs, require explicit variant selections, and label comparison inputs Before and After. Preserve selections on refresh. Unknown identifiers produce clear errors; registered variants without evidence produce empty reports.
- Serve HTML reporting pages without adding a separate supported reporting JSON API. Render exact counters and calculated percentages directly in Jinja without browser numeric conversion.
- Include initially collapsed Scores and Evidence sections using native HTML disclosure controls. Render their contents from the compact report's snapshot; opening them does not request new evidence. Keep legends, warnings, and exclusion reasons visible outside the collapsed sections.
- Let wide tables scroll horizontally within their own containers. Preserve paired variant columns and complete values, use clear borders, row dividers, bold headers, and generous section spacing, and use sticky identifying columns where practical. Do not truncate values or convert comparisons into cards. Respect reduced-motion preferences for view transitions.
- Verify browser behavior against the real service and disposable PostgreSQL, alongside existing CLI regression checks. Cover selection and refresh, detail disclosure, empty/error states, exact large counters, narrow layouts, keyboard operation, and rank colors tied to the correct combination and variant. Visually inspect representative desktop and narrow reports.

## Specification handoff

The user accepted Q1–Q10 and invoked to-spec, authorizing synthesis into the [web reporting specification](web-reporting/spec.md). No implementation tickets or implementation have been created.
