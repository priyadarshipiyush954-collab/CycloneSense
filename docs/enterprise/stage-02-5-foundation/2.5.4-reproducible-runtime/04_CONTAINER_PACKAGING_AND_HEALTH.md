# Image inputs and acceptance

Public Docker Hub tag metadata returned the following manifest digests on 2026-12-14. These identify base selections only.

- node:24.20.0-bookworm-slim@sha256:ba849c60be29959425b8734d57b8b4b7d56f98edd9504c9af091d5281095a71e
- python:3.12.14-slim-bookworm@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e

The monitoring build compiles with development packages, then installs production dependencies separately with the base image's bundled npm. Only dist and production packages accompany the manifests. Vite is imported only in development. USER node runs port 3000. The research image installs binary wheels with hashes, checks consistency and uses UID/GID 10001 on 8000. No compiler, training stack or startup fetch is required. The context starts deny-all. Selected source, labels, coast.json, demo-storms.json and the pinned GRU NPZ/PT are included. No Model A COPY. Future custody review should approve a read-only artifact directory and signed or reviewed identities before any loader changes. Mounting a file alone cannot activate wind.

Both images check /ready. The production monitor requires built HTML, coast and replay files. Python checks for coast and replay after module imports. Presence checks do not validate scientific content. /health stays independent of optional weights, feed freshness and peer availability. Native tests verified 503 for missing upstream capability, cold sequence state and transition to verified NumPy. Compose binds host ports to loopback. Monitoring can start alone.

## Execution boundary

docker version could not run because Docker was not found. No Docker daemon, build, startup, runtime UID check, graceful stop, restart, image size or final image ID verified. Git Bash syntax check passed for scripts/check_containers.sh. Run bash scripts/check_containers.sh in a disposable Linux checkout after npm build with CHROMIUM_BIN set. It builds without layer reuse, tests each image on loopback, checks UID and both pinned decoders, stops and restarts, then exercises browser capability integration. No push. A temporary Windows copy of the Python file selection needed the Windows research lock for Windows metadata. With only the Linux lock it returned null and the check failed as designed. Adding the matching lock passed. This is native evidence only.
