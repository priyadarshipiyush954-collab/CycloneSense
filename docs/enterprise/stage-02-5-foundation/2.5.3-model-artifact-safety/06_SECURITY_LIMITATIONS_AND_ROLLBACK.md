# Security boundaries and rollback

The threat model includes unexpected files in the configured model directory, malformed archives, swapped paths, oversized uploads, incompatible parameters, duplicate initialization and public exception disclosure. Production selection is fixed in ml/artifacts.py. Source code, reviewed Git revision, interpreter, dependencies and the parent installation directory form the trusted base. A compromised deployment that can rewrite the pins can defeat this policy.

The serving boundary checks the root and file for redirection and loads an immutable verified snapshot. This prevents a later file replacement from changing decoder input. It does not supply an OS sandbox, prevent every filesystem race or enforce hard memory, execution-time or CPU quotas. ZIP directory limits supplement the exact digest requirement. Offline developer utilities remain separate and require trusted inputs. Migrate legacy objects only from a separately authenticated source in an isolated reviewed conversion process. Never enable unrestricted deserialization on the service.

The actual file symlink creation test was unavailable on this Windows host. Directory junction rejection passed. Repeat the former on a link-capable runner. Model A custody, dataset custody, commercial rights, scientific ownership, pilot and operating domain remain open. Byte identity cannot establish skill, approval or licensing.

## Recovery

Keep monitoring available and disable affected research routes at the service boundary. Restore reviewed application code and matching pinned artifacts together, restart workers and repeat the offline suite. If reverting this stage, keep learned routes offline until an equivalent verification boundary exists. The previous loader allowed unrestricted PyTorch decoding. No schema migration, model replacement or training is required.
