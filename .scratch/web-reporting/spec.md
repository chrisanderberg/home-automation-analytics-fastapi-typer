# Equivalent web reporting

Status: ready-for-agent
Blocked by: None

## Problem Statement

Users can manage definitions and aggregate evidence through the service API, but must export CSV and use the CLI to inspect rankings or compare evaluation variants. They need equivalent browser reports without losing the analytical rules, exact values, diagnostics, and readable presentation already established in the CLI.

## Solution

Add server-rendered reporting pages with control-scoped selection of one evaluation variant or a Before/After pair. Present the compact ranking first, with optional Scores and Evidence tables and visible diagnostics. Bookmarkable URLs reproduce selections; each HTML request reads current evidence consistently. Keep the CLI fully usable offline and share its exact calculations with the service.

## User Stories

1. As a report reader, I want to select a control, so that I inspect its independent comparison domain.
2. As a report reader, I want to choose One variant or Compare variants, so that I can inspect standings or differences.
3. As a report reader, I want explicit variant selections, so that the application does not silently choose my comparison.
4. As a report reader, I want bookmarkable report URLs, so that I can return to the same selections.
5. As a report reader, I want refresh to preserve selections and load current evidence, so that I can update a report deliberately.
6. As a report reader, I want one consistent snapshot across the report, so that compact results, details, and diagnostics agree.
7. As a report reader, I want a model-by-condition grid, so that I can scan one variant's global ranks.
8. As a report reader, I want grid membership based on evidence, so that registered but unobserved definitions do not clutter it.
9. As a report reader, I want missing combinations distinguished from unrankable observations, so that I do not confuse absence with insufficient evidence.
10. As a report reader, I want all applicable unrankability reasons, so that I understand why a combination has no rank.
11. As a report reader, I want one-direction-only observations to retain their rank and warning, so that valid boundary scores remain visible.
12. As a report reader, I want exact score ordering and competition ranks, so that rounding does not invent ties.
13. As a report reader, I want a comparison restricted to combinations rankable in both variants, so that both rankings use the same population.
14. As a report reader, I want the shared-population rule explained, so that differences from standalone ranks make sense.
15. As a report reader, I want Before and After labels without an implied chronology, so that I can compare variants in either direction.
16. As a report reader, I want comparisons sorted by After rank, so that the selected destination's best combinations appear first.
17. As a report reader, I want rank movement expressed as places gained, lost, or unchanged, so that I can interpret changes directly.
18. As a report reader, I want excluded combinations listed separately with affected variants and reasons, so that omissions are accountable.
19. As a report reader, I want available evidence retained for excluded combinations, so that exclusion does not hide observations.
20. As a report reader, I want an explicit empty shared-population state, so that lack of comparable evidence is not presented as agreement.
21. As a report reader, I want optional Scores and Evidence sections, so that I can inspect detail without overwhelming the compact view.
22. As a report reader, I want opening details to keep the original snapshot, so that inspecting a report does not change its results.
23. As a report reader, I want paired variant columns on one row per combination, so that I can compare each metric directly.
24. As a report reader, I want stationary change in percentage points, so that I can distinguish score change from rank movement.
25. As a report reader, I want stationary and observed acceptability labeled separately, so that I do not confuse the ranking score with observed time allocation.
26. As a report reader, I want exact integer counters and six-decimal percentages, so that presentation does not discard precision.
27. As a report reader, I want unavailable values marked N/A, so that they cannot be mistaken for measured zero.
28. As a report reader, I want consistent tied-group midpoint colors on every numeric rank, so that repeated ranks communicate the same population position.
29. As a report reader, I want textual ranks, markers, and explanations independent of color, so that color perception is not required.
30. As a report reader, I want complete identifiers and values on narrow screens, so that resizing does not hide evidence.
31. As a keyboard user, I want usable selectors, disclosures, and scrolling tables, so that I can operate the report without a pointer.
32. As a motion-sensitive reader, I want navigation to respect reduced-motion preferences, so that transitions do not impede use.
33. As a report reader, I want unknown selections distinguished from registered variants with no evidence, so that I know whether to correct a URL or await observations.
34. As an offline CLI user, I want existing commands and output preserved, so that browser reporting does not introduce a server dependency.
35. As a maintainer, I want one exact calculation implementation and public-interface regression coverage, so that CLI and browser results cannot drift unnoticed.

