# 02: Choose and submit a report in one step

**What to build:** Let operators choose the control and all evaluation variants
needed for a report or comparison on one page. See the
[browser usability spec](../spec.md).

**Blocked by:** None.

**Status:** ready-for-agent

- [ ] Both report modes are available on first opening Reports.
- [ ] Single mode lets the operator choose a control and one evaluation variant in one form.
- [ ] Compare mode lets the operator choose a control and the Before and After evaluation variants in one form.
- [ ] Changing controls updates the available evaluation variants and clears prior variant selections without navigating.
- [ ] Switching modes preserves the chosen control.
- [ ] Each form submits once using the existing GET query parameters. Reopening the resulting URL restores the selected control, mode, evaluation variants, and result.
- [ ] The server continues to validate that each evaluation variant belongs to the selected control.
- [ ] Browser tests verify both workflows using controls with different evaluation variants.

## Comments
