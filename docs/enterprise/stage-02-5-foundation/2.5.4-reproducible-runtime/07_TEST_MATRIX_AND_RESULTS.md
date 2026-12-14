# Verification ledger · 2026-12-14

Windows x64 on the Stage 2.5.3 merge plus local implementation changes. No release SHA injected. Use sibling virtual environments as in the README. The commands below are relative to repository root. Each final listed local command exited 0.

| Command | Observed outcome |
|---|---|
| python scripts/lock_runtime.py | Six locks regenerated identically with index access |
| npm.cmd ci --ignore-scripts --no-audit --no-fund | 186 packages and unchanged lock, npm.cmd ls --all --json exit 0 |
| npm.cmd ci --omit=dev --ignore-scripts --no-audit --no-fund | Separate production directory with manifests and dist, 73 packages, no Vite |
| npm.cmd run test:web | 85 pass, 0 failed, 0 skipped |
| npm.cmd run typecheck and npm.cmd run build | Both exit 0, Vite and server bundle built |
| ../cs254-trajectory/Scripts/python.exe scripts/check_trajectory.py | Isolated function tree, six 200 responses and fallback |
| ../cs254-research/Scripts/python.exe scripts/check_services.py research-api --port 18254 --local | Health, readiness, absent wind, verified trajectory |
| python scripts/check_services.py monitoring --port 13254 --local | Monitoring with upstream unavailable. Also passed in isolated production install on 13255 |
| node tests/feedBrowserSmoke.mjs | 15 pass, 0 failures, installed Edge via CHROMIUM_BIN |
| bash -n scripts/check_containers.sh | Git Bash syntax only |
| Python combined command below | 217 passed, 0 failed, 1 skipped, 1 deselected, 5 warnings |
| Focused command below | 43 passed, 0 failed, 1 skipped, 2 warnings, included in combined count |

~~~powershell
foreach ($p in "trajectory","research","test") {
  uv venv --python 3.12.14 "../cs254-$p"
  $exe = "../cs254-$p/Scripts/python.exe"
  uv pip sync --python $exe --only-binary :all: --require-hashes "requirements/locks/$p-windows.txt" --no-progress
  uv pip check --python $exe
}
$exe = "../cs254-test/Scripts/python.exe"
& $exe -m pytest -q tests/test_provenance.py tests/test_api.py tests/test_trajectory_api.py tests/test_vercel_function.py tests/test_wind_api.py tests/test_demo_storms.py tests/test_numpy_forecaster.py tests/test_trajectory_model.py tests/test_artifacts.py tests/test_wind_inference.py -k "not real_model_a_checkpoint" --tb=short -rs
& $exe -m pytest -q tests/test_artifacts.py -rs --tb=short
~~~

Each clean sync and check succeeded. The sparse kaggle_trial/tracks.csv was restored only from HEAD. Initial sandbox sockets failed in the isolated handler and stalled a duplicate Python run, which was stopped (shell exit 1). Localhost-permitted reruns supplied the results above. The initial cache-only lock regeneration failed (1). A missing platform digest failed the Windows file selection smoke (1) before the matching Windows lock was included. See 04. Windows file symlink creation was unavailable. The real Model A test was intentionally deselected. Warnings involved OpenTelemetry, Starlette/httpx and Pillow getdata. Echo-only lint excluded.

## Browser and CI

Offline Edge tested unavailable, unknown, healthy, partial, stale, confirmed empty, unconfirmed empty, failed refresh after zero, replay during outage, missing wind, verification failure, unsupported wind, HTTP 503, connection loss and synthetic submission. Frontend build metadata had unknown SHA. Replay retained fallback and outage labels. The synthetic fixture supplies no real Model A evidence.

## Linux CI · passed

[Run 49227715105](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49227715105) checked out the GitHub PR test merge da581d95698f4f8502d70a3dad28ca9a39bf9904 for branch head 5fc547ebb253bf8d7e5d793270cd7c73a8a7a60e. This did not merge the PR. All three jobs exited successfully.

- app installed npm 12.2.0 on Node 24.20.0, ran the clean install, 85 passing web tests, typecheck, production build, 15 Chrome scenarios and evidence count.
- python used CPython 3.12.14 with separate .light and .test environments. Each ran python -m pip install --only-binary=:all: --require-hashes -r requirements/locks/PROFILE-linux.txt and python -m pip check. scripts/check_trajectory.py passed. python -m pytest -q tests/test_artifacts.py::test_link_escape passed with two warnings. The combined suite above passed 218 with zero failures, zero skips, one real Model A deselection and five warnings. The focused link test is included in 218.
- docker executed bash scripts/check_containers.sh. Both images built and restarted, including CPU research pip check. CHECK_RESEARCH=1 ran 16 browser scenarios including the actual container capability, with other responses fixture-backed. The repeated 15 scenarios do not represent new independent coverage.

The Windows-only limitations above are retained as local observations. No hosted execution, registry push or operational validation.
