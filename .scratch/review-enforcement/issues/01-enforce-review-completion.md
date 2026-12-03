# 01: Enforce complete review before handoff and push

Status: ready-for-agent
Blocked by: None

- [x] Shared review skill requires local review followed by CodeRabbit until a completed zero-finding result.
- [x] Implementation skills, global navigation, and repository handoff point to the completion gate.
- [x] Portable command pins baseline/context and checks completed output, current tree, and unchanged context.
- [x] Missing, interrupted, failed, finding-bearing, and stale reviews block completion.
- [x] Pre-push hook checks reviewed HEAD; intermediate commits remain allowed and existing hook configuration is preserved.
- [x] Command-level tests verify success and failure paths.

## Comments

- 2026-12-03: Ten command tests and targeted mypy passed. Shared skill updates are local environment changes outside this repository; portable runner and hook templates are bundled with the shared code-review skill. Final local review and actual CodeRabbit completion evidence are recorded outside tracked content so final review does not invalidate itself. Implementation is not handed off as complete until that evidence check passes.

- 2026-12-03: Local Standards and Spec reviews each identified the same medium-severity default-hook preservation issue. Installer now refuses to displace executable default hooks; the command regression passes. Targeted mypy passes. Mandatory CodeRabbit stage follows on the committed change; final receipt remains outside tracked files.
