# Engineering verification

[Stage 6](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50591582664) passed after correcting the expected count from 392 to 304 using the actual window lengths. [Spatial integration](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50592097463) and [UI integration](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50592428910) passed. [Expanded verification](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50592736945) covers expiry, rollback and split exclusions.

GitHub Actions Ubuntu 24.04, Python 3.12.14, Node 24.20.0 and Chrome. Commands in [.github/workflows/ci.yml](../../../.github/workflows/ci.yml) use locked dependencies. Results overlap across jobs.

- npm run quality ran lint, type checking, production build, 86 web tests, six component, six accessibility and six keyboard cases, 15 offline browser cases, 18 workspace viewport scans and five expected negative controls. Automated checks leave contrast and label matching for manual review.
- python -m pytest with the workflow's explicit ten-file selection passed 218 with five warnings. One real Model A test deliberately deselected. Linux test_link_escape also passed explicitly and overlaps the suite.
- bash scripts/check_enterprise.sh ran Alembic twice, Compose, byte-identical evaluation, preflight, pytest and Chromium create and restart. At 38356e8c64477253d1621284d9e0172010d25319 the expanded run passed 25 enterprise tests with one warning, including the original 18. Checks include signed tokens, role denials, mixed tenant pooled reads, prediction isolation, RLS with no context, foreign asset denial, concurrent assessments, snapshot and asset supersession, expired feed, rollback and no synthetic substitution. Browser checks include historical and replay screening, 390 px overflow, saved replay recovery, Forecast Lab and Research.
- bash scripts/check_containers.sh exercised API health and restart plus 16 browser cases including 15 repeated scenarios. No image publication.

Numerical references in tests/enterprise/check_spatial.py use WGS84 equatorial arc 111.319491 km (0.01 m tolerance), one longitude degree at 80°N 19.39325 km (1 m), and perpendicular meridional separation 110.5744 km (2 m). Threshold probes straddle the equatorial arc. Dateline and gap checks reject the wrong long path or an interpolated gap.

## Single-run measurements

[Batch 2 reference](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49738040687) versus the UI integration run above. Docker inspect sizes in bytes. Different hosted runners and revisions limit attribution.

| Observation | Batch 2 | Batch 3 UI run |
|---|---:|---:|
| Enterprise image | Unrecorded here | 200,916,965 |
| Research image | 1,111,877,356 | 1,111,879,854 |
| Research health probes, seconds | 1.030 / 2.285 | 1.032 / 2.537 |
| Main JS, kB raw / gzip | 423.67 / 131.23 | 431.08 / 133.65 |

Compose web and enterprise readiness together took 15.675 s. A four-fix replay POST took 86.8 ms and a 36-point historical screening POST took 16.44 ms. These include HTTP, authentication and persistence. No isolated kernel timing, capacity or service target is implied. Engineering checks establish neither scientific validity nor production readiness.
