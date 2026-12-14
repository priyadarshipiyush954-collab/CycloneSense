# Measurements and recovery

Windows 11 Home x86-64, Ryzen 7 7735HS, 16,438,312,960 bytes physical memory and 3,061,260 KiB free at the later snapshot. Initial C drive free space was 13,509,947,392 bytes. The profiles share the uv cache. No CUDA, training datasets or new model weights were installed.

| Clean installation | Seconds | Logical bytes |
|---|---:|---:|
| npm build environment | 20.65 | 135,909,643 |
| npm production | about 4 | 14,167,587 |
| trajectory | 24.36 | 42,579,510 |
| research CPU | 29.97 | 590,783,305 |
| test | 16.64 | 635,706,261 |
| dist | build time not isolated | 906,260 |

One install per profile. PowerShell Stopwatch timed npm ci and uv sync excluding environment creation. Production time is npm's rounded output. Recursive file lengths may count hard links twice. npm caches were retained. uv resolution had fetched CPU wheels before sync and test reused research packages. NumPy was downloaded during sync. No cold-cache comparison.

## Local process measurements

perf_counter measured launch to first successful health response including polling. Monitoring took 0.639 s from the checkout and 0.579, 0.592 and 0.610 s from the production directory (median 0.592). The research process took 17.745 s from the checkout and 5.146 s in the final staged file selection. These startup samples use different file layouts.

HTTP fixture used one fix at 16 N, 88 E and 40 kt. Each row starts a process, then measures one first forecast and five warm requests. Times include geometry, serialization, transport and application work.

| Process | First request ms | Warm median ms | Warm range ms |
|---|---:|---:|---:|
| Isolated NumPy handler | 190.286 | 42.037 | 39.134–43.445 |
| FastAPI checkout | 100.067 | 57.909 | 48.792–60.003 |
| FastAPI selected files | 103.494 | 47.945 | 35.878–57.205 |

A separate host observer using psutil 7.2.1 sampled the production Node process and the Windows research process after a one-second idle period. Idle working sets were 63,029,248 and 314,925,056 bytes. Across ten sequential readiness requests and ten additional forecasts respectively, post-response RSS ranged from 63,029,248 to 63,193,088 and 314,929,152 to 315,592,704 bytes. Process CPU over each burst was 0.0% (below useful resolution) and 88.7% on a one-core scale. These samples do not capture peak memory. No separate loader-only timer, compressed provider bundle or production SLA measurement is available.

## Linux container samples

On GitHub Ubuntu 24.04 x86-64, one docker build --no-cache per image took 23.568 s for monitoring and 34.995 s for research. See [image identities](04_CONTAINER_PACKAGING_AND_HEALTH.md) for Docker inspect sizes. A single docker stats --no-stream sample after restart showed 24.18 MiB at 0.05% CPU and 247.9 MiB at 0.16% CPU respectively, with a 15.61 GiB limit. Time from starting the health probe to response before and after restart was 0.019/0.271 s for monitoring and 1.030/2.534 s for research. Probes started after docker run and initial verification work. They exclude part of startup. The research fixture took 51.242 ms first and 32.716 ms median warm (32.510–32.794, five samples). After restart the first took 52.145 ms and the next five had median 33.100 ms (32.899–33.345). Compressed sizes and cache footprints were not measured.

## Recovery plan, not rehearsed

Disable affected inference first. Recover reviewed lock inputs, their hashes and compatible interpreters together. Preserve Stage 2.5.3 restricted decoding, verified artifact pins, scientific labels and feed states. Restore a previously verified image only if it excludes mandatory Model A and passes the current smoke checks. CI images were ephemeral. No published rollback image was established here. Otherwise keep the service disabled and rebuild from reviewed sources. Restart local processes, rerun the matrix and verify both capability transitions and failure responses. No rollback deployment.

For cleanup inspect only the sibling cs254-trajectory, cs254-research, cs254-test and cs254-production directories created for this exercise. After stopping processes and verifying ownership, remove one disposable environment at a time, for example Remove-Item -LiteralPath ../cs254-trajectory -Recurse -WhatIf on PowerShell for a preview or rm -ri -- ../cs254-trajectory on Linux with prompts. Keep unrelated environments and global caches.