## Implementation Decisions

- Add reporting to the existing FastAPI service, which currently supplies JSON/CSV endpoints and API documentation but no custom browser interface. Definition-management screens are not part of this change.
- Render Jinja HTML and CSS. CSS view transitions and limited JavaScript may enhance navigation; do not require a frontend framework. Serve updated information on HTML requests, including refreshes and selection changes. No background refresh is required.
- Offer a control selector and One variant / Compare variants modes. Use GET URLs to encode selections. Require explicit variant selections and label comparison inputs Before and After. Scope all lookups to the selected control, including URLs supplied directly by users.
- Unknown identifiers produce clear errors. Registered variants without evidence produce empty reports. Distinguish those states from missing combinations, recorded but unrankable combinations, and an empty shared comparison population.
- Extract pure shared Python calculations from the CLI reporting module; retain independent CLI and HTML presentation. Reuse the existing rank-color calculation. ADR 0005 supersedes ADR 0004's CLI-only calculation boundary while retaining the offline CSV contract.
- Read report evidence and resolve selections in one consistent database snapshot per HTML request. Both comparison variants and all rendered sections use that snapshot. No persistence schema change is required by the design.
- Preserve control independence, cumulative evidence without historical windows, overlapping conditions, and external ownership of acceptability and observation eligibility. The ranking unit is a model-condition combination.
- With acceptable and unacceptable holding durations A and U and directional user-initiated transition counts AU and UA, stationary acceptability is UA×A / (AU×U + UA×A). Observed acceptability is A/(A+U) when total duration is positive. Rank by stationary acceptability.
- A combination is unrankable when A=0, U=0, or both transition counts are zero. Preserve every applicable reason and all available evidence. With positive durations, one-direction-only transition evidence remains rankable at 0% or 100%, with a warning and no smoothing.
- Use exact ratios for ordering and ties, competition ranks such as 1,1,3, and deterministic model-then-condition identifier ordering within ties. Display rounding must not create ties. Render percentages to six decimal places and counters as exact integers, including values beyond browser safe-integer precision, without conversion through JavaScript numbers.
- The standalone grid uses models as rows and conditions as columns, taking identifiers from the selected variant's evidence. Rank globally over all rankable combinations in that variant. Use an em dash for absent combinations, a question mark for observed but unrankable combinations, and the existing warning marker on valid one-direction-only ranks.
- Comparison includes only combinations rankable in both variants and recomputes both rankings over that common population. Sort the compact Model / Condition / Before rank / After rank / Movement table by After rank, then model and condition identifiers. Before/After indicates input direction, not chronology. Movement uses competition-rank differences: 3 to 1 is ↑2, loss is ↓, and unchanged is =.
- List excluded combinations separately, identify affected variants and every reason, and retain available scores and evidence. Do not fabricate comparison ranks or changes. Explain that an empty common population is not agreement.
- Put compact visualization first. Use initially collapsed native HTML disclosures for Scores and Evidence. Their contents are rendered in the same response, so opening them makes no evidence request. Keep legends, warnings, and exclusion reasons visible outside disclosures and associate diagnostics with model, condition, and variant.
- Scores contain rank, stationary acceptability, and observed acceptability. Evidence contains both holding durations in milliseconds and both directional user-initiated transition counts. N/A means unavailable, never zero.
- Comparison details use one row per combination and adjacent columns for each metric's variant pair, labeled with actual variant identifiers. Place signed stationary Change (pp), defined as After minus Before, beside the stationary pair. Keep excluded combinations identifiable and separate.
- Color every numeric rank using the established green/yellow/red tied-group midpoint gradient. For population N, competition rank r, and tie-group size k, position is (r−1+k/2)/N. Standalone uses its rankable population; comparison uses the common population with each variant's tie groups calculated independently. Repeated occurrences for a combination and variant match. Singleton and all-tied populations are yellow. Missing, unrankable, and excluded ranks remain neutral; valid warning ranks receive their normal color.
- Explain that colors indicate relative population position, not absolute quality. Do not introduce semantic colors for scores, counters, changes, or movement. Text and markers remain interpretable without color.
- Use complete table borders, bold headers, vertical column dividers, horizontal row dividers, and whitespace separating tables, legends, diagnostics, and details. Keep headings with their tables. Wide tables scroll within their containers, preserving complete values and adjacent metric pairs; use sticky identifying columns where practical. Do not truncate or convert comparisons into cards. Support keyboard interaction and reduced motion.
- Provide HTML report endpoints, not a new supported reporting JSON API. Keep existing service endpoints, evidence export, and offline CLI behavior intact. Update usage and manual verification documentation with the browser workflow and expected markers.

