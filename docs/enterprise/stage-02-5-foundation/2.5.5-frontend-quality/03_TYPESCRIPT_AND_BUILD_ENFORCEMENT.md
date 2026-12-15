# Compiler and build enforcement

npm run typecheck invokes tsc --noEmit. Strict mode still includes null checks, implicit any checks and unknown catch variables. Added noImplicitReturns, noFallthroughCasesInSwitch, noUnusedLocals and noUnusedParameters after a trial found one unused replay variable. Added shared explicitly alongside src, server, server.ts, tests, api and vite.config.ts. The active JSX bootstrap is linted and bundled. JavaScript test harnesses are linted and run under Node. The legacy JSX tree stays separate. skipLibCheck is unchanged.

A diagnostic-only run of tsc --noEmit --noUncheckedIndexedAccess --exactOptionalPropertyTypes produced 78 errors including possibly undefined track coordinates. Defer those two flags for a contract-by-contract review. No arbitrary zero substitution. Weather numbers require finite values and provider fields pass through unknown-record checks. The negative compiler project extends tsconfig.json and yields TS2322 with exit 2.

## Production output

Windows npm.cmd run build compiles Vite then bundles the Express entry using esbuild. The baseline Vite phase reported 2.27 seconds, JS 401.16 kB (124.20 gzip), CSS 45.65 kB (13.80 gzip). Final observed Vite phase 4.09 seconds, esbuild 16 ms, JS 401.65 kB (124.38 gzip), CSS 47.10 kB (14.12 gzip). These individual timings include machine load. No build warning. Logical output grew from 906,296 to 910,401 bytes. No budget asserted.

The eleven outputs are index.html, release.json, coast.json, demo-storms.json, server.cjs, server.cjs.map, three font subsets, one client JS and one stylesheet. No quality tools or fixture files are release inputs. Node production started with 73 packages and no ESLint. Missing-control import failed the isolated Vite build. Hosted behavior remains unverified.
