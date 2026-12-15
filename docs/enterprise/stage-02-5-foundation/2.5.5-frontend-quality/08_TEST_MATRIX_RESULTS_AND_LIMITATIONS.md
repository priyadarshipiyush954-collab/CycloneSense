# Execution ledger

Windows PowerShell from repository root. Node 24.20.0, npm 12.2.0. Use npm.cmd on Windows. The local commands below exited 0 unless a deliberate failure is specified.

| Command | Result |
|---|---|
| npm ci --ignore-scripts --no-audit --no-fund | 388 packages in 16 s. SHA-256 974b3bf8a413e8d3c40382e3044d3f2b915dee81d2d06cdc231357ae18fd1894 unchanged |
| npm ls --all | Peer tree consistent |
| npm run lint and npm run typecheck | Zero required diagnostics |
| npm run test:web | 85 passed, no failures or skips |
| npm run build | Client, server, static assets and identity built |
| npm run test:components | Six production component flows |
| npm run test:a11y | Six scans, no confirmed violations. Manual review items in 05 |
| npm run test:keyboard | Six keyboard and viewport flows |
| npm run test:browser | 15 prior offline scenarios |
| npm run test:controls | Five expected failures matched, temporary folder removed |
| npm ci --omit=dev --ignore-scripts --no-audit --no-fund | Separate production directory, 73 packages, no lint tools |
| python ../CycloneSense/scripts/check_services.py monitoring --port 13255 --local | Isolated production install, healthy in 0.665 s, optional research offline |

Negative controls use node tests/negativeControls.mjs. Undefined JS identifier exited 1 with no-undef. The incompatible assignment exited 2 with TS2322. Unnamed button, wrong main count and missing Vite import each exited 1 with axe-button-name, component-control and missing-control resolution evidence respectively. An initial harness assumed TypeScript exited 1 and correctly failed until the actual diagnostic exit was accounted for. Initial scans exposed overflow and accessibility violations. Other intermediate failures included a focus starting point after a replay click, waiting for an absent outage card and CSP racing inline scanner insertion. The final harness uses separate keyboard setup and an init script without relaxing application CSP.

## Linux runner evidence

[Implementation run](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49480564643) passed. Ubuntu app job 152322730729 repeated all frontend gates with 85 passing web tests, six component cases, six clean axe scans, six keyboard cases, 15 smoke cases and all five control failures detected. Linux Python job 152322730332 passed both dependency checks and the explicit symlink regression. The combined Python matrix passed 218, zero skipped and one real Model A test deselected, with five warnings. The symlink result is included in 218.

Docker job 152323185381 built local monitoring (246,424,394 bytes) and research (1,111,822,856 bytes) images, verified non-root identity, readiness, missing wind, pinned trajectory inference, shutdown and restart. The 16 browser cases include 15 repeats and one container capability check. No image was published. No claim of local Docker or hosted provider execution.

## Dependencies

Windows logical node_modules bytes went from 122,652,771 to 170,370,725. Production-only footprint was 14,167,587 bytes. Eight new direct development tools and 205 additional transitive lock entries, all development-only. Removed 20 platform compiler packages. TypeScript was the only pre-existing package version changed. No new install script required. ESLint 9 deprecation is outstanding. No Python lock change.

## Preservation and recovery

Feed parser, proxies and CLI smoke retain outage/unknown, fresh, partial, stale, confirmed and unconfirmed empty, failed-after-zero and replay. Provenance tests and UI text preserve experimental, retrospective, heuristic and synthetic separation. No Model A access. Python artifact security and container regression rely on the Linux job, not these UI checks.

Rollback is documented only. Revert individual UI regressions separately, restore the reviewed tooling, compiler and matching package lock as one unit and reinstall cleanly. Mark lint blocked if genuine enforcement is unavailable. Preserve current exclusion, artifact pins, restricted loading, missing wind state, operational disclaimers and runtime profiles. Rerun the original 85 web tests, build, 15 browser cases and Linux/container matrix before promotion. Never deploy rollback during this stage.
