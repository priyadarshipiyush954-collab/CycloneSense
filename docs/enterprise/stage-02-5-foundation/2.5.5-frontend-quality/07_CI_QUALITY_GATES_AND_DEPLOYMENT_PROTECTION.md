# Enforcement and publication

The read-only CI app job uses Ubuntu 24.04, Node 24.20.0, npm 12.2.0 and locked installation with scripts disabled. It checks the lock, npm ls, installed Chrome, npm run quality and both evidence counts. Only successful builds supply dist to the Docker job. Python retains isolated lightweight and test installations, pip checks, Linux symlink validation and the selected regression suite. Docker retains production-only installation, non-root execution, readiness, inference, graceful shutdown, restart and container capability checks. No continue-on-error, pull_request_target, deployment credentials or registry publishing added.

The quality chain fails on lint warnings, compiler failures, previous regressions, build errors, component assertions, axe violations, keyboard or width regressions, CLI fixture failures and missing negative-control diagnostics. See [08](08_TEST_MATRIX_RESULTS_AND_LIMITATIONS.md). Branch protection is independent and unverified. Owners should consider requiring app, python and docker checks after reviewing job identities. No ruleset edits.

## Deployment boundary

The unchanged CD workflow listens on main, release tags and manual dispatch. Render's hook is confined to the main deployment job. No Pages workflow or render.yaml found. No Cloud Build or manual deployment invoked. The [Vercel Git configuration](https://vercel.com/docs/project-configuration/git-configuration) supports exact branch exclusions. The existing Stage 2.5.4 rule remains and only feat/stage-2-5-5-frontend-quality was added as false. The same pattern previously prevented preview creation. A pre-push branch deployment query returned no results. Neither a draft flag nor passing CI is deployment protection.

[Run 49480564643](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49480564643) passed all three jobs for the implementation. Chrome 158.0.8127.88 ran the app matrix. Repeated branch deployment queries after push and PR creation found no Vercel deployments. The draft targets main and remains unmerged. No project settings, secrets or production permissions changed.
