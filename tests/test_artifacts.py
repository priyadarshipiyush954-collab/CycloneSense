"""Offline tests for repository identity, failure states and restricted inference."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import hashlib
import io
from pathlib import Path
import threading
import zipfile

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image
import pytest
import torch

import app.main as api
from app.trajectory import TrajectoryEngine, InvalidOutput
from ml import artifacts as policy
from ml.numpy_forecaster import NumpyForecaster
from ml.trajectory_model import load_forecaster

DATA = b"synthetic identity test"
SPEC = policy.Manifest("example.npz", hashlib.sha256(DATA).hexdigest(), len(DATA), "numpy")
FIX = [{"lat": 16, "lon": 88, "wind_kt": 40}]


def test_snapshot_survives_replacement(tmp_path):
    path = tmp_path / SPEC.filename
    path.write_bytes(DATA)
    verified = policy.verified_bytes(tmp_path, SPEC)
    path.write_bytes(b"x" * len(DATA))
    assert verified == DATA
    with pytest.raises(policy.Rejected, match="INTEGRITY"):
        policy.verified_bytes(tmp_path, SPEC)
    with pytest.raises(policy.Rejected, match="UNVERIFIED"):
        policy.load_verified(tmp_path, SPEC)


@pytest.mark.parametrize("spec", [
    None, {}, replace(SPEC, schema=2), replace(SPEC, sha256=None), replace(SPEC, sha256="short"),
    replace(SPEC, sha256="0" * 64), replace(SPEC, size=1), replace(SPEC, size=policy.MAX_BYTES + 1),
    replace(SPEC, filename="../example.npz"), replace(SPEC, filename="/tmp/example.npz"),
    replace(SPEC, filename="C:/example.npz"), replace(SPEC, filename="example.pkl"),
    replace(SPEC, architecture="other"), replace(SPEC, input_schema="other"),
    replace(SPEC, output_schema="other"), replace(SPEC, preprocessing="other"),
])
def test_manifest_rejections(tmp_path, spec):
    (tmp_path / SPEC.filename).write_bytes(DATA)
    with pytest.raises(policy.Rejected):
        policy.verified_bytes(tmp_path, spec)


def test_missing_and_directory(tmp_path):
    with pytest.raises(FileNotFoundError):
        policy.verified_bytes(tmp_path, SPEC)
    (tmp_path / SPEC.filename).mkdir()
    with pytest.raises(policy.Rejected):
        policy.verified_bytes(tmp_path, SPEC)


def test_link_escape(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    target = tmp_path / "outside"
    target.write_bytes(DATA)
    try:
        (root / SPEC.filename).symlink_to(target)
    except OSError:
        import sys
        if sys.platform.startswith("linux"):
            raise
        pytest.skip("Symlink creation unavailable")
    with pytest.raises(policy.Rejected):
        policy.verified_bytes(root, SPEC)


def test_bounded_archive():
    with pytest.raises(zipfile.BadZipFile):
        policy.archive(DATA, "numpy")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("large", bytes(policy.MAX_EXPANDED + 1))
    with pytest.raises(policy.Rejected):
        policy.archive(buffer.getvalue(), "numpy")


@pytest.mark.parametrize("bad", [None, np.zeros(1), np.zeros((64, 7), dtype=np.int32),
                                  np.array(["fixture"], dtype=object), np.full((64, 7), np.nan, dtype=np.float32)])
def test_invalid_arrays(bad):
    data = policy.verified_bytes(Path("models"), policy.PINS[0])
    with np.load(io.BytesIO(data), allow_pickle=False) as archive:
        arrays = dict(archive)
    if bad is None:
        del arrays["tabular.0.weight"]
    else:
        arrays["tabular.0.weight"] = bad
    fixture = io.BytesIO()
    np.savez(fixture, **arrays)
    fixture.seek(0)
    with pytest.raises(ValueError):
        NumpyForecaster.load(fixture)


@pytest.mark.parametrize("bad", [None, torch.zeros(1), torch.zeros((64, 7), dtype=torch.int32),
                                  torch.full((64, 7), float("inf"))])
def test_bad_tensor_and_restricted_loading(monkeypatch, bad):
    data = policy.verified_bytes(Path("models"), policy.PINS[1])
    checkpoint = torch.load(io.BytesIO(data), weights_only=True, map_location="cpu")
    state = checkpoint["model_state_dict"]
    if bad is None:
        del state["tabular.0.weight"]
    else:
        state["tabular.0.weight"] = bad
    calls = []

    def restricted(*args, **kwargs):
        calls.append(kwargs)
        return checkpoint

    monkeypatch.setattr(torch, "load", restricted)
    with pytest.raises(ValueError):
        load_forecaster(io.BytesIO())
    assert calls == [{"weights_only": True, "map_location": "cpu"}]


def test_concurrent_initialization(monkeypatch):
    engine = TrajectoryEngine()
    assert engine.state == "unknown"
    started, release = threading.Event(), threading.Event()
    calls = []
    original = policy.load_verified

    def controlled(root, spec):
        calls.append(spec)
        started.set()
        assert release.wait(5)
        return original(root, spec)

    monkeypatch.setattr(policy, "load_verified", controlled)
    with ThreadPoolExecutor(4) as pool:
        futures = [pool.submit(lambda: engine.available) for _ in range(4)]
        assert started.wait(5) and engine.state == "loading"
        release.set()
        assert all(f.result() for f in futures)
    assert calls == [policy.PINS[0]]
    assert engine.identity == policy.PINS[0].sha256
    assert engine.state == "ready"


@pytest.mark.parametrize("failure,state", [(ImportError(), "unsupported_runtime"), (RuntimeError(), "failed"),
                                           (ValueError(), "incompatible")])
def test_failure_is_cached(monkeypatch, failure, state):
    calls = []

    def refuse(*args):
        calls.append(1)
        raise failure

    monkeypatch.setattr(policy, "load_verified", refuse)
    engine = TrajectoryEngine()
    assert not engine.available and not engine.available
    assert engine.state == state and len(calls) == 1


def test_mismatch_prevents_loader_and_labels_fallback(tmp_path, monkeypatch):
    (tmp_path / policy.PINS[0].filename).write_bytes(bytes(policy.PINS[0].size))
    monkeypatch.setattr(NumpyForecaster, "load", lambda *_: pytest.fail("unexpected decode"))
    engine = TrajectoryEngine(tmp_path / policy.PINS[1].filename)
    result = engine.forecast("fixture", FIX)
    assert engine.state == "verification_failed"
    assert result["provenance"]["fallbackReason"] == "ARTIFACT_INTEGRITY_FAILED"
    assert result["provenance"]["sourceClass"] == "heuristic_estimate"
    assert result["provenance"]["officialAvailability"] == "not_integrated"


@pytest.mark.parametrize("state,code", [("missing", "ARTIFACT_MISSING"), ("disabled", "MODEL_DISABLED"),
                                        ("unverified", "ARTIFACT_UNVERIFIED")])
def test_optional_wind_failure(monkeypatch, state, code):
    client = TestClient(api.app)
    monkeypatch.setattr(api, "_wind_state", state)
    wind = client.get("/capabilities").json()["capabilities"][0]
    assert wind["reasonCode"] == code and not wind["available"]
    stream = io.BytesIO()
    Image.new("RGB", (8, 8)).save(stream, "PNG")
    response = client.post("/predict/wind", files={"file": ("fixture.png", stream.getvalue(), "image/png")},
                           data={"pressure_hpa": 950})
    assert response.status_code == 503 and response.json()["code"] == code
    assert "predicted_wind_kt" not in response.text and "Traceback" not in response.text
    assert str(Path.cwd()) not in response.text
    assert client.get("/health").status_code == 200


def test_invalid_model_shape(monkeypatch):
    engine = TrajectoryEngine()
    monkeypatch.setattr(engine, "_model_deltas", lambda _: (np.zeros(1), np.zeros(1)))
    with pytest.raises(InvalidOutput):
        engine.forecast("fixture", FIX)


def test_directory_junction_escape(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / SPEC.filename).write_bytes(DATA)
    root = tmp_path / "junction"
    import sys
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(outside), str(root))
    else:
        root.symlink_to(outside, target_is_directory=True)
    with pytest.raises(policy.Rejected, match="UNVERIFIED"):
        policy.verified_bytes(root, SPEC)


def test_no_unrestricted_retry(monkeypatch):
    calls = []

    def reject(*args, **kwargs):
        calls.append(kwargs)
        raise RuntimeError("restricted decoder refused fixture")

    monkeypatch.setattr(torch, "load", reject)
    with pytest.raises(RuntimeError):
        load_forecaster(io.BytesIO(DATA))
    assert calls == [{"map_location": "cpu", "weights_only": True}]


def test_unexpected_inference_detail_is_private(monkeypatch):
    def broken(*args):
        raise ValueError("internal path /private/checkpoint")

    monkeypatch.setattr(api.trajectory_engine, "forecast", broken)
    result = TestClient(api.app).post("/predict/trajectory", json={"cyclone_id": "fixture", "observations": FIX})
    assert result.status_code == 422
    assert "/private/" not in result.text


def test_ancestor_link(tmp_path):
    import sys
    outside = tmp_path / "outside"
    root = outside / "nested"
    root.mkdir(parents=True)
    (root / SPEC.filename).write_bytes(DATA)
    alias = tmp_path / "alias"
    if sys.platform == "win32":
        import _winapi
        _winapi.CreateJunction(str(outside), str(alias))
    else:
        alias.symlink_to(outside, target_is_directory=True)
    with pytest.raises(policy.Rejected, match="UNVERIFIED"):
        policy.verified_bytes(alias / "nested", SPEC)


def test_opened_file_must_match_inspection(tmp_path, monkeypatch):
    path = tmp_path / SPEC.filename
    path.write_bytes(DATA)
    original = policy.os.open

    def swap(name, flags):
        path.rename(tmp_path / "first")
        path.write_bytes(DATA)
        return original(name, flags)

    with monkeypatch.context() as patch:
        patch.setattr(policy.os, "open", swap)
        with pytest.raises(policy.Rejected, match="UNVERIFIED"):
            policy.verified_bytes(tmp_path, SPEC)


def test_release_metadata(monkeypatch):
    monkeypatch.delenv("VERCEL_GIT_COMMIT_SHA", raising=False)
    monkeypatch.delenv("RELEASE_SHA", raising=False)
    client = TestClient(api.app)
    assert client.get("/ready").json()["release"]["commitSha"] is None
    monkeypatch.setenv("RELEASE_SHA", "private/path")
    assert client.get("/capabilities").json()["release"]["commitSha"] is None
    monkeypatch.setenv("RELEASE_SHA", "a" * 40)
    result = client.get("/ready").json()
    assert result["ready"] and result["release"]["commitSha"] == "a" * 40
    assert result["release"]["runtimeProfile"] == "research-api"
