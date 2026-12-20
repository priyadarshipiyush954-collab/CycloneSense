# Batch 4 implementation

[Draft PR 65](https://github.com/priyadarshipiyush954-collab/CycloneSense/pull/65) starts at b11935cb1496205a6f33138794087971429d14d0, the verified merge of Batch 3. The feature branch has its own Vercel exclusion. The Render job requires main, the publication workflow only runs on main, release tags or manual dispatch, and GitHub Pages was disabled. No deployment or publication was requested.

Stage 8 adds same-origin OIDC sessions alongside signed API access, organization administration, simulated plans, metered machine credentials and audit. Stage 9 adds evidence-backed proximity rules, lifecycle history, isolated notifications, scheduled fixture processing and frozen PDF and CSV downloads. Both extend the existing enterprise process and PostgreSQL. A separate optional worker reuses the enterprise image. No new cloud service or GPU dependency.

## Review map

- [Identity and SaaS](01_IDENTITY_SAAS_AND_TENANT_SECURITY.md) covers migration 005, membership, key scope and usage limits.
- [Automation](02_ALERTS_NOTIFICATIONS_AND_AUTOMATION.md) covers migration 006, alert provenance, delivery and worker recovery.
- [API and reports](03_REPORTING_API_AND_FRONTEND_INTEGRATION.md) lists routes, data boundaries and user workflows.
- [Verification](04_TEST_RESULTS_AND_SCIENTIFIC_LIMITATIONS.md) records measured results, failures corrected and remaining scientific limits.
- [Handoff](05_STAGE_10_11_12_HANDOFF.md) describes recovery and independent review before any operational use.

See the [README](../../../README.md) for isolated setup. Production identity, data rights, operational alerting and scientific eligibility require external review.
