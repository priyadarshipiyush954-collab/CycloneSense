# Stage 2.5.4 · Reproducible runtime

**BLOCKED — 2026-12-14.** Started on clean origin/main at 8b9aa9bb29057da6283d2d5a7cf6517936c22f65, the merge of PR 54. All local test builds used that revision plus this branch's working changes. No immutable build SHA was supplied. The Git commit containing this ledger identifies the submitted source.

Windows x64 verified the Node monitor with and without dev dependencies, the NumPy-only function, the CPU research API and the selected test environment. Legacy training inputs remain separate. See [profiles](02_SUPPORTED_RUNTIME_PROFILES.md) and [results](07_TEST_MATRIX_AND_RESULTS.md). The change removes the mandatory Model A copy, pins two image bases, locks transitive Python wheels, isolates training imports and adds readiness and per-process release information.

## Release decision

Required gates 9, 10 and 16 cannot pass here. Docker is absent and no Linux distribution was listed by WSL. Linux runtime installations, container lifecycle and container-backed browser checks await an isolated runner. No provider build or hosted execution. Existing GitHub CD publishes on main or tags and can be manually dispatched. Vercel history shows ready previews on the previous three foundation feature branches, including feat/stage-2-5-3-model-artifact-safety. Publication is held to avoid another preview. No hosting setting was changed.

No artifact, dataset, secret, training run, merger, deployment, image publication or scientific approval was added. Stage 2.5.5 remains deferred. Future verification must retain all previous provenance, feed and artifact gates.
