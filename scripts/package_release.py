"""Offline packaging check. Writes only into the specified new output directory."""
from datetime import datetime, timezone
import json
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys

target = Path(sys.argv[1])
target.mkdir(mode=0o700)
config = json.loads(Path("vercel.json").read_text())
assert config["git"]["deploymentEnabled"]["feat/batch-05-production-launch-readiness"] is False
assert config["outputDirectory"]=="dist" and Path("dist/index.html").is_file()
assert "api/predict/trajectory.py" in config["functions"]
assert any(h["key"]=="Content-Security-Policy" for h in config["headers"][0]["headers"])
backend = sys.argv[2]
if not re.fullmatch(r"https://[a-z0-9-]+(?:[.][a-z0-9-]+)+",backend):
    raise ValueError("reviewed HTTPS enterprise origin required")
config["rewrites"]=[{"source":"/api/v1/:path*","destination":backend+"/api/v1/:path*"}]
(target/"vercel.json").write_text(json.dumps(config,indent=2))
files = [Path("package-lock.json"),*Path("requirements/locks").glob("*.txt"),
         *[p for p in Path("dist").rglob("*") if p.is_file()]]
revision = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
assert json.loads(Path("dist/release.json").read_text())["commitSha"]==revision
manifest = dict(revision=revision,built=datetime.now(timezone.utc).isoformat(),
    version=json.loads(Path("package.json").read_text())["version"],schema="006",artifact_policy=1,
    profiles=["frontend-build","monitoring","enterprise","worker","research-api"],
    hashes={p.as_posix():sha256(p.read_bytes()).hexdigest() for p in files})
(target/"manifest.json").write_text(json.dumps(manifest,sort_keys=True))
print("Verified release",revision,len(files),"files")
