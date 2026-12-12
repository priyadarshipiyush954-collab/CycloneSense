# Offline verification ledger

Commands ran from the repository root with the existing npm lockfile on Windows. Node v24.20.0, npm 12.2.0. No global packages installed.

| Command | Exit | Result |
|---|---:|---|
| npm.cmd ci --no-audit --no-fund | 0 | 186 local packages installed. npm reported three blocked esbuild postinstall scripts; the subsequent build succeeded. Lockfile unchanged. |
| npm.cmd run test:web (first sandbox run) | 1 | Existing proxy tests could not connect to localhost (EACCES). The feed tests passed in that run. |
| npm.cmd run test:web (loopback permitted, final build sources) | 0 | 79 passed, 0 failed, 0 skipped. No live provider dependency. |
| npm.cmd run typecheck | 0 | TypeScript no-emit check passed. |
| npm.cmd run build | 0 | Vite client and esbuild server bundle built. |
| node tests/feedBrowserSmoke.mjs | 0 | Production client rendered all six synthetic scenarios in headless Microsoft Edge. Set CHROMIUM_BIN to the installed browser path before running; build first. |

## Coverage

- `tests/cycloneFeed.test.ts`: initial loading and unknown; healthy positive count; confirmed and unconfirmed zero; capped/partial results; cold timeout, HTTP 500, network failure, malformed JSON and schema; nullable serialization and sanitized failures.
- Injected clock and request mocks cover reuse, failed refresh before expiry, repeated failure cooldown, expiry at equality, preserved metadata/events, successful recovery and concurrent callers. Missing/invalid event timestamps do not become retrieval time. Client rejects incompatible legacy bodies and inconsistent record counts.
- `tests/feedBrowserSmoke.mjs` runs a temporary loopback static/fixture server and an isolated headless profile. Content Security Policy blocks external page requests. DOM assertions passed for unavailable, healthy with event, partial, stale, confirmed-empty and unconfirmed-empty. They inspect unknown-count and empty-state text and actual Leaflet tooltip/list labels. Healthy and confirmed-absence cases are synthetic contract capabilities, not GDACS guarantees.
- Original defect regression: the unavailable DOM must contain “Current count unknown” and cannot contain the old zero badge, zero worldwide gauge or false strength empty message. Evidence is DOM assertions, not screenshots.
- Existing web suites include GDACS event/track parsing, weather, hindcast, trajectory and proxy contracts. Python routes were unchanged; Python tests were outside this check. The echo-only npm lint script is not a passing lint gate. No live API, deployment or meteorological validation was performed.
