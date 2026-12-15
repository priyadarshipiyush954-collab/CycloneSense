# Lint inventory

npm.cmd run lint -- -f json -o ../cs255-lint.json captured the unremediated tree. All findings were errors. ESLint 9.39.5 and @eslint/js match the maximum major supported by jsx-a11y 6.10.2. npm flags ESLint 9 as unsupported. Review migration once peer ranges permit. typescript-eslint 8.75.0 requires TypeScript >=4.8.4 and <6.1.0. The exact 6.0.3 pin avoids forcing TypeScript 7 into an unsupported parser. Hooks 7.1.1 supports ESLint 9. npm ls validated peers.

| File | Initial findings |
|---|---|
| api/active-cyclones.ts | 1 @typescript-eslint/no-explicit-any |
| api/capabilities.ts | 1 @typescript-eslint/no-explicit-any |
| api/cyclone-track.ts | 2 @typescript-eslint/no-explicit-any |
| api/predict/wind.ts | 1 @typescript-eslint/no-explicit-any |
| server.ts | 1 @typescript-eslint/no-floating-promises |
| server/gdacs.ts | 5 @typescript-eslint/no-explicit-any |
| server/gdacsTrack.ts | 2 @typescript-eslint/no-explicit-any |
| server/trajectoryProxy.ts | 1 @typescript-eslint/no-explicit-any |
| server/windProxy.ts | 2 @typescript-eslint/no-explicit-any |
| src/App.tsx | 1 @typescript-eslint/no-unused-vars, 3 @typescript-eslint/no-floating-promises |
| src/LiveMap.tsx | 1 @typescript-eslint/no-explicit-any, 2 unused suppression |
| src/main.jsx | 2 no-unused-vars |
| src/weather.ts | 1 @typescript-eslint/no-explicit-any |
| tests/cycloneFeed.test.ts | 8 @typescript-eslint/no-floating-promises |
| tests/gdacs.test.ts | 6 @typescript-eslint/no-explicit-any, 21 @typescript-eslint/no-floating-promises |
| tests/hindcast.test.ts | 13 @typescript-eslint/no-floating-promises, 2 @typescript-eslint/no-explicit-any |
| tests/provenance.test.ts | 5 @typescript-eslint/no-floating-promises |
| tests/trajectory.test.ts | 23 @typescript-eslint/no-floating-promises |
| tests/trajectoryProxy.test.ts | 1 @typescript-eslint/no-unused-expressions, 5 @typescript-eslint/no-floating-promises |
| tests/weather.test.ts | 1 @typescript-eslint/no-explicit-any, 2 @typescript-eslint/no-floating-promises |
| tests/windProxy.test.ts | 2 @typescript-eslint/no-floating-promises, 1 @typescript-eslint/no-explicit-any |

## Disposition

- P0. 27 explicit any findings affected API adapters, provider data, tile extensions and tests. Manual corrections include unknown JSON with record checks, typed stream and function response contracts, a Leaflet subclass and typed fixtures. Malformed values must not imply zero activity. No automatic conversions.
- P0/P1. Of 83 promise findings, 79 were node:test registrations handled by the runner. Only the known test call in *.test.ts has a typed exception. Server startup catches rejection, layer resolution handles failure, the trajectory task catches failure and weather load handles errors internally. Removed the effect suppression and used the selected object reference without changing timers.
- P2. Two obsolete Leaflet directives removed. JSX parser now recognizes the two JSX import references. Removed unused demoFix and replaced one test expression with explicit control flow. Reviewed manually without bulk formatting.
- The complete suite also checks equality, undefined JS identifiers, unreachable statements, hook order and dependencies, ARIA, labels and interaction semantics. Browser and Node environments are scoped. TypeScript handles identifiers in typed files. CLI disallows warnings.

Only three local JSX exceptions were introduced. Two named scroll regions need tabIndex 0 for horizontal table access. Native details handles Escape from nested controls to restore focus. Each line names the rule and reason. No accessibility scan exclusions. ESLint exits 0 with zero errors or warnings. The isolated undefined reference exits 1 with no-undef.
