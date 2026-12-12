# Offline verification ledger

Commands ran from the repository root with the existing npm lockfile on Windows. Node v24.20.0, npm 12.2.0. No global packages installed.

| Command | Exit | Result |
|---|---:|---|
| npm.cmd ci --no-audit --no-fund | 0 | 186 local packages installed. npm reported three blocked esbuild postinstall scripts; the subsequent build succeeded. Lockfile unchanged. |
| npm.cmd run test:web (first sandbox run) | 1 | Existing proxy tests could not connect to localhost (EACCES). The feed tests passed in that run. |
| npm.cmd run test:web (loopback permitted, final build sources) | 0 | 79 passed, 0 failed, 0 skipped. No live provider dependency. |
| npm.cmd run typecheck | 0 | TypeScript no-emit check passed. |
| npm.cmd run build | 0 | Vite client and esbuild server bundle built. |
| node tests/feedBrowserSmoke.mjs | 0 | Headless Microsoft Edge rendered six synthetic scenarios in the implementation run and all eight in the verification run. Set CHROMIUM_BIN to the installed browser path and build first. |

## Coverage

- `tests/cycloneFeed.test.ts`: initial loading and unknown; healthy positive count; confirmed and unconfirmed zero; capped/partial results; cold timeout, HTTP 500, network failure, malformed JSON and schema; nullable serialization and sanitized failures.
- Injected clock and request mocks cover reuse, failed refresh before expiry, repeated failure cooldown, expiry at equality, preserved metadata/events, successful recovery and concurrent callers. Missing/invalid event timestamps do not become retrieval time. Client rejects incompatible legacy bodies and inconsistent record counts.
- `tests/feedBrowserSmoke.mjs` runs a temporary loopback static/fixture server and an isolated headless profile. Content Security Policy blocks external page requests. DOM assertions passed for unavailable, healthy with event, partial, stale, confirmed-empty and unconfirmed-empty. They inspect unknown-count and empty-state text and actual Leaflet tooltip/list labels. Healthy and confirmed-absence cases are synthetic contract capabilities, not GDACS guarantees.
- Original defect regression: the unavailable DOM must contain “Current count unknown” and cannot contain the old zero badge, zero worldwide gauge or false strength empty message. Evidence is DOM assertions, not screenshots.
- Existing web suites include GDACS event/track parsing, weather, hindcast, trajectory and proxy contracts. Python routes were unchanged; Python tests were outside this check. The echo-only npm lint script is not a passing lint gate. No live API, deployment or meteorological validation was performed.

## Verification after PR #51

On 2026-12-12, the implementation tree matched merge commit `fd1c7eee873ad9845156518f88e962bd41b2b95c`. The full web suite passed again with 79 passed, zero failed and zero skipped. Both type checking and the production build exited 0.

The browser run repeated the original six scenarios and exercised two additional API responses. An unevaluated feed displayed “GDACS status not established” and “Current count unknown.” After a failed refresh of a previously confirmed empty snapshot, the dashboard displayed “Current count unknown” and labeled the worldwide gauge “0. Last-known events.” Neither response rendered “0 active.” All eight DOM checks passed against the production bundle using local fixtures.
