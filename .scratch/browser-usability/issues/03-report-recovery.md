# 03: Recover from empty states and stale report links

**What to build:** Give operators an actionable next step when report
definitions are missing or bookmarked selections are unavailable. See the
[browser usability spec](../spec.md).

**Blocked by:** [02: Choose and submit a report in one step](02-single-submit-report-picker.md).

**Status:** ready-for-agent

- [ ] Reports explains when there are no controls and links to Configuration.
- [ ] When the chosen control has no evaluation variants, Reports explains why submission is unavailable and links to Configuration for that control.
- [ ] Report links with unavailable controls or evaluation variants show an error and leave the picker usable so the operator can submit corrected selections in place.
- [ ] A valid evaluation variant without evidence still shows the existing no-evidence result, distinct from an unavailable evaluation variant.
- [ ] Browser tests verify the empty states, correction of a stale link, and the no-evidence result.

## Comments
