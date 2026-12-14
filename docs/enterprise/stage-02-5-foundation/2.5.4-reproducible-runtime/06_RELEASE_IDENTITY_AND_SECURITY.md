# Process identity and artifact security

server/release.ts reads the package lock SHA-256 once at startup. Vite emits /release.json for the frontend build, Express exposes monitoring metadata on /health and /api/health, and the serverless capability handler reports only its worker. app/release.py returns the platform research lock digest on /ready and /capabilities or the root serving lock digest on successful trajectory function responses. application, runtimeProfile, runtimeVersion, commitSha and dependencyLockSha256 describe software. Python also reports artifactPolicyVersion 1. Build time is omitted. No process reads Git at runtime.

Use RELEASE_SHA only from a trusted builder or VERCEL_GIT_COMMIT_SHA from the platform. Only 40 lowercase hexadecimal characters pass validation. Unknown identity or absent lock yields null. The local uncommitted builds reported null. A fixture tested valid, malformed and missing revision inputs. The release digest identifies the packaged lock, not a live attestation of every installed file. Independent deployments may differ.

## Filesystem checks

ml/artifacts.py inspects ancestors, root and file for links and reparse points. Opening uses no-follow and nonblocking flags where provided. The opened descriptor must be regular and match the inspected device and inode. The verifier hashes a bounded snapshot and decodes those bytes. Archive limits, NumPy pickle prohibition and CPU weights-only decoding remain. Both tracked SHA-256 values were checked against PINS. Windows root and ancestor junctions, replacement during opening and snapshot replacement passed. Windows lacked file-link creation permission. Linux test_link_escape now fails on creation error and runs explicitly in CI. Linux execution is blocked.

Directory traversal checks are not a kernel sandbox. Concurrent parent changes, mounts, hard links, resource exhaustion and compromise of the manifest itself require trusted read-only storage and separate review. Integrity cannot establish training custody, rights, eligibility or accuracy. No model has operational approval.
