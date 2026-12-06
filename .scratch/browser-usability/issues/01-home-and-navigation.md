# 01: Add Home and connect the browser screens

**What to build:** Give operators a plain entry page and clear routes between
the existing browser screens. See the [browser usability spec](../spec.md).

**Blocked by:** None.

**Status:** ready-for-agent

- [x] Opening the root URL shows Home with links to Reports and Configuration.
- [x] Reports, Configuration, and Backup status each provide a route back to Home.
- [x] Operators can reach Backup status from Configuration and return to Configuration from there.
- [x] Links between Reports and Configuration carry the selected control when applicable.
- [x] Browser tests verify these paths and the selected control in both directions.

## Comments

### 2026-12-05 implementation handoff

Implementation commits: 003675b. 35 browser and backup-status tests passed in the ticket worktree. Integrated mypy and diff checks
passed. Integrated test results are recorded in the final handoff.

Local Standards review: independent reviewer hit a usage limit. Coordinator
review found no documented violations. Local Spec review: clarified the active
control in the no-JavaScript picker after a minor finding.

CodeRabbit final result is recorded by the integration worktree review gate.
