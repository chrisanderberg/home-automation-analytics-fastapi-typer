# 02: Choose and submit a report in one step

**What to build:** Let operators choose the control and all evaluation variants
needed for a report or comparison on one page. See the
[browser usability spec](../spec.md).

**Blocked by:** None.

**Status:** ready-for-agent

- [x] Both report modes are available on first opening Reports.
- [x] Single mode lets the operator choose a control and one evaluation variant in one form.
- [x] Compare mode lets the operator choose a control and the Before and After evaluation variants in one form.
- [x] Changing controls updates the available evaluation variants and clears prior variant selections without navigating.
- [x] Switching modes preserves the chosen control.
- [x] Each form submits once using the existing GET query parameters. Reopening the resulting URL restores the selected control, mode, evaluation variants, and result.
- [x] The server continues to validate that each evaluation variant belongs to the selected control.
- [x] Browser tests verify both workflows using controls with different evaluation variants.

## Comments

### 2026-12-05 implementation handoff

Implementation commits: 8a3eb9f, 8d62a32. 252 tests passed in the picker worktree. Integrated mypy and diff checks
passed. Integrated test results are recorded in the final handoff.

Local Standards review: independent reviewer hit a usage limit. Coordinator
review found no documented violations. Local Spec review: clarified the active
control in the no-JavaScript picker after a minor finding.

CodeRabbit final result is recorded by the integration worktree review gate.
