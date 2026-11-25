# 03: Inspect single-variant scores and evidence

Status: ready-for-agent
Blocked by: 02: Browse a single variant's compact report.

**What to build:** Let readers expand score and evidence tables beneath a single-variant grid without changing the report snapshot. The parent is the web reporting specification in this feature directory.

- [ ] Place initially collapsed native Scores and Evidence disclosures after the compact report. Render their contents in the original report response from the same snapshot; opening either disclosure makes no evidence request.
- [ ] Scores show model/condition identity, rank, stationary acceptability, and observed acceptability. Evidence shows model/condition identity, both holding durations in milliseconds, and both directional user-initiated transition counts.
- [ ] Preserve recorded unrankable combinations and their available metrics; represent unavailable values as N/A rather than zero or fabricated ranks. Do not create observations for absent combinations.
- [ ] Render percentages with six decimal places and counters as exact integers, including values beyond JavaScript safe-integer precision. Do not route these values through browser numeric conversion.
- [ ] Every numeric detail rank matches its compact grid rank and color by model, condition, and variant. Keep warning ranks colored and unavailable ranks neutral.
- [ ] Keep legends, warnings, and all reasons visible outside disclosures and clearly associated with the affected combination and variant.
- [ ] Use the established bordered table presentation and spacing; preserve complete long identifiers and values on narrow screens with horizontal scrolling. Disclosures and tables are keyboard usable.
- [ ] Browser tests verify content, exact large counters, percentages, N/A versus zero, marker/reason associations, and compact/detail rank-color consistency. Update evidence through the public API between page load and disclosure opening to prove details retain the original snapshot; refresh must then show current evidence.
- [ ] Visually inspect desktop/narrow disclosures, update manual verification and usage instructions, and run relevant CLI/service regressions and type checks.
- [ ] Complete the repository implementation handoff with reconciled criteria, dated verification and review results, implementation commit, and remaining gaps.

## Comments

This ticket can proceed independently of compact comparison work once ticket 02 is complete.
