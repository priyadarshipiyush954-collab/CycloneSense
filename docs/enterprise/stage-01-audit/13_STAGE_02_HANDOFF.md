# Stage 2 handoff

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

**Status: proposal only.** The audited commit supports a public research dashboard. The next useful milestone is an India monitoring baseline in which an analyst can tell what was observed, who issued a forecast, how recent it is and what happens when a source or model is unavailable. Stage 1 documentation approval does not authorize implementation.

## Recommended scope and evidence for completion

1. **Correct source and availability semantics.** Make unavailable, confirmed-empty, stale, historical replay, experimental inference and example exports distinguishable in every affected response and panel. Exercise a provider outage with a cache and without one. See [frontend](03_FRONTEND_AUDIT.md) and [API](04_BACKEND_API_AUDIT.md).
2. **Define the scientific operating domain.** Agree with the model owner on basin, input age, observation cadence, imputation, fallback and supported lead times. Retain official advisories as attributable source records and label the experimental path independently. Document the difference between RMSE radius and probability coverage. See [ML](05_ML_MODEL_AUDIT.md) and [geospatial](07_GEOSPATIAL_AUDIT.md).
3. **Establish artifact and runtime custody.** Identify an approved trajectory format and a trusted source for each enabled model. Record digests and an explicit wind-availability decision. Prove one chosen runtime builds and starts with the expected assets. Exercise invalid input and unavailable-feature responses. See [security](08_SECURITY_AUDIT.md) and [DevOps](09_DEVOPS_AUDIT.md).
4. **Make the baseline repeatable.** Establish offline tests, real lint, type checks and a smoke test using pinned dependencies. Preserve the five-test Stage 1 result as the initial baseline. See [testing](10_TESTING_BASELINE.md).
5. **Specify one authoritative advisory integration.** Agree on the first Indian source, license, issuer, advisory IDs, issue/valid times, revision and expiry. Design an as-issued replay example before implementing asset assessment. See CS-08 in the [backlog](12_PRIORITIZED_BACKLOG.md).

## Decisions and blockers to resolve

| Open question | Evidence needed | Why it matters |
|---|---|---|
| What configuration and revision actually serve the public URL? | Owner-provided release provenance or separately authorized environment verification. | The static Vercel, Node and full Python profiles offer different features. |
| Who owns Model A and the original dataset manifests? | Verified artifact/hash, original index versions and provenance. | Current checkout lacks the wind file and original CSV contents. Historical metrics cannot establish current serving identity. |
| Which sources may be used commercially? | Source-by-source terms for advisories, tiles, weather, event feeds, coastline and derived outputs. | The repository license does not resolve data redistribution or caching rights. |
| Which forecast uses are acceptable? | Named scientific owner, accepted domain, independent validation design, thresholds for withholding output. | Historic selected-validation scores do not establish safe operational alerts. |
| What is the first customer's decision? | One asset class, required hazard, required lead time, units and definition of actionable exposure. | A port's operating threshold and an insurer's financial-loss model require different evidence. |

The technical backlog orders the first changes by priority and dependency. Tenant-owned assets and one physical exposure calculation belong after source contracts and identity are established. Preserve all existing research artifacts for comparison. Stage 1 ended with documentation only.
