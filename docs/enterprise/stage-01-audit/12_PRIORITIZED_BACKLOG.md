# Prioritized engineering backlog

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

Priorities: P0 blocks correctness, safety or security; P1 is needed for a reliable MVP; P2 follows the MVP foundation; P3 is future expansion. Complexity is relative engineering effort, not a duration estimate. Stage assignments are proposals only.

## Top ten

| ID / priority / size | Task and supporting evidence | Acceptance criteria | Dependency / proposed stage |
|---|---|---|---|
| CS-01 / P0 / M | Distinguish outage from zero storms in every panel. `src/App.tsx` maps absent feed data to an empty list; `server/gdacs.ts` already provides availability. | Fixtures cover loading, unavailable, stale, successful-empty and successful-nonempty feeds. Only confirmed empty data renders a confirmed zero. A cached count always carries its timestamp and stale label. | GDACS contract / 2 |
| CS-02 / P0 / M | Correct heuristic field names, demo exports and health claims. `app/main.py:42–76,165–174` returns pseudo-physical values or example geometry. | Responses identify method, provenance, units and demo status. No unsupported measured temperature, learned saliency, hardware or storm-specific export claim survives a fixture review. Version any incompatible API change. | Public field inventory / 2 |
| CS-03 / P0 / M | Define eligible inputs and domain for the experimental trajectory. `app/trajectory.py:369–393,733–766` accepts imputed inputs and chooses the available model. | Approved contract declares supported basin, input age/cadence and missing-field behavior. Test out-of-domain, stale, padded, imputed and fallback cases. Empirical radii carry their meaning at each lead. | Model owner and validation record / 2 |
| CS-04 / P0 / M | Establish model artifact custody. Wind weights absent; torch fallback has unrestricted deserialization (`ml/trajectory_model.py:194`). | Each approved artifact has provenance, digest, format and supported runtime. Mismatched, missing and unsupported artifacts produce explicit safe outcomes before unsafe loading. | Artifact custodian / 2 |
| CS-05 / P0 / M | Bound resource use at all prediction entry points. Pattern upload reads before checking length; Python lacks Vercel's list cap (`app/main.py:69–75`, `app/schemas.py:78`). | Test agreed byte, pixel, observation, timeout and concurrency limits at direct and proxied entry points. Over-limit requests are rejected before expensive work. | Runtime profile / 2 |
| CS-06 / P1 / M | Make one monitored deployment profile reproducible. Python and Node packaging risks are documented in [DevOps audit](09_DEVOPS_AUDIT.md). | Clean build and startup using versioned inputs. Offline smoke checks establish health, trajectory runtime and the declared wind capability. Record image and artifact digests. | CS-04 / 2 |
| CS-07 / P1 / M | Gate releases on real checks. Root lint is an echo and CI omits test suites (`package.json`, `.github/workflows/ci.yml`). | CI enforces real lint, type checks, appropriate offline Python/TS suites and an image smoke test. A deliberately failing test or missing required file fails the gate. | CS-06 and resolved dependencies / 2 |
| CS-08 / P1 / L | Design and ingest one authorized Indian advisory feed. Current UI links to IMD (`src/App.tsx:256,517`). | Record issuer, advisory ID, issue/valid times, expiry, revision, geometry and redistribution terms. Replay fixtures for a revision and an expiry without replacing either with a model forecast. | Provider access and rights / 2 design, 3 implementation |
| CS-09 / P1 / L | Establish tenant-scoped point asset import. No asset store or tenant model in current API. | Authenticate callers, authorize imports, validate coordinates, store indexed geometry and prove cross-tenant reads/writes are denied. | Identity decision and spatial schema / 3 |
| CS-10 / P1 / L | Deliver one attributable physical exposure query. Map currently displays proximity and model paths (`src/LiveMap.tsx`, `app/trajectory.py:202`). | Historical fixture reproduces intersection for a versioned asset and authorized hazard footprint. Return source revision, units and validity; explicitly represent unavailable hazard data. | CS-08, CS-09 and appropriate hazard geometry / 3 |

## Later work

| ID / priority / size | Task and evidence | Acceptance criteria | Dependency / proposed stage |
|---|---|---|---|
| CS-11 / P2 / M | Add asset alert delivery; current GDACS levels are display data (`src/App.tsx`). | Duplicate assessments send one notification per rule and event. Record attempts, failures and acknowledgements. | CS-10 / post-MVP |
| CS-12 / P2 / M | Generate assessment reports; current bulletin is a template (`app/main.py:173–174`). | An exported report identifies asset, hazard, issue/valid times and assessment version. Historical regeneration yields the same inputs. | CS-10 / post-MVP |
| CS-13 / P2 / L | Evaluate severe-storm performance independently; only two C5 training images in archived Model A rows. | Freeze a storm-disjoint protocol and independently sourced labels. Report sample counts, per-storm and per-lead results and uncertainty, or document insufficient coverage. | CS-04 and verified manifests / post-MVP |
| CS-14 / P2 / M | Measure mobile map and accessibility; current evidence is source-only (`src/LiveMap.tsx:19–42`, `src/styles.css:169–185`). | Record keyboard, screen-reader and mobile playback checks against agreed usability/performance targets. Verify any fixes with the same scenarios. | CS-06 / post-MVP |
| CS-15 / P3 / XL | Assess disruption or loss only where outcomes exist; current engine provides coastal proximity (`app/trajectory.py:202–219`). | Validate against independent outcomes for a defined asset class. Publish limits and calibration evidence before exposing a quantitative loss or probability. | CS-10 and licensed vulnerability/outcome data / future |
