# Stage 2.5.4 · Reproducible runtime

**PASS — 2026-12-14.** Started on clean origin/main at 8b9aa9bb29057da6283d2d5a7cf6517936c22f65, the merge of PR 54. All local test builds used that revision plus this branch's working changes. No immutable build SHA was supplied. The Git commit containing this ledger identifies the submitted source.

Windows x64 verified the Node monitor with and without dev dependencies, the NumPy-only function, the CPU research API and the selected test environment. Legacy training inputs remain separate. See [profiles](02_SUPPORTED_RUNTIME_PROFILES.md) and [results](07_TEST_MATRIX_AND_RESULTS.md). The change removes the mandatory Model A copy, pins two image bases, locks transitive Python wheels, isolates training imports and adds readiness and per-process release information.

## Release decision

[Run 49227715105](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49227715105) passed on Ubuntu 24.04, including gates 9, 10 and 16. The Windows host lacks Docker and a WSL distribution. CI supplied Linux and container execution. The user authorized an exact branch exclusion in vercel.json. [Draft PR 55](https://github.com/priyadarshipiyush954-collab/CycloneSense/pull/55) targets main. The Vercel branch query returned no deployments. No image publication, merge, training, Model A download, scientific approval or Stage 2.5.5 work occurred.

Scope covers software runtime acceptance. Provider builds and operational forecasting remain unverified. The initial implementation was e0325623b6c78fc48f227b7e189136e28723e563, followed by exclusion 5fc547ebb253bf8d7e5d793270cd7c73a8a7a60e. See the ledger for the CI test merge revision.
