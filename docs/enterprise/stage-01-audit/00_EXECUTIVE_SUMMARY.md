# Executive summary

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

CycloneSense can display satellite imagery, recent storm records and experimental track forecasts. Its most useful demonstration is a historical replay: the dashboard forecasts from earlier fixes, displays the subsequent observed track and reports the distance error. The repository supplies no verified chain from an Indian port or insured site to an issued hazard, exposure assessment or notification. See [architecture](02_CURRENT_ARCHITECTURE.md) and [enterprise gaps](11_ENTERPRISE_GAP_ANALYSIS.md).

## Findings that change a release decision

| Finding | Evidence | Consequence |
|---|---|---|
| An unavailable GDACS feed can appear as zero active storms in secondary panels. | `server/gdacs.ts` returns availability and stale flags; `src/App.tsx` defaults the storm array to empty before calculating gauges. | A monitoring dashboard must distinguish a confirmed empty feed from an unknown count everywhere. |
| The image pattern endpoint assigns scientific-looking values using image statistics. | `app/main.py:42–76` | The scores, grid, Kelvin and pressure fields cannot support a meteorological decision or learned attribution claim. |
| Wind estimation depends on deployment and artifact availability. | `api/predict/wind.ts`, `ml/wind_inference.py:107–128`, `Dockerfile.python` | The default Vercel route returns 503. The full API expects a checkpoint absent from this revision. |
| The experiment has a modest track advantage on a small validation set. | `models/bob_trajectory_metrics.json:159–171` | Five validation storms supported checkpoint selection. Across-lead MAE was 154.99 km versus 163.14 km for persistent motion. Prospective Indian landfall skill remains unknown. |
| Real customer data would have no application identity or tenant boundary. | Route inventories in `server.ts` and `app/main.py` | Keep customer asset ingestion behind a future identity and authorization design. |

## What was verified

Five Python unit tests passed. Wind test MAE recalculated from archived predictions was **16.424 kt across 334 images from 15 storms**. This reproduced the arithmetic only. The sparse clone lacked the original indexes, and the audit did not run image inference for these scores. Frontend tests, type checking and build were blocked by missing local executables. No browser, live provider, production deployment or CI run was inspected. [ML evidence](05_ML_MODEL_AUDIT.md) · [Verification ledger](10_TESTING_BASELINE.md)

The recommended next stage is a reproducible monitoring baseline with trustworthy data availability and source labels. Enterprise storage and loss modelling depend on additional source rights, scientific validation and customer requirements. [Priorities](12_PRIORITIZED_BACKLOG.md) · [Handoff](13_STAGE_02_HANDOFF.md)
