# Verification ledger

Windows, 14 December 2026. Tests used local fixtures, the checked-in trajectory assets and the tracked replay source. No live meteorological provider was required.

| Command | Exit | Passed / failed / skipped | Evidence and disposition |
|---|---:|---|---|
| npm.cmd ci --no-audit --no-fund | 0 | n/a | 186 packages. Three esbuild install scripts blocked by npm policy. Production bundling succeeded. |
| python -m pip install --target ../stage252-test-tools pytest httpx --disable-pip-version-check -q | 0 | n/a | Isolated test tools outside the checkout for Python 3.14. |
| Python selection below, first run | 1 | 118 / 4 / 0 | 15 additional setup errors and one deselection. pandas could not open kaggle_trial/tracks.csv in sparse checkout. Restored the single tracked 1,329,844-byte blob from HEAD. |
| Python selection after restore | 0 | 137 / 0 / 0 | One deselected. Replay regeneration matched the exported JSON. |
| Python selection with final legacy test | 0 | 138 / 0 / 0 | One deselected. Four Starlette/httpx and Pillow deprecation warnings. No remaining test blocker. |
| npm.cmd run test:web | 0 | 84 / 0 / 0 | 79 existing cases plus five provenance cases. Localhost enabled. Expected proxy failure logs belong to negative cases. |
| npm.cmd run typecheck | 0 | n/a | tsc --noEmit completed. |
| npm.cmd run build | 0 | n/a | Vite client and esbuild server completed. |
| node tests/feedBrowserSmoke.mjs | 0 | 9 / 0 / 0 | CHROMIUM_BIN pointed to installed Edge. Production bundle, isolated profile, loopback server and local-only page policy. |

With PYTHONPATH set to the isolated tools directory, the Python command was

```
python -m pytest -q tests/test_provenance.py tests/test_api.py tests/test_trajectory_api.py tests/test_vercel_function.py tests/test_wind_api.py tests/test_demo_storms.py -k "not real_model_a_checkpoint" --tb=short
```

The explicitly excluded real Model A test did not run. Wind route checks used mocks. The npm lint script only echoes text and was excluded.

## Regression mapping

- tests/provenance.test.ts and gdacs.test.ts cover reported wind, units, missing averaging, impossible dates, unknown cutoff and advisory evidence. Conversion fixtures now supply km/h explicitly. Missing-label assertions require an unclassified position.
- tests/test_provenance.py, test_wind_api.py and trajectory suites cover caller-declared origins, learned and fallback paths, missing versions, lead calculation, duplicate chronology, heuristic scores, null physical proxies, pressure comparison, Vercel serialization and demo-only export IDs. test_demo_storms.py checks fix continuity, split labels and JSON reproduction.
- The eight prior browser scenarios cover unavailable, unknown, healthy, partial, stale, confirmed empty, unconfirmed empty and refresh failure after zero. Healthy and partial now exercise learned and motion fixture responses. The ninth selects a historical storm while GDACS is unavailable and verifies the visible retrospective comparison, motion label and absence of a current zero. DOM checks include unknown acquisition and observation times and no integrated official feed.
- No Pa conversion, live advisory service, PDF generator or calibrated probability feature exists. These checks establish software behavior only.
