# 02: Browse a single variant's compact report

Status: ready-for-agent
Blocked by: 01: Extract shared calculations while preserving offline reporting.

**What to build:** Let readers select a control and evaluation variant and inspect a compact, server-rendered ranking grid with complete diagnostics. The parent is the web reporting specification in this feature directory.

- [ ] Serve Jinja reporting pages in the existing service with a control selector and explicit variant selection. Encode selections in bookmarkable GET URLs and preserve them on refresh.
- [ ] Read selections and evidence from a consistent database snapshot for each HTML report request. Fresh requests reflect newly committed evidence; there is no polling or background refresh.
- [ ] Scope every selection and evidence lookup to one control, including directly entered URLs. Distinguish unknown identifiers from registered variants without evidence, and present clear errors or empty states accordingly.
- [ ] Render models as rows and conditions as columns, using identifiers represented in the selected variant's evidence rather than all registered definitions. Rank globally across all rankable combinations in that variant.
- [ ] Display an em dash for missing combinations, a question mark for observed but unrankable evidence, and the existing warning marker beside valid one-direction-only ranks. Display every applicable reason associated with model, condition, and variant.
- [ ] Color every numeric rank with the shared tied-group midpoint rule. Missing/unrankable cells stay neutral, warning ranks stay colored, and the legend explains relative position rather than absolute quality.
- [ ] Keep legends and diagnostics visible. Use bordered tables, bold headers, row and column dividers, attached headings, and clear section spacing. Preserve complete identifiers and values with container scrolling and practical sticky identifying columns.
- [ ] Support keyboard selection and table scrolling. Respect reduced motion for CSS view transitions; limited JavaScript may enhance navigation without a frontend framework or a reporting JSON API.
- [ ] Establish browser tests against the real service and isolated disposable PostgreSQL, with definitions/evidence prepared through public HTTP interfaces. Cover selection, bookmark restoration, refresh, control isolation, empty/error states, marker meanings, exact ties, warning ranks, and identity-specific color associations.
- [ ] Inspect desktop and narrow presentation and update usage/manual verification instructions for the delivered page. Preserve existing service and CLI behavior and run relevant regressions and type checks.
- [ ] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

Scores and Evidence disclosure sections belong to ticket 03. Comparison behavior belongs to ticket 04; this slice must be independently usable without unfinished comparison controls.
