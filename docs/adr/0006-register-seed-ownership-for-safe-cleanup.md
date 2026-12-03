# Register seed ownership for safe cleanup

Repeatable browser and offline CLI examples use one deterministic scenario collection, with versioned identities and stable observation keys; the service persists each loaded scenario's version, content fingerprint, and owned controls so ownership survives loss of local seed files. Registration and initial control creation are atomic and cannot adopt existing controls; reruns resume partial work only when existing definitions, evidence, and observation submissions match the manifest. Explicit scenario cleanup extends the existing protection against deleting evidence-backed controls only for verified seed-owned data, checking and deleting in one transaction and refusing altered data without a force option, at the cost of persistent seed metadata and a dedicated service lifecycle contract; ordinary startup and ordinary deletion behavior remain unchanged.


Nonce-only storage replaces saved observation contents. Verification checks owned
definitions, the accepted nonce set and its definition scopes, and aggregate
evidence against expected totals derived from the deterministic synthetic
manifest for accepted nonces. Partial loads can resume only when those checks
agree; unknown nonces, altered scopes, or altered totals block cleanup and
resume. Seed manifests describe synthetic fixtures, not received observations.
No submitted counters or fingerprints are saved in nonce records. This cannot
distinguish different submissions that produce the same verified aggregate and
nonce scopes; cleanup still requires registered ownership and an exact aggregate
match while holding the control locks.
