# Browser component checks

npm run test:components executes tests/quality.mjs components after the production build. Playwright Core uses an installed browser and Node strict assertions. These are mounted-component integration checks, without a second DOM or test framework. The shared dashboardFixture module serves loopback responses. Existing smoke automation is opt-in, so the component runner controls each action directly.

| Case | Observed behavior asserted |
|---|---|
| Healthy | Select reported storm, fly action, uncalibrated waypoint text, unsuccessful search feedback |
| Outage | Explicit unknown current count, no active zero claim |
| Replay | Historical start select and motion fallback |
| Missing wind | Accessible file input, rejected non-image alert, valid synthetic file selection, disabled estimate and zero wind requests on Enter |
| Partial | Partial coverage and selected playback speed |
| Long name | Reachable reported storm button and contained page |

Six cases passed. All check unavailable submission and separate official-source guidance. A deliberately wrong main-landmark count failed with component-control. The 85 existing web tests cover pure parsers, provenance, weather, hindcast and proxy contracts. Existing browser smoke independently verifies last-known zero, observed versus experimental labeling and synthetic output. No test supplies genuine Model A results.
