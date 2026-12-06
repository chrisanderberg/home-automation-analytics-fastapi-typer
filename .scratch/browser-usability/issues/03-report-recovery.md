# 03: Recover from empty states and stale report links

**What to build:** Give operators an actionable next step when report
definitions are missing or bookmarked selections are unavailable. See the
[browser usability spec](../spec.md).

**Blocked by:** [02: Choose and submit a report in one step](02-single-submit-report-picker.md).

**Status:** ready-for-agent

- [x] Reports explains when there are no controls and links to Configuration.
- [x] When the chosen control has no evaluation variants, Reports explains why submission is unavailable and links to Configuration for that control.
- [x] Report links with unavailable controls or evaluation variants show an error and leave the picker usable so the operator can submit corrected selections in place.
- [x] A valid evaluation variant without evidence still shows the existing no-evidence result, distinct from an unavailable evaluation variant.
- [x] Browser tests verify the empty states, correction of a stale link, and the no-evidence result.

## Comments

### 2026-12-05 implementation handoff

Implementation commits: 5af9fcd. Eight targeted browser cases passed in the recovery worktree. One keyboard-layout assertion in its full run also failed on the preceding revision and passed on the recovery commit in isolation. Integrated mypy and diff checks
passed. Integrated test results are recorded in the final handoff.

Local Standards review: independent reviewer hit a usage limit. Coordinator
review found no documented violations. Local Spec review: clarified the active
control in the no-JavaScript picker after a minor finding.

CodeRabbit final result is recorded by the integration worktree review gate.
