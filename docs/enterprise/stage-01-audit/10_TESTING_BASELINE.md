# Testing baseline

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

All commands below ran during the read-only audit from the repository root:

```text
C:\Users\piyus_4jvzbh\Documents\Codex\2026-11-11\plugin-marketplace-add-egonex-ai-understand\work\CycloneSense
```

The checkout contained 21 tracked files under `tests/`. Python sources cover fixtures, API contracts, dataset preparation, training, wind postprocessing, trajectory inference and Vercel handling. TypeScript tests cover GDACS, weather, proxies, trajectory and hindcast behavior. Test sources and npm scripts were inspected first. Training and serialized-checkpoint workflows were outside the permitted execution scope.

| Exact command | Exit | Outcome and interpretation |
|---|---:|---|
| `python -B -m unittest discover -s tests -p test_api.py` | 0 | **Passed.** Five tests in 0.150 s: Planck helper, synthetic grid, preset morphology, uploaded fixture image and legacy trajectory result. Pillow warned that Image.getdata is deprecated at `app/main.py:59`. |
| `python -B -m pip check` | 0 | **Passed for host environment.** “No broken requirements found.” Does not establish installation from project manifests. |
| `python -B -m pytest --version` | 1 | **Blocked.** No module named pytest. No pytest collection or full-suite result. |
| `python -B -m ruff --version` | 1 | **Blocked.** No module named ruff. Source lint check not run. |
| `python -B -m black --version` | 1 | **Blocked.** No module named black. Formatting check not run. |
| `npm.cmd run test:web` | 1 | **Blocked before tests.** tsx executable unavailable. |
| `npm.cmd run typecheck` | 1 | **Blocked before type checking.** tsc executable unavailable. |
| `npm.cmd run build` | 1 | **Blocked before compilation.** vite executable unavailable. No build result for this commit. |
| `npm.cmd run lint` | 0 | **No substantive check.** Output said “Lint check passed”; package script only invokes echo. |
| `git status --short --untracked-files=all` | 0 | Empty at the end of discovery, before creation of these approved documents. |

Node dependencies were absent locally. Python was the host's CPython 3.14 installation. No missing package was installed. The five passing assertions establish limited behavior; one explicitly expects synthetic output. Neither scientific accuracy nor a live deployment can be inferred from them. Package scripts are in `package.json`; test assertions in `tests/test_api.py`; CI steps in `.github/workflows/ci.yml`.

## Other verification limits

Model A arithmetic was recalculated using the preserved CSV without a new inference run ([ML audit](05_ML_MODEL_AUDIT.md)). Git knew the paths to the primary indexes but their contents were unavailable offline ([dataset audit](06_DATASET_AUDIT.md)). Browser accessibility, provider availability, CI history, image startup, security headers and production behavior were not exercised. Historical test reports in `reports/` apply to the recorded environment and do not replace this ledger.
