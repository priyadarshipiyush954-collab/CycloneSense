"""Identify this process only. Never infer model or feed state from a build."""
import hashlib
import os
from pathlib import Path
import platform
import re


def release(profile):
    sha = os.getenv("RELEASE_SHA", os.getenv("VERCEL_GIT_COMMIT_SHA", ""))
    root = Path(__file__).resolve().parents[1]
    lock = root / "requirements.txt"
    if profile == "research-api":
        target = "windows" if platform.system() == "Windows" else "linux"
        lock = root / "requirements" / "locks" / f"research-{target}.txt"
    try:
        digest = hashlib.sha256(lock.read_bytes()).hexdigest()
    except OSError:
        digest = None
    return dict(application="CycloneSense", runtimeProfile=profile,
                runtimeVersion=platform.python_version(), artifactPolicyVersion=1,
                commitSha=sha if re.fullmatch("[0-9a-f]{40}", sha) else None,
                dependencyLockSha256=digest)
