# Mandatory review completion

Status: ready-for-agent
Blocked by: None

Require CodeRabbit after local Standards and Spec review for every review and implementation handoff. Fix valid findings, validate changes, and rerun against the fixed full baseline until CodeRabbit completes with zero findings. External failures leave review incomplete.

Apply the workflow in shared skills and global navigation, with repository-specific criteria in the existing review guide. Add a portable runner and evidence checker, pin scope, invalidate results when reviewed content changes, and install a pre-push hook. Intermediate local commits remain allowed; no blanket network pre-commit requirement. Preserve existing hook configuration. The coordinator owns final integrated review across delegates and interruptions.

Test at the command boundary with a controlled external-review executable, using disposable Git repositories. Real CodeRabbit must review the actual change after local review. Local hooks are an accidental-omission guard, not tamper-proof server protection; required hosted checks remain future hosting setup.
