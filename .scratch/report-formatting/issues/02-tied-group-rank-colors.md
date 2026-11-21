# 02: Color every rank by its tied-group midpoint

**What to build:** Color every numeric rank in view and compare using the midpoint of its exact-score tied group's occupied population slots. Use a green–yellow–red gradient consistently across compact and detailed tables while preserving neutral unavailable ranks and plain redirected output.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Use explicit gradient stops at green for position 0, yellow for 0.5, and red for 1. Intermediate samples follow these stops rather than blending green directly into red.
- [ ] For population size N, competition rank r, and tied-group size k, sample at (r−1+k/2)/N. All group members receive the same color. Preserve existing exact-score ties and displayed competition ranks.
- [ ] Confirm the four-combination examples: ranks 1,2,3,4 sample at 12.5%,37.5%,62.5%,87.5%; ranks 1,1,3,3 at 25% and 75%; ranks 1,1,1,4 at 37.5% and 87.5%; ranks 1,2,2,2 at 12.5% and 62.5%.
- [ ] All-tied and single-combination populations sample at 50% and appear yellow. Empty populations require no color calculation and retain their explanatory output.
- [ ] View derives colors from all rankable combinations in the selected variant, not individual conditions, rendered column groups, or row order.
- [ ] Compare derives colors only from the shared rankable population, grouping each variant independently. Equal displayed ranks may have different colors between variants when group sizes differ.
- [ ] Apply colors to every numeric rank: the view grid, view detail ranks, compact comparison BEFORE/AFTER ranks, and comparison detail ranks. Repeated ranks for the same combination and variant within a report match; splitting tables does not recalculate colors.
- [ ] Missing, unrankable, and excluded comparison ranks remain neutral. Eligible one-direction-only evidence retains its rank color and existing warning.
- [ ] Scores, counters, differences, movement indicators, and warnings gain no new semantic color rules. Color represents relative group position, not average score, absolute quality, or confidence.
- [ ] Respect terminal color availability and keep output understandable without color. Redirection contains no color escapes even when color-forcing environment variables are set.
- [ ] Preserve table style and spacing currently implemented, narrow-width grouping, complete Unicode labels and values, commands, validation, exact arithmetic, ordering, and offline behavior.
- [ ] Update legends, current usage, and manual-testing instructions to explain midpoint colors and the confirmed tie cases, including legitimate standalone-versus-comparison differences.
- [ ] Terminal-capable public CLI tests verify actual rank-cell colors for the confirmed examples, singleton/all-tied/empty cases, distinct tie patterns between variants, shared-population exclusions, and matching compact/detail/split-table colors. Retain exact-tie and forced-color redirection regressions.
- [ ] Retain export-to-report and offline-repeatability checks, adapting observable-output assertions as needed. Manually inspect both commands with and without details at ordinary and narrow widths to confirm the gradient and all rank locations.

## Validation and scope

Follow the approved report-formatting specification. Use the already approved CLI input/output seam and independent worked examples rather than calling a private color function or recomputing expectations using production logic. Use terminal-capable execution for color behavior and separate redirected-output checks for plain text.

A standalone view and comparison can differ because their ranking populations differ. Unrankable or excluded records never inflate N. The worst or best finite group need not sample an exact endpoint shade. Exact terminal-compatible shades are implementation choices, but the midpoint must visibly be yellow.

This ticket is independently deliverable. It does not require boxed-table conversion, but must preserve that work if ticket 01 has landed. Share the color rule across renderers where appropriate without adding commands or a new output format.

## Comments

### 2026-11-21: Approved breakdown

Published through to-tickets after user approval. Sequential implementation is recommended because both tickets touch rendering code. Implementation has not started.
