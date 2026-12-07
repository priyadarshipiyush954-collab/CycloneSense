# Repository audit

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

## Recorded discovery

| Command | Local result |
|---|---|
| `pwd` | `C:\Users\piyus_4jvzbh\Documents\Codex\2026-11-11\plugin-marketplace-add-egonex-ai-understand\work\CycloneSense` |
| `git remote -v` | Origin fetch and push: `https://github.com/priyadarshipiyush954-collab/CycloneSense.git`. Fetch uses `blob:none`. |
| `git branch --show-current` | `main` |
| `git status --short` | Empty at the start and end of discovery. |
| `git rev-parse HEAD` | Audited revision above. |
| `git log -5 --oneline` | `987261d Merge pull request #44 from priyadarshipiyush954-collab/fix/viirs-noaa20-true-colour`. One commit accessible in shallow history. |
| `git ls-files` | 4,791 tracked paths. Four sparse dataset trees account for 4,335 paths. |

No applicable AGENTS.md was found. The local checkout, including its limitations, was the source of truth. Remote branch freshness and deployed revision are unknown.

## Inventory

| Path | Responsibility and evidence |
|---|---|
| `README.md`, `CLAUDE.md`, `docs/` | Setup, working notes, API, model, data, demo and deployment guidance. Compare claims to the current handlers. |
| `index.html:17`, `src/main.jsx`, `src/App.tsx` | Vite entry, React mount and primary dashboard. |
| `src/LiveMap.tsx`, `src/gibs.ts`, `src/weather.ts`, `src/panels.tsx`, `src/trajectory.ts` | Map, imagery, city weather, visualizations and forecast/replay helpers. |
| `frontend/` | Forwarding package plus an older JSX interface. Its detection endpoint is absent from the current API. |
| `server.ts`, `server/`, `api/` | Express server, provider parsers/proxies and Vercel functions. |
| `run_server.py`, `app/` | Full FastAPI service, response schemas, heuristic pattern analysis and shared trajectory engine. |
| `ml/` | Classification, detection, chip/TCIR wind regression, sequence datasets, GRU training and NumPy inference. |
| `data/`, `scripts/`, root subset/recovery scripts | Imagery acquisition, alignment, chip/index preparation, evaluation and data recovery. |
| `kaggle_trial/`, `kaggle_multiyear/`, `kaggle_multiyear45/`, `kaggle_temporal_test/` | Tracked benchmark data, each with tracks and image index CSVs. Contents excluded locally. |
| `models/`, `public/` | Trajectory artifacts, saved predictions, diagnostic metrics, coastline and demo fixes. Model A wind weights absent. |
| `tests/` | 21 tracked files covering Python and TypeScript. See [test baseline](10_TESTING_BASELINE.md). |
| `Dockerfile*`, `docker-compose.yml`, `cloudbuild.yaml`, `vercel.json`, `.github/` | Different deployment profiles, automation and dependency update configuration. |
| `reports/`, `FINAL_AUDIT_REPORT.md`, `FRONTEND_FIX_REPORT.md` | Prior audits with predictions, notes and generated test fixtures. Historical evidence includes paths to a different machine. |

The October integration summary records the fingerprint of a wind model available then. It does not establish availability in this tree. Likewise, the architecture drawing and demo script are historical descriptions. This audit supplements the existing files and leaves them intact.
