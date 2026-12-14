"""Loopback smoke for native or Docker-backed services. Run from the repository."""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request


def request(port, path, body=None, expected=200):
    url = f"http://127.0.0.1:{port}/{path}"
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                 {"Content-Type": "application/json"})
    try:
        response = urllib.request.urlopen(req, timeout=8)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        assert response.status == expected, (path, response.status)
        return json.load(response)


def check(role, port):
    for _ in range(240):
        try:
            health = request(port, "health")
            break
        except (urllib.error.URLError, ConnectionResetError):
            time.sleep(.25)
    else:
        raise RuntimeError("Service did not start")
    print(role, "health after seconds", round(time.perf_counter() - start, 3))
    assert health["status"] == "ok"
    ready = request(port, "ready")
    assert ready["ready"]
    if role == "monitoring":
        identity = health["release"]
        assert request(port, "release.json")["runtimeProfile"] == "frontend-build"
        assert request(port, "demo-storms.json")
        assert request(port, "api/capabilities", expected=503)["code"] == "CAPABILITIES_UNAVAILABLE"
    else:
        identity = ready["release"]
        states = {c["id"]: c for c in request(port, "capabilities")["capabilities"]}
        assert states["image_wind_regression"]["state"] == "missing"
        assert not states["trajectory_sequence"]["available"]
        fixture = dict(cyclone_id="fixture", observations=[dict(lat=16, lon=88, wind_kt=40)])
        for _ in range(6):
            now = time.perf_counter()
            forecast = request(port, "predict/trajectory", fixture)
            assert forecast["runtime"] == "numpy"
            print("request ms", round(1000*(time.perf_counter()-now), 3))
        states = {c["id"]: c for c in request(port, "capabilities")["capabilities"]}
        assert states["trajectory_sequence"]["artifactVerified"] is True
        assert not states["image_wind_regression"]["available"]
    assert identity["runtimeProfile"] == role and len(identity["dependencyLockSha256"]) == 64
    assert identity["commitSha"] == os.getenv("RELEASE_SHA", os.getenv("VERCEL_GIT_COMMIT_SHA"))
    print(identity)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=["monitoring", "research-api"])
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--local", action="store_true")
    args = parser.parse_args()
    start = time.perf_counter()
    if args.local:
        cmd = (["node", "dist/server.cjs"] if args.role == "monitoring" else
               [sys.executable, "run_server.py", "--host", "127.0.0.1", "--port", str(args.port)])
        env = dict(os.environ, PORT=str(args.port), NODE_ENV="production",
                   PYTHON_API_URL="http://127.0.0.1:1")
        with subprocess.Popen(cmd, env=env) as child:
            try:
                check(args.role, args.port)
                assert child.poll() is None
            finally:
                child.terminate()
    else:
        check(args.role, args.port)
