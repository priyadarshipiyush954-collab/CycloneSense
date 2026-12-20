# Verification and limits

[Stage 8 CI](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50594511377) passed all four jobs. [Integrated pilot CI](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50596198937) passed on feature head 869f1ca57de9ce6ae73f8487c2bf6e3b0767a929. Earlier failures identified a future retry due time in a fixture, a missing tenant bind in a report query and an ambiguous browser selector. All three were corrected and rerun.

## Executed checks

- npm run quality ran ESLint, TypeScript, production build and 86 web tests. Six component, six keyboard, six accessibility, 15 offline browser scenarios and 18 workspace viewport scans passed. All five negative controls rejected broken fixtures. Contrast, label matching, screen readers and focus behaviour still need manual review.
- The [Python job](../../../.github/workflows/ci.yml) ran scripts/check_trajectory.py and the ten-file pytest selection with -k "not real_model_a_checkpoint". 218 passed with five warnings. One real Model A test was deliberately deselected. The Linux symlink test also passed independently and overlaps those results.
- bash scripts/check_enterprise.sh installed no training stack. The job used hash-locked profiles and pip check, migrated to 004, seeded an existing site, upgraded twice to head and verified preservation. The automated migration sentinel is a site. A populated production restore has not been rehearsed.
- python -m pytest -s -q tests/enterprise/check_*.py --tb=short passed 32 tests including the previous 25, with two warnings. Tests exercise isolated OIDC, signatures, rotation, session expiry, CSRF, invitation expiry and reuse, revocation, API-key scope and verifier storage, concurrent limits, RLS, source supersession, isolated delivery, SSRF rejection, retries and signed payloads. Eight concurrent key creation requests with capacity two gave two successes and six denials. Ten attempts at a three-request bucket admitted three. Eight concurrent evaluations produced one new event. Four parallel report submissions completed. Repeated tenant reads did not leak records.
- PDF extraction with pypdf and CSV parsing checked classification, timestamps, checksum and authorization. Historical CSV contained 36 GAJA records. Chromium exercised synthetic sign-in, profile editing, asset registration, historical and experimental screening, rule creation, evaluation, inbox acknowledgement, PDF and CSV downloads, usage, machine access, revocation and audit. Both worker and enterprise restart checks passed.
- bash scripts/check_containers.sh passed 16 container browser cases including 15 repetitions. Counts overlap across jobs and are not summed.

## Single-run observations

GitHub-hosted Ubuntu 24.04, Python 3.12.14, Node 24.20.0, Chromium-compatible Chrome, disposable PostgreSQL/PostGIS Compose services. Each timing is one sample or one concurrent burst.

| Measurement | Result |
|---|---:|
| Enterprise image and worker image, each | 232,005,553 bytes |
| Compose web and enterprise readiness together | 15.776 s |
| Signed user / scoped key asset list | 8.95 / 12.50 ms |
| Eight screening evaluations together | 89.66 ms |
| Four simultaneous worker ticks, one claimed | 58.89 ms |
| Screening PDF / CSV generation requests | 22.55 / 14.64 ms |
| Main JS raw / gzip | 445.77 / 137.57 kB |
| CSS raw / gzip | 51.98 / 15.27 kB |

Timings include request overhead where applicable. These results provide no production capacity guarantee.

## Scientific boundary

The /api/v1/approvals matrix records nine capabilities with unknown approval owners and no operational grants. Two held-out storms gave 179.53 km mean position error for the GRU and 181.81 km for constant velocity. Overlapping historical windows cannot demonstrate independent operational skill. The archived 16.424 kt Model A result is arithmetic over old predictions. The checkpoint remains unavailable. Unknown feed counts, stale data and missing hazards retain their original meanings. No screening threshold represents damage, safety, physical exposure or financial loss.
