# 04: Backup and restore through a configured directory

**What to build:** Operators can create a complete database backup in a configured directory and restore it into a separate empty deployment.

**Blocked by:** 01: Nonce-only duplicate protection.

**Status:** ready-for-agent

## Acceptance criteria

- [ ] Provide documented backup and restore commands using a configured directory. Do not inspect or constrain the underlying disk, partition, mount, NAS, cloud storage, or removable medium.
- [ ] Create a consistent complete application-database backup, including definitions, aggregate evidence, nonce protection, seed ownership, reservations, and any persistent application summaries present.
- [ ] Failed backup attempts do not appear as usable recovery artifacts or displace a successful recovery point. Report failures without exposing credentials or submitted payloads.
- [ ] Restore into a separate empty deployment and document any deployment configuration supplied separately; do not embed real credentials in tracked files.
- [ ] Verify restored definitions, aggregate exports, replay protection, ownership, and reservations, then demonstrate continued aggregate collection. Final integrated verification also covers ingestion summaries introduced by ticket 03.
- [ ] Exercise actual commands against real PostgreSQL and a temporary backup directory, including an unwritable or unavailable destination and successful recovery. No separate physical storage device is required.
- [ ] Inspect backup contents through restoration or equivalent artifact checks to establish absence of prohibited submission counters and fingerprints. Do not add legacy restore compatibility.

## Context

Parent specification: Real-data trial readiness. Apply its aggregate-only boundaries and the approved browser/HTTP, packaged-command, and narrow persisted-artifact/service-output testing seams. This is an unused prototype, not a legacy-data migration.

## Comments

- 2026-12-02: Published from the user-approved six-ticket breakdown. Implementation has not started.
