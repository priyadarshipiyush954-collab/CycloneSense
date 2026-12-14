# Compatibility matrix

| Profile | Local Windows x86-64 evidence | Linux x86-64 CI | Boundary |
|---|---|---|---|
| A monitoring | Node 24.20.0, npm 12.2.0, production and development installs | Debian bookworm Node 24 image | No Python, GPU, weights or research backend required. Express /health and /ready, proxied /api/capabilities. |
| B trajectory | CPython 3.12.14, NumPy 2.5.4 | Python 3.12, provider build pending | Function invocation only. No torch, pandas, image wind or training. |
| C research | CPython 3.12.14, CPU torch 2.14.1 and torchvision 0.29.1 | Python slim bookworm glibc, CP312 manylinux 2.28 wheels | FastAPI /health, /ready and /capabilities. No GPU. Wind blocked. |
| D verification | A and separate C plus test dependencies, Edge | Ubuntu 24.04, Chrome and Docker passed | Offline fixtures and tracked replay. No release dependency on pytest. |
| E training | Inventory only | Unverified | No reproducibility or scientific approval claim. |

~~~mermaid
flowchart LR
  UI[React build] --> M[Node monitoring]
  M --> G[GDACS]
  M -. optional .-> C[CPU research API]
  UI -. serverless .-> B[Python trajectory function]
  B --> N[Verified NPZ]
  C --> N
  C --> P[Restricted PT]
  D[Offline tests] --> M
  D --> B
  D --> C
~~~

package.json engines and .python-version define the supported minor families. The CI and Docker files pin tested patch targets. Node 24 fits the existing Vite toolchain and provider family. Python 3.12 matches the previous CI choice, published CPU wheel tags and provider support. The previous 3.14 test does not qualify this lock. ARM, musl, GPU and other minor versions have no release qualification. CD remains separate on Node 22 and needs owner review before any release. CI used Python 3.12.14 and Node 24.20.0 with npm 12.2.0 in the web job. Docker uses the pinned base image package manager.
