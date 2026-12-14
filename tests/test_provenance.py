from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from app.main import app
from app.provenance import describe, valid_time
from app.trajectory import TrajectoryEngine

client = TestClient(app)
fix = {"lat": 15, "lon": 85, "wind_kt": 50, "timestamp": "2020-01-01T01:00:00+01:00"}


def test_synthetic_official_requires_evidence():
    with pytest.raises(ValueError):
        describe("official_advisory", "fixture", "fixture", [])
    meta = describe("official_advisory", "fixture", "fixture", ["Synthetic test"],
                    issuer="Fixture agency", sourceRef="urn:fixture")
    assert meta["operationalEligibility"] == "not_approved"
    assert valid_time(fix["timestamp"], 6) == "2020-01-01T06:00:00+00:00"
    assert valid_time("invalid", 6) is None


def test_trajectory_method_and_time(tmp_path):
    body = client.post("/predict/trajectory", json={"cyclone_id": "fixture", "observations": [fix]}).json()
    assert body["provenance"]["officialAvailability"] == "not_integrated"
    assert body["provenance"]["modelVersion"] is None
    assert body["waypoints"][0]["validAt"] == valid_time(fix["timestamp"], 6)
    expected = "experimental_prediction" if body["runtime"] != "none" else "heuristic_estimate"
    assert body["provenance"]["sourceClass"] == expected
    fallback = TrajectoryEngine(tmp_path / "absent.pt").forecast("fixture", [dict(fix, timestamp=None)])
    assert fallback["provenance"]["sourceClass"] == "heuristic_estimate"
    assert fallback["waypoints"][0]["validAt"] is None
    assert fallback["provenance"]["model"] is None


def test_pattern_has_no_physical_measurement():
    image = BytesIO()
    Image.new("RGB", (8, 8)).save(image, "PNG")
    result = client.post("/predict/pattern", files={"file": ("sample.png", image.getvalue(), "image/png")}).json()
    assert result["provenance"]["sourceClass"] == "heuristic_estimate"
    assert "uncalibrated" in result["disclaimer"]
    assert result["min_brightness_temp_kelvin"] is result["estimated_central_pressure_hpa"] is None


def test_example_exports_are_isolated():
    for route in ("geojson", "bulletin"):
        assert client.get("/export/" + route + "?cyclone_id=REAL").status_code == 422
    props = client.get("/export/geojson").json()["features"][0]["properties"]
    assert props["cyclone_id"] == "demo"
    assert props["provenance"]["sourceClass"] == "synthetic_example"
    assert props["provenance"]["calculation"]["referenceTime"] is None
    assert client.get("/export/bulletin").text.startswith("SYNTHETIC EXAMPLE")
    assert client.get("/cyclones/active").json()["currentCount"] is None


def test_declared_inputs_and_legacy_extension():
    response = client.post("/predict/forecast", json={"cyclone_id": "fixture", "observations": [
        {"lat": 15, "lon": 85, "wind_kts": 50, "pressure_hpa": 990, "inputSource": "ibtracs"}]})
    assert response.status_code == 200
    result = response.json()
    assert result["provenance"]["callerDeclaredSources"] == ["ibtracs"]
    assert result["prognostic_trajectory"][-1]["sourceClass"] == "heuristic_estimate"
    assert result["prognostic_trajectory"][-1]["validAt"] is None
    assert client.post("/predict/trajectory", json={"cyclone_id": "fixture", "observations": [fix, fix]}).status_code == 422
