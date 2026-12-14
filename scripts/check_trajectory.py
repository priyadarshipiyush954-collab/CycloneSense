"""Construct the selected function tree and invoke it outside the checkout."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

assert sys.version_info[:2] == (3, 12)
assert Path(".python-version").read_text().strip() == "3.12"
assert Path("requirements.txt").read_bytes() == Path("requirements/locks/trajectory-linux.txt").read_bytes()
entry = "api/predict/trajectory.py"
pattern = json.loads(Path("vercel.json").read_text())["functions"][entry]["includeFiles"]
files = [entry, *pattern.removeprefix("{").removesuffix("}").split(",")]
assert all(f.endswith(".py") or f in ("requirements.txt", "models/bob_trajectory_gru.npz", "public/coast.json") for f in files)
print("selected bytes", sum(Path(name).stat().st_size for name in files))
with tempfile.TemporaryDirectory() as directory:
    for name in files:
        target = Path(directory, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(name, target)
    subprocess.run([sys.executable, "-I", "-c", """
import importlib.util, json, runpy, threading, time, urllib.request
from http.server import HTTPServer
from pathlib import Path
assert not any(importlib.util.find_spec(p) for p in ("torch", "torchvision", "pandas", "pytest"))
assert json.loads(Path("public/coast.json").read_text())
module = runpy.run_path("api/predict/trajectory.py")
payload = json.dumps(dict(cyclone_id="fixture", observations=[dict(lat=16, lon=88, wind_kt=40)])).encode()
with HTTPServer(("127.0.0.1", 0), module["handler"]) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = "http://127.0.0.1:%s" % server.server_port
    for i in range(6):
        start = time.perf_counter()
        with urllib.request.urlopen(urllib.request.Request(url, payload, {"Content-Type":"application/json"}), timeout=20) as r:
            body = json.load(r)
        assert body["runtime"] == "numpy" and body["source"] == "trained-sequence-model"
        assert body["release"]["runtimeProfile"] == "trajectory-function"
        print("request ms", round(1000*(time.perf_counter()-start), 3))
    server.shutdown()
from app.trajectory import TrajectoryEngine
missing = TrajectoryEngine("absent/bob_trajectory_gru.pt")
assert missing.forecast("fixture", json.loads(payload)["observations"])["source"] == "physics-extrapolation"
"""], cwd=directory, check=True)
