# Executed verification

Windows, 2026-12-14. Node 24.20.0, npm 12.2.0, Vite 6.4.3. CPython 3.14.7, torch 2.14.1+cpu, torchvision 0.29.1, NumPy 2.5.4, FastAPI 0.143.2, Pydantic 2.14.1, Pillow 12.3.0, pandas 3.0.6, pytest 9.2.0. Localhost permitted for API fixtures and the Edge browser. Restored only the tracked kaggle_trial/tracks.csv from HEAD after checking the sparse index. No replacement dataset was fetched.

| Command | Exit | Pass / fail / skip / deselected | Notes |
|---|---:|---|---|
| npm.cmd ci --no-audit --no-fund | 0 | n/a | 186 packages, three blocked esbuild install scripts. Subsequent build succeeded. |
| npm.cmd run test:web | 0 | 85 / 0 / 0 / 0 | Includes Vercel unsupported capability and wind failure agreement. Expected offline proxy errors exercised. |
| npm.cmd run typecheck | 0 | n/a | TypeScript no emit |
| npm.cmd run build | 0 | n/a | Vite client and esbuild server |
| Combined Python command below | 0 | 214 / 0 / 1 / 1 | Four warnings from Starlette/httpx and Pillow getdata. |
| python -m pytest -q tests/test_artifacts.py -rs --tb=short | 0 | 40 / 0 / 1 / 0 | Included in combined count. One Starlette warning. |
| node tests/feedBrowserSmoke.mjs | 0 | 14 / 0 / 0 / 0 | CHROMIUM_BIN set to installed Microsoft Edge. Local production build and isolated profile. |

```powershell
$env:PYTHONPATH=(Resolve-Path ..\stage252-test-tools).Path; python -m pytest -q tests/test_provenance.py tests/test_api.py tests/test_trajectory_api.py tests/test_vercel_function.py tests/test_wind_api.py tests/test_demo_storms.py tests/test_numpy_forecaster.py tests/test_trajectory_model.py tests/test_artifacts.py tests/test_wind_inference.py -k "not real_model_a_checkpoint" --tb=short -rs
```

The same isolated PYTHONPATH applied to the focused run. Windows did not permit creating the file symlink in test_link_escape. This test was skipped. The separate Windows directory junction test ran and passed. Real Model A was explicitly deselected. No live provider calls, checkpoint training or operational evaluation were required. The echo-only lint script supplies no quality result.

## Coverage

- tests/test_artifacts.py exercises a small synthetic byte manifest, missing and malformed identity, unsupported schema and format, traversal, links, directories, size, digest, replacement after read, ZIP expansion, object arrays, invalid keys, shapes, dtypes, nonfinite values and a refused restricted decode with exactly one call.
- Four concurrent callers shared one initialization. Tests exercised cached failures, missing and disabled wind, incompatible and unsupported sequence paths, withheld invalid output, private errors and liveness. Both Git-pinned trajectory formats passed real compatibility and parity checks. Image wind tests injected synthetic predictors and verified separate raw and application outputs.
- tests/feedBrowserSmoke.mjs repeated unavailable, unknown, healthy, partial, stale, confirmed-empty, unconfirmed-empty, failed-after-zero and replay. Added missing, verification_failed, unsupported_runtime, offline capabilities and synthetic fixture submission. Replay kept the outage visible alongside motion fallback. Official integration remained absent.
- Prior provenance and feed suites checked unknown units and dates, retrospective replay, uncalibrated morphology, demo-only exports and archived metric separation.
