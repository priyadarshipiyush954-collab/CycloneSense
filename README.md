# CycloneSense

CycloneSense combines source-aware cyclone monitoring, historical replay and experimental trajectory research with coastal asset screening. Distance does not establish safety or predict damage.

Open [the product guide](docs/enterprise/batch-05-production-launch/04_PRODUCT_ONBOARDING_DOCUMENTATION_AND_PILOT.md) or visit /?view=welcome on the local build. The dashboard remains at /. See the [Batch 5 evidence](docs/enterprise/batch-05-production-launch/00_FINAL_IMPLEMENTATION_SUMMARY.md) for isolated verification and open launch gates.

It is deployed on [⬤CycloneSense](https://cyclonesense.vercel.app)

> Research project. Not an official warning system. Follow IMD (https://mausam.imd.gov.in/) for warnings.
>
> <img width="1900" height="947" alt="image" src="https://github.com/user-attachments/assets/c129437e-22bc-465b-b044-8b6c1e82f254" />


## Enterprise administration and automation

Use the isolated enterprise Compose setup below with a fresh database. Before migration, set a fourth independent random hexadecimal password for WORKER_PASSWORD if using automation. Revision 006 is required. OIDC_ISSUER, OIDC_AUDIENCE and OIDC_PUBLIC_KEY support the short-lived signed bearer fixture. For managed login use the [same-origin HTTPS session configuration](docs/enterprise/batch-04-saas-automation/01_IDENTITY_SAAS_AND_TENANT_SECURITY.md). No provider is provisioned. Keep credentials outside the repository.

In Coastal Assets connect an authorized test account, register a synthetic site and screen a historical storm. In Alerts and Reports select the saved assessment, create a distance rule, evaluate due rules and inspect the inbox. Generate a PDF or CSV from the selected evidence. The owner can inspect usage, invitations and scoped read keys in organization settings.

For a disposable pilot only, the migration owner must provision a synthetic service user and authorize its organization in worker_assignments. Set SCHEDULER_ENABLED=true and FIXTURE_INGESTION=true in that isolated shell and run `docker compose --profile automation up -d --wait worker`. Stop with `docker compose --profile automation stop worker`. This processes a local fixture only. Email and webhook adapters use test sinks.

Run `npm run quality` with CHROMIUM_BIN configured. The enterprise CI job runs `bash scripts/check_enterprise.sh` on an ephemeral Linux runner with test-only credentials and automatic volume disposal. See [Batch 4 evidence and recovery](docs/enterprise/batch-04-saas-automation/00_IMPLEMENTATION_SUMMARY.md).

## Matched evaluation and asset screening

Use a clean Python 3.12 environment with the pinned trajectory Linux lock for the offline comparison. Keep output outside the checkout.

```bash
python -m app.evaluation --output /tmp/cyclone-evaluation.json
python -m ml.preflight --config ml/replay-plan.json --report /tmp/cyclone-evaluation.json --output /tmp/cyclone-plan
```

Preflight requires a new directory and never trains. In the isolated enterprise setup below, migrate through 006 and import the pinned storms. Start the research API with `docker compose --profile research up -d --wait api`. In a separate enterprise environment with the isolated migration owner URL, register a reviewed report using `python -m app.enterprise.register /tmp/cyclone-evaluation.json`. Open Forecast Lab for the comparison or select a saved synthetic site and historical storm in Coastal Assets. Screening measures proximity only. See [Batch 3 evidence](docs/enterprise/batch-03-ml-geospatial/00_IMPLEMENTATION_SUMMARY.md).

## Enterprise API and persistent assets

Use the [isolated Compose setup](docs/enterprise/batch-02-backend-data-engineering/03_RUNTIME_AND_LOCAL_DEVELOPMENT.md) with three independent random passwords and the enterprise overlay. Start PostgreSQL, run `docker compose run --rm migrate` explicitly, then start web and enterprise. Open `/?view=assets#organization` for authenticated records or the separate synthetic demo. Private routes require issuer, audience, RSA verification key and existing membership.

Run `docker compose run --rm importer run --source ibtracs` for the pinned subset and `docker compose run --rm importer status` for retrieval history. See [source boundaries](docs/enterprise/batch-02-backend-data-engineering/02_DATA_INGESTION_AND_PROVENANCE.md). The enterprise job runs `bash scripts/check_enterprise.sh` only in disposable GitHub Actions infrastructure. Use `npm run quality` with CHROMIUM_BIN set for browser and frontend regressions.

## Frontend quality

Use Node 24.20.0 and npm 12.2.0. From the root run npm ci --ignore-scripts --no-audit --no-fund and npm ls --all. Start with npm run dev. The monitoring frontend needs no Python, Docker or model files. The fixtures supply offline network responses to the built application.

PowerShell with installed Edge

~~~powershell
$env:CHROMIUM_BIN = "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
npm.cmd run quality
~~~

Linux with installed Chrome

~~~bash
export CHROMIUM_BIN="$(command -v google-chrome)"
npm run quality
~~~

Run quality before review. It stops on the first failed gate. For focused runs use npm run lint, npm run typecheck, npm run test:web and npm run build. After building, run npm run test:components, npm run test:a11y, npm run test:keyboard, npm run test:browser or npm run test:controls separately. The controls succeed only when each isolated failure is detected. Browser diagnostics include viewport, scenario and failing selectors or assertions. Run the same commands with npm.cmd on Windows.

Fix the reported rule at the source and narrow untrusted types before rendering. Preserve scientific attribution, unknown counts, unavailable services and last-known dates. Only a demonstrated exception with a local reason, scope and regression check should bypass a rule. Record manual accessibility limitations in the [quality ledger](docs/enterprise/stage-02-5-foundation/2.5.5-frontend-quality/05_ACCESSIBILITY_AND_KEYBOARD_AUDIT.md).

Check node -v and npm -v on peer failures. Restore the reviewed lock and use clean installation without forcing peers. Check CHROMIUM_BIN, available disk space and loopback access on startup errors. Use a fresh build if public/demo-storms.json or coast.json is missing. Restore only trusted tracked resources. An unreachable optional API should leave monitoring usable. Inspect the fixture state, contrast and keyboard path before changing a failed assertion. Remove only confirmed disposable project outputs when short of disk space.

## 1. Website (simple, public)

Light-theme dashboard (v2.0.0; the earlier scroll-story site is tag `v1.0.0`; see CHANGELOG.md). Map of India's
seas with NASA GIBS satellite layers (daily true colour, daily thermal IR, near real-time Himawari IR), timeline
playback, a list of active cyclones worldwide from GDACS (those near India first), and current conditions and a
pressure chart per city from Open-Meteo. If the feed is down or no
cyclone is active, the site says so; no observation on it is simulated.

Selecting a storm draws its observed track and a forecast: a dashed path to +48h, a waypoint
at every 6-hourly lead, and a cone of uncertainty whose radius at each lead is the
forecaster's measured validation error at that lead. The forecast is a model prediction, and
the panel beside the map names the model, how many observed fixes it started from, and which
inputs were derived rather than observed. Without a trained checkpoint installed the same
endpoint answers by extrapolating the last observed motion vector and labels itself
`physics-extrapolation` rather than presenting it as a model result.

```bash
npm ci --ignore-scripts --no-audit --no-fund
npm run dev          # http://localhost:3000
npm run build && NODE_ENV=production npm start
npm run test:web     # feed parser, proxy and trajectory geometry tests
npm run typecheck    # tsc --noEmit over src, server and tests
```

### Local runtime guide

Use Node 24.x (tested 24.20.0 with npm 12.2.0). Monitoring needs no Python or weights. On PowerShell use npm.cmd and set $env:NODE_ENV="production" before npm.cmd start for a built site. Leave NODE_ENV unset while installing build tools. The site listens on port 3000. Use /health for liveness, /ready for required files and /api/capabilities for the optional research service.

Use uv 0.12.5 and CPython 3.12 (tested 3.12.14) on x86-64. Select trajectory, research or test. Each command below creates an isolated environment. Ubuntu 24.04 x86-64 passed the locked profile checks in CI.

PowerShell

~~~powershell
$p = "trajectory"
uv venv --python 3.12.14 "../cs254-$p"
$exe = "../cs254-$p/Scripts/python.exe"
uv pip sync --python $exe --only-binary :all: --require-hashes "requirements/locks/$p-windows.txt"
uv pip check --python $exe
& $exe scripts/check_trajectory.py
~~~

Linux

~~~bash
p=trajectory
uv venv --python 3.12.14 "../cs254-$p"
exe="../cs254-$p/bin/python"
uv pip sync --python "$exe" --only-binary :all: --require-hashes "requirements/locks/$p-linux.txt"
uv pip check --python "$exe"
"$exe" scripts/check_trajectory.py
~~~

For research, repeat the setup through the dependency check with p set to research. Replace the last line with the selected interpreter running run_server.py --host 127.0.0.1 --port 8000. Express defaults to this address and accepts PYTHON_API_URL. The research service uses verified NumPy weights, with CPU PyTorch available when the NPZ is absent. Model A is unavailable even if an unapproved file is mounted. Keep /predict/wind disabled in that state.

For regression, repeat through the check with p set to test. Use the [exact suites and environment notes](docs/enterprise/stage-02-5-foundation/2.5.4-reproducible-runtime/07_TEST_MATRIX_AND_RESULTS.md). Set CHROMIUM_BIN to the local Chromium or Edge executable before running node tests/feedBrowserSmoke.mjs after the build.

CI verified both Dockerfiles directly. The enterprise CI job also exercises a disposable Compose stack. Start the monitoring image alone with docker compose up --build web or both with docker compose up --build. Check http://127.0.0.1:3000/ready and http://127.0.0.1:8000/capabilities when applicable. Stop with docker compose down.

If installation fails, check node -v, the selected Python minor, wheel architecture, disk space and index access. Keep hashes enabled. Restore missing replay resources only from the trusted revision after checking for local edits. An unreachable research backend leaves monitoring available. For a rejected artifact, disable inference, verify the pin and restart after review. Where Docker is unavailable use native checks and record container validation as blocked. The [serverless check](docs/enterprise/stage-02-5-foundation/2.5.4-reproducible-runtime/05_VERCEL_RUNTIME_COMPATIBILITY.md) verifies a local selection only.

### Separate research workflows

The training examples below are outside runtime setup. Use a separate research workspace and output paths. Never overwrite serving artifacts.

```bash
pip install -r requirements-dev.txt  # full ML stack plus test tools
python -m ml.train_trajectory --basins WP,SI,EP,SP --exclude-storms-in-basins NI \
    --epochs 45 --batch-size 64 --checkpoint models/bob_trajectory_global.pt
python -m ml.train_trajectory --basins NI --epochs 200 --lr 5e-4 --patience 60 \
    --init-from models/bob_trajectory_global.pt \
    --checkpoint models/research_candidate.pt
python -m pytest -q
```

The script prints per-lead validation error next to the straight-line baseline it has to
beat, and refuses a two-stage run whose pre-train already saw the storms the fine-tune holds
out. It beats that baseline at seven of eight leads and loses at +6 h.

## Serverless compatibility

The selected trajectory function uses verified NPZ weights and NumPy. The serverless wind route reports unsupported inference. A Git push can create a preview, so check deployment policy before publishing any branch.
See `docs/MODEL.md` for the architecture and the measured numbers, and `docs/API.md` for the
request and response shapes.

## 2. Real dataset -> Kaggle

`data/build_dataset.py` joins NOAA IBTrACS best-track labels (all basins) with real NASA GIBS MODIS
Terra/Aqua chips (true colour + Band-31 IR) centred on each storm. Needs internet.

```bash
pip install -r requirements-ml.txt
python data/build_dataset.py --check                    # one request per layer: confirms GIBS works
python data/build_dataset.py --limit 50                 # small trial
python data/build_dataset.py --start-year 2003 --workers 8 --kaggle-user YOUR_KAGGLE_USERNAME
kaggle datasets create -p kaggle_dataset -r zip         # needs ~/.kaggle/kaggle.json
```

Output: `tracks.csv` (every 6-hourly record, 6 h deltas, 24 h rapid-intensification flag),
`images_index.csv` (one row per image), `images/`, `dataset-metadata.json`. Re-running resumes.
Splits are by storm ID (70/15/15), never by image.

Limits: one daytime pass per day (no night IR); storms near the dateline are skipped; the IR chip is
GIBS's colour-palette rendering, not raw radiance; wind is USA 1-minute wind. IBTrACS has no Dvorak
pattern labels, so none are included.

## 3. Train and evaluate

```bash
python -m ml.train_chips --data-dir kaggle_dataset --channel truecolor --epochs 12
```

Also runs in a Kaggle notebook (`--data-dir /kaggle/input/<dataset>`, GPU on). It writes
`metrics.json` with test MAE/RMSE, category accuracy, per-category error, and the "predict the
training mean" baseline to compare against. No horizontal flips (they mirror the rotation sense).

## Model A wind inference

The wind route accepts a multipart file. With no approved Model A checkpoint it returns a structured service error. The image processing and raw versus bounded result contracts are tested with synthetic fixtures. Do not infer operational availability from the existence of an endpoint.

The frontend posts to same-origin `/api/predict/wind`; Express streams the upload to FastAPI. For a static Vercel build, set `VITE_API_URL` at build time to a separately hosted FastAPI origin. Check the configured Git integration before pushing.

## Prepare an independent 2024+ holdout

The default command reads local IBTrACS and writes a candidate manifest only. Choose a new output directory; existing paths are refused:

```bash
python scripts/prepare_temporal_2024plus.py --out-dir reports/temporal_2024plus_candidate
```

Fetching is opt-in and limited to an explicit request count (maximum 500 per invocation):

```bash
python scripts/prepare_temporal_2024plus.py --out-dir data/temporal_2024plus_ir --fetch --max-requests 50
```

Review `readiness.json`, source provenance, track agency/status fields, overlap exclusions, and every image before use. The evaluator refuses existing output directories, checks SID overlap with all local indexes/tracks, requires exact SID/time/wind/coordinate joins to the paired temporal `tracks.csv`, validates source/image hashes, labels and 256×256 images, verifies Model A's frozen SHA-256, and writes raw and separately clipped metrics:

```bash
python scripts/evaluate_temporal_2024plus.py --data-dir data/temporal_2024plus_ir --out-dir reports/temporal_2024plus_evaluation
```

Do not tune the checkpoint or configuration on this holdout. When the candidate manifest has no paired local chips, evaluation reports readiness blockers and no metrics. Reuse the original training augmentation in any later training experiment.

Data: NOAA NCEI IBTrACS (Knapp et al. 2010); NASA GIBS / EOSDIS; JMA Himawari; GDACS. Check each source's
terms before redistributing.

## Deploy on Vercel

Import the repo at https://vercel.com/new (framework Vite is detected; `vercel.json` sets the build).
The static site comes from `dist/`, and `api/active-cyclones.ts` serves the cyclone feed as a serverless function.
For wind estimation, configure `VITE_API_URL` to a separately hosted FastAPI service before the Vite build; the browser calls that origin directly. No Python deployment is provisioned by the static Vercel project. `Dockerfile` + `server.ts` provide the Node site and same-origin proxy, while `docker-compose.yml` wires both services for a local integrated stack.
