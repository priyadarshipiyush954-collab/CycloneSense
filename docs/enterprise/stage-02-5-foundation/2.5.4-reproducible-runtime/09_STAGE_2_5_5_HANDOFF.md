# Handoff pending owner review

No Stage 2.5.5 work has started. Preserve the Windows 24.20.0 Node, npm 12.2.0 and CPython 3.12.14 results in [the ledger](07_TEST_MATRIX_AND_RESULTS.md). Reproduce npm ci --ignore-scripts --no-audit --no-fund, npm run test:web, npm run typecheck and npm run build before proposing frontend changes. Baseline is 85 passing web tests, passing TypeScript and build, and 15 local Edge fixture scenarios. The current lint command only echoes success.

## Prerequisites

1. Preserve the approved Stage 2.5.4 branch exclusion. Review preview policy separately for any future branch and review the Node 22 CD toolchain before release.
2. Retain the passing Ubuntu gates from run 49227715105, including 218 Python tests, the mandatory file-link check, clean images, restarts and the container-backed capability check.
3. Verify provider packaging when tooling permits. Investigate OpenTelemetry, Starlette and Pillow deprecations without relaxing model checks.
4. Obtain explicit owner review before Stage 2.5.5.

Future frontend work should inventory lint findings separately, check accessibility and keyboard behavior, preserve the outage and provenance fixtures and keep CI independent of deployment. Scientific ownership, pilot, source rights and Model A custody remain open.
