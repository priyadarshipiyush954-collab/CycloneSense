# Image inputs and acceptance

Public Docker Hub tag metadata returned the following manifest digests on 2026-12-14. These identify base selections only.

- node:24.20.0-bookworm-slim@sha256:ba849c60be29959425b8734d57b8b4b7d56f98edd9504c9af091d5281095a71e
- python:3.12.14-slim-bookworm@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e

The monitoring build compiles with development packages, then installs production dependencies separately with the base image's bundled npm. Only dist and production packages accompany the manifests. Vite is imported only in development. USER node runs port 3000. The research image installs binary wheels with hashes, checks consistency and uses UID/GID 10001 on 8000. No compiler, training stack or startup fetch is required. The context starts deny-all. Selected source, labels, coast.json, demo-storms.json and the pinned GRU NPZ/PT are included. No Model A COPY. Future custody review should approve a read-only artifact directory and signed or reviewed identities before any loader changes. Mounting a file alone cannot activate wind.

Both images check /ready. The production monitor requires built HTML, coast and replay files. Python checks for coast and replay after module imports. Presence checks do not validate scientific content. /health stays independent of optional weights, feed freshness and peer availability. Native tests verified 503 for missing upstream capability, cold sequence state and transition to verified NumPy. Compose binds host ports to loopback. Monitoring can start alone.

## Execution boundary

Windows lacked Docker. The Ubuntu 24.04 Docker job executed bash scripts/check_containers.sh against the PR test merge. Both no-cache builds ran locally on the runner. Both passed UID, readiness and health checks on loopback, graceful stop and restart. The isolated monitor served replay with its research peer absent. The API verified both decoders, reported missing wind and transitioned from cold to verified NumPy on requests. The browser repeated all 15 fixtures and passed the additional container capability case.

| Image | Docker image ID | Inspect size in bytes |
|---|---|---:|
| monitoring | sha256:cb16e10b7ac27ef31572b9346cf70dda10e5258125d5af1bb19bae429d0665b7 | 246318134 |
| research-api | sha256:8ca24eeaaa1309803ff96e6d1132bb94878e0aabe80cefef6fbb10bdb9630a3a | 1111822856 |

[Docker job logs](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/49227715105/job/151444296307). The images were ephemeral and unpublished. An earlier Windows copy of the selected research files reported a null lock digest when given only the Linux lock. Using the Windows lock passed.
