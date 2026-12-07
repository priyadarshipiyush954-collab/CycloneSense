# DevOps and infrastructure audit

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

## Runtime profiles

| Profile | Configuration | Evidence and limits |
|---|---|---|
| Vercel | `vercel.json`, `.vercelignore`, root `requirements.txt`, `api/` | Builds a Vite static client. The Python trajectory function includes app, ML, model and public artifacts; NumPy is the minimal serving dependency. Separate wind handler returns 503. No deployed revision or response was verified. |
| Node image | `Dockerfile`, `server.ts:1–6`, root `package.json` | Multi-stage npm build, then production dependencies and compiled output. Vite is imported statically by the server, listed as a dev dependency and externalized by the server bundle command. This is a startup risk; an image-start check is needed. |
| Full Python / Compose | `Dockerfile.python`, `.dockerignore`, `docker-compose.yml` | Image explicitly copies an absent Model A file. No copy step installs the shipped trajectory artifacts or public coastline. Compose routes Node to Python and publishes both ports. A clean full-stack build and startup are unverified; missing COPY source is a concrete blocker. |
| Cloud Build / Run | `cloudbuild.yaml`, `deploy-cloudrun.ps1`, `deploy-cloudrun.sh` | Root build pushes a Node image and configures public access. This does not establish a working full Python engine. No cloud environment inspected. |
| GitHub CD | `.github/workflows/cd.yml` | Verifies lint/build, publishes a container to GHCR and can trigger a Render hook on main. The hook may be skipped. Source configuration alone cannot confirm deploy success or which environment serves the public URL. |

## Delivery controls

CI installs npm dependencies, runs lint and build, dry-runs Python dependency resolution and builds the Docker image. The lint command is an echo. The workflows inspected do not establish Python or TS suite execution, a started image, or inference readiness. See [actual test results](10_TESTING_BASELINE.md). Evidence: `.github/workflows/ci.yml`, `.github/workflows/cd.yml`, `package.json`.

The npm lockfile pins JS resolutions; a Bun lock also exists. Python manifests distinguish minimal NumPy serving, full ML/API and development, but use lower bounds. Dependabot covers pip, npm, Docker and GitHub Actions. `VITE_API_URL` is selected at frontend build time; `PYTHON_API_URL` configures the Node proxies. Document which pair belongs to the chosen runtime before release.

Health endpoints and exception logging exist. Some health fields are configured strings or flags rather than readiness checks. No tested source freshness alert, end-to-end uptime record, restore drill or rollback procedure was demonstrated. The audit made no infrastructure changes and ran no deploy command. A practical release gate would start one supported image profile from a clean build, verify the expected artifacts, and use offline fixtures for forecast, degraded-feed and declared-unavailable wind responses.