## Testing Decisions

- The user confirmed browser interaction against the real service and disposable PostgreSQL as the highest new test boundary, alongside existing public CLI CSV/input-output regression checks. Prefer these boundaries over testing extracted helpers or template internals.
- Exercise the reporting pages, selection handling, evidence loading, shared calculations, rendering, and disclosures together through browser-visible behavior. Set up definitions and evidence through existing public HTTP interfaces. Reuse the existing isolated real-PostgreSQL fixture approach; never clear persistent development data.
- Existing service tests establish HTTP behavior over real PostgreSQL. Existing CLI view/comparison tests exercise CSV input and rendered output; terminal tests verify actual color associations and narrow output. Preserve that coverage through calculation extraction.
- Use independently calculated examples for scores, exact ties, rounded-but-unequal scores, zero durations, zero transitions, and one-direction-only boundary scores. Assert all applicable diagnostics and exact large integer rendering.
- Verify the population example where standalone A ranks Z/X/Y at 90/80/60% and B has only X/Y at 80/60%: comparison ranks X/Y 1/2 in both variants with no movement and excludes Z for absence from B.
- Check tied-group color examples for N=4: unique ranks sample 12.5/37.5/62.5/87.5%; two tied pairs sample 25/75%; ranks 1,1,1,4 sample 37.5/87.5%; ranks 1,2,2,2 sample 12.5/62.5%; all tied and singleton sample 50%. Assert each color's model/condition/variant association in compact and detail views, not just an unordered color collection.
- Verify control isolation, bookmark restoration, explicit selections, refresh, unknown identifiers, empty variants, missing cells, unrankable evidence, exclusions, and empty shared populations. Confirm refresh reads new evidence while opening pre-rendered details retains the existing snapshot. Test consistency when evidence changes around a report request through observable report results.
- Verify paired headers, signed percentage-point change, rank movement, full identifiers and numbers, and visible diagnostics. Cover desktop and narrow viewports, keyboard selection/disclosure/scrolling, and reduced motion. Preserve existing Unicode CLI coverage without broadening the service's identifier contract.
- Visually inspect representative desktop and narrow reports for readability and layout associations. Browser automation and visual inspection complement each other; neither substitutes for exact analytical assertions.
- Run relevant CLI/service regressions and strict type checks. Record checks actually run and distinguish local review from any requested CodeRabbit execution. This specification does not claim implementation validation has occurred.

## Out of Scope

- Definition-management browser screens, real-home integration, deployment redesign, and unrelated service changes.
- New analytics, historical time-window selection, confidence estimates, convergence verdicts, absolute-quality thresholds, smoothing, or changes to evidence meaning.
- Inclusion of registered-but-unobserved definitions as standalone grid rows or columns.
- A reporting JSON API, browser-side score calculations, frontend frameworks, polling, HTMX/WebSocket live updates, or live-update infrastructure.
- Removal of offline CLI reporting, restoration of obsolete CLI forms, or calculated-report CSV output. Evidence CSV remains supported.
- New identifier/display-name rules, persisted report snapshots, or speculative schema changes.

## Further Notes

The approved interview decisions are recorded in the [design notes](../web-reporting-design.md); the [handoff](../web-reporting-handoff.md) supplies the reporting baseline and earlier requirement history. The baseline is the report-formatting commit `2f320a449c3a20dee88a4200ddb11228825a6a67`; implementations must include those CLI changes rather than assuming they exist on main.

Q1–Q10 were accepted, and the user's invocation of to-spec authorized synthesis. Browser and CLI test boundaries were already explicitly confirmed in Q10. Endpoint spelling, browser test tooling, and internal module names are implementation choices within the contracts above.

This is the specification only. Ticket creation and implementation remain separate workflow steps.
