# Compute reports from exported evidence

The CLI-only calculation boundary is superseded by [ADR 0005](0005-share-report-calculations-with-web.md); the offline CSV reporting contract remains in effect.

The service owns configuration and persistence of aggregate evidence and exposes CSV exports; the reporting CLI owns CTMC calculations and presentation. This preserves a small data contract and permits reporting from a saved file without a running service, rather than making reporting depend on server-side calculations. Direct CSV downloading by the CLI is optional convenience, not a required coupling.

Each export endpoint is scoped to one control, and its CSV contains only model, condition, variant, and the four evidence counters. Controls are independent comparison domains, so exports do not combine controls or require the CLI to separate their rows.
