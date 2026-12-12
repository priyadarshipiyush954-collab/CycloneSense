# Product and MVP specification

The pilot operator is **unconfirmed**. Paradip Port, Odisha, is a **candidate site only**. Initial users are port operations analysts, coastal logistics supervisors and infrastructure owners. Discovery must identify a decision owner, site coordinates they may share, an actionable time horizon and a threshold with a documented meaning.

| Workflow | MVP behavior | Acceptance example |
|---|---|---|
| Monitor | Show issuer, current bulletin revision, issue/expiry, retrieval age and source coverage. | An operator sees a failed feed even if other providers and the model are healthy. |
| Register sites | Admin manages membership; analyst creates or revises a point asset; viewer reads its portfolio. | Another organization cannot retrieve the site via list, detail, export or job status. |
| Assess proximity | Calculate closest distance to one selected observed or forecast track and show lead/time. | A saved assessment reproduces the distance using its immutable asset and evidence versions. |
| Assess exposure | Enable a physical variable only after validated data covers the site and time. | Nodata, outside coverage, expired evidence and valid zero are distinct outcomes. |
| Replay | Select a knowledge cutoff and event time, or explicitly choose retrospective best-track mode. | A correction received tomorrow never appears in yesterday’s as-known view. |
| Alert and report | Rules refer to eligible evidence; exports identify revision, units, limits and generation time. | Duplicate jobs do not send duplicate messages; corrected assessments can supersede earlier ones. |
| Research | Separate lab for image classification, wind and trajectory experiments. | Missing Model A gives an explanation and never substitutes a heuristic estimate. |

The current dashboard and hindcast in `src/App.tsx` are useful starting points. Demo GeoJSON and bulletins in `app/main.py:168–174` are unsuitable as operational records. CycloneSense attributes warnings to the issuing authority. Automatic evacuation or closure decisions, damage probabilities, insurance pricing, moving vessels and new model training are outside the MVP. Expansion requires outcome data, scientific approval and customer validation. See [risk levels](08_GEOSPATIAL_RISK_ENGINE_DESIGN.md).
