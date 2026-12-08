# Enterprise architecture decision brief

**Status: proposed design.** Base revision `1525c33839f9683d673f2d303ae38976678502f6` includes the 14 Stage 1 reports. Application evidence is from `987261d1860856e13392bf919a5f78375e1a00b1`; the intervening changes on this base are documentation only. Neither revision identifies the live deployment.

For an Indian port analyst the first useful result is an attributable answer to “which registered sites warrant review after this advisory?” Preserve the original bulletin, its revision and validity; calculate the distance to the selected track; expose the evidence behind the answer. Missing coverage produces an unknown result. An experimental prediction may be inspected separately.

| Verified constraint | Design consequence | Release evidence required |
|---|---|---|
| GDACS emits explicit failure but counts default to empty arrays in `src/App.tsx:77–79`. | Make availability, scope and activity separate fields. | Outage, cache expiry and confirmed-empty fixtures across all panels. |
| Vercel wind always returns 503; full API needs absent Model A. | Capability registry and optional isolated inference. | Missing model causes a safe failure while monitoring continues. |
| Saved predictions reproduce MAE arithmetic only; source indexes unavailable in the audited sparse checkout. | Version datasets and artifacts independently. | Original manifests, approved hashes and repeatable evaluation before promotion. |
| Five Python unit tests passed; frontend build and type checks were blocked; npm lint echoes success. | Lock the reference runtime and require offline release gates. | Build and start the actual release image, run meaningful checks and record revision. |
| No tenant store, asset registry or physical hazard calculation. | Introduce authenticated organizations, versioned point assets and proximity before physical exposure. | Two-tenant denial tests and one replayable assessment with licensed evidence. |

Keep the existing React/TypeScript/Vite client, FastAPI routes and research assets. Propose a modular monolith, PostGIS and object storage for the enterprise foundation. No cloud service, provider agreement, operating domain or service level has been approved by this design. See the [decision register](13_ARCHITECTURE_DECISION_RECORDS.md) and [foundation gates](14_IMPLEMENTATION_ROADMAP.md). Stage 2.5 Foundation Stabilization precedes Stage 3.
