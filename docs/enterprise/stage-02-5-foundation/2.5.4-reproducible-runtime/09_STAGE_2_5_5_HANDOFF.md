# Handoff held for runtime acceptance

No Stage 2.5.5 work has started. Preserve the Windows 24.20.0 Node, npm 12.2.0 and CPython 3.12.14 results in [the ledger](07_TEST_MATRIX_AND_RESULTS.md). Reproduce npm ci --ignore-scripts --no-audit --no-fund, npm run test:web, npm run typecheck and npm run build before proposing frontend changes. Baseline is 85 passing web tests, passing TypeScript and build, and 15 local Edge fixture scenarios. The current lint command only echoes success.

## Prerequisites

1. Obtain a publication path that cannot create previews. Keep production and CD permissions unchanged. Check the independent Node 22 CD toolchain before any eventual release.
2. Execute CI on Linux x86-64, including the mandatory file-link test, locked installations, Docker no-cache builds, runtime UID checks, missing Model A, restart and browser integration. Attach actual image IDs, sizes and results.
3. Verify local provider packaging if supported. Investigate OpenTelemetry, Starlette and Pillow deprecations separately. Do not relax hash or model controls.
4. Get explicit review of the completed runtime gates before starting the frontend stage.

A future frontend proposal should scope real lint rules to maintained TypeScript and React, inventory existing violations separately, check accessibility and keyboard behavior, preserve the outage and provenance fixtures and keep CI verification independent of deployment. No agreed scientific owner, pilot, source rights or Model A custody has been established.
