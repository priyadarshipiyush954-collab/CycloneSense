# Runtime and dependency audit

The Stage 1 API, ML, DevOps and test audits and Stage 2 architecture documents 07 and 11–14 identify separate serving and research needs. The 2.5.3 handoff and trust policy require restricted loading. Repository inspection at 8b9aa9b found no root pyproject, version files or render.yaml. Root npm scripts build Vite and bundle server.ts with packages external. The separate legacy frontend and bun lock are outside that execution path.

| Entry point | Required inputs and dependencies | Optional integration and failure |
|---|---|---|
| npm run dev / built dist/server.cjs | Express, server and shared TS, React, Leaflet, fonts, Tailwind and Vite at build, public/demo-storms.json and coast.json | PORT defaults to 3000. GDACS network failures use feed health. NASA GIBS and Open-Meteo are external display sources. PYTHON_API_URL defaults to local 8000. Proxy failure returns 503. |
| api/*.ts and api/predict/wind.ts | Node, local shared contracts and provider HTTP adapter | Separate worker, unsupported wind, unknown trajectory. VITE_API_URL can select a separate API at client build. |
| api/predict/trajectory.py | HTTP handler to app.trajectory and provenance, ml.sequence_dataset, artifacts and numpy_forecaster, NumPy, coast, NPZ | No service port of its own. POST verifies bytes. Missing learned weights permit labeled extrapolation. |
| run_server.py / app.main:app | Uvicorn, FastAPI, multipart, Pydantic, Pillow, NumPy, CPU torch and torchvision, app, data.labels, ml model and inference modules | Bind host and port via arguments. NPZ preferred, PT only on absence. Wind unavailable without approval. |
| tests and scripts/export_demo_storms.py | pytest, httpx, pandas, requests, tracked kaggle_trial/tracks.csv, Chromium, tsx, TypeScript | Missing replay CSV blocks reproducing the export. Never replace with a network sample. |
| ml/train_* and data/build_dataset.py | Legacy requirements-ml.txt includes scipy, scikit-learn, netCDF4, xarray, h5py and dataset utilities | Separate data rights and environment required. No training or installation of the full legacy stack here. |

## Original conflicts

The CD and CI Node 22 settings, Node 25 Alpine image and local Node 24 differed. Python 3.10 slim differed from CI 3.12 and historical local 3.14. Broad ML ranges risked accelerator downloads. The old CI dry run never imported FastAPI. Static Vite import broke the production dependency boundary. Category thresholds pulled pandas and requests through data.build_dataset. They now live once in data.labels with the original dataset interface preserved.

Dockerfile.python required absent models/multiyear45_resnet18_ir_weighted.pt and omitted coastline, replay and shipped trajectory weights. This was a source inspection finding. Docker could not reproduce it. The full transitive versions are in package-lock.json and requirements/locks. See the [compatibility matrix](02_SUPPORTED_RUNTIME_PROFILES.md).
