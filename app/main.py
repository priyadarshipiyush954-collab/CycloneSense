"""FastAPI entry point for CycloneSense AI."""
from __future__ import annotations
import hashlib, io, logging, threading, time
from pathlib import Path
from fastapi import FastAPI, Form, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from starlette.concurrency import run_in_threadpool
from PIL import Image, ImageStat, UnidentifiedImageError
from app.schemas import (
    ForecastRequest, ForecastResponse, PatternResponse, HealthResponse,
    TrajectoryRequest, TrajectoryResponse, WindMultiMetric, WindPredictionResponse,
)
from app.provenance import describe
from app.model import engine
from app.trajectory import engine as trajectory_engine
from app.trajectory import pressure_from_wind, wind_from_pressure
from data.build_dataset import category as wind_category
from ml.wind_inference import (
    InvalidWindImageError, NonFiniteModelOutputError, load_wind_model,
    predict_wind, preprocess_wind_image,
)

START_TIME = time.time()
CLASSES = ["clear", "developing", "curved_band", "central_dense_overcast", "eye", "sheared", "dissipating"]
MAX_WIND_UPLOAD_BYTES = 10 * 1024 * 1024
_wind_model = None
_wind_device = None
_wind_model_lock = threading.Lock()
LOGGER = logging.getLogger(__name__)


def _get_wind_model():
    """Load Model A at most once per API process; failures are retried on next request."""
    global _wind_model, _wind_device
    if _wind_model is None:
        with _wind_model_lock:
            if _wind_model is None:
                model, device = load_wind_model()
                _wind_model, _wind_device = model, device
    return _wind_model, _wind_device

def analyze_uploaded_image(data: bytes) -> dict:
    try:
        image = Image.open(io.BytesIO(data)).convert("L")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("The uploaded file is not a valid readable image.") from exc
    image.thumbnail((256, 256))
    stat = ImageStat.Stat(image)
    mean, std = stat.mean[0] / 255.0, stat.stddev[0] / 255.0
    hist = image.histogram(); total = max(1, image.width * image.height)
    dark, bright = sum(hist[:64]) / total, sum(hist[192:]) / total
    scores = {name: 0.01 for name in CLASSES}
    if std < 0.10: scores["clear"] = 0.78
    elif std > 0.30 and bright > 0.20 and dark > 0.08: scores["eye"], scores["central_dense_overcast"] = 0.62, 0.16
    elif bright > 0.38: scores["central_dense_overcast"], scores["developing"] = 0.58, 0.18
    elif std > 0.20: scores["curved_band"], scores["developing"] = 0.48, 0.25
    else: scores["developing"], scores["dissipating"] = 0.42, 0.24
    s = sum(scores.values()); probs = {k: round(v/s, 4) for k,v in scores.items()}; pattern = max(probs, key=probs.get)
    small = image.resize((12,12)); px = list(small.getdata()); grid = [[abs(px[r*12+c]/255.0-mean) for c in range(12)] for r in range(12)]; m = max(max(row) for row in grid) or 1.0; grid = [[round(v/m,3) for v in row] for row in grid]
    return {
        "status": "success", "pattern_predicted": pattern, "dvorak_taxonomy": pattern.replace("_", " ").upper(),
        "confidence": probs[pattern], "probabilities": probs, "min_brightness_temp_kelvin": None,
        "estimated_central_pressure_hpa": None, "grad_cam_saliency_hash": "sha256:" + hashlib.sha256(data).hexdigest(),
        "grad_cam_grid": grid, "explanation": "Research CV baseline using grayscale contrast and histogram thresholds.",
        "disclaimer": "Heuristic scores are uncalibrated. The grid shows pixel contrast only.",
        "provenance": describe("heuristic_estimate", "image-pattern", "Grayscale histogram and contrast rules",
                               ["Legacy confidence and probabilities are normalized rule scores. No Grad-CAM or physical retrieval."],
                               acquiredAt=None, units={"scores": "unitless", "grid": "relative contrast"}),
    }

app = FastAPI(title="CycloneSense AI", description="Cyclone image analysis and short-term forecasting.", version="1.3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

@app.get("/health", response_model=HealthResponse)
def get_health():
    return HealthResponse(status="ok", service="cyclonesense-api-python", version="1.3.0", uptime_seconds=round(time.time()-START_TIME,1), hardware={"engine":"image statistics","gpu":None,"model_mode":"image-analysis-baseline"}, models_loaded={"image_analyzer":True,"trajectory_engine":True,"gradcam_engine":False,"wind_regression":_wind_model is not None,"trajectory_sequence_model":trajectory_engine.available}, telemetry={"satellite_sources":[],"spatial_coverage":None})

@app.post("/predict/pattern", response_model=PatternResponse)
async def predict_cyclone_pattern(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"): raise HTTPException(415,"Please upload an image file.")
    data = await file.read()
    if not data: raise HTTPException(400,"The uploaded image is empty.")
    if len(data) > 10*1024*1024: raise HTTPException(413,"Image exceeds the 10 MB limit.")
    try: return PatternResponse(**analyze_uploaded_image(data))
    except ValueError as exc: raise HTTPException(400,str(exc)) from exc


@app.post("/predict/wind", response_model=WindPredictionResponse)
async def predict_wind_speed(
    file: UploadFile = File(...),
    pressure_hpa: float | None = Form(None, ge=800.0, le=1050.0),
):
    """Estimate wind from one IR-style image using the preserved Model A checkpoint.

    An optional observed central pressure adds a second, independent estimate through the
    Atkinson-Holliday relation. It is reported alongside the image estimate and never
    folded into it: Model A takes pixels only, and moving its output with a typed number
    would misrepresent what the model did.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(415, "Please upload an image file (PNG, JPEG, or another supported image format).")
    data = await file.read(MAX_WIND_UPLOAD_BYTES + 1)
    if not data:
        raise HTTPException(400, "The uploaded image is empty.")
    if len(data) > MAX_WIND_UPLOAD_BYTES:
        raise HTTPException(413, "Image exceeds the 10 MB limit.")
    try:
        image_tensor = preprocess_wind_image(data)
    except InvalidWindImageError as exc:
        raise HTTPException(400, str(exc)) from exc
    try:
        model, device = await run_in_threadpool(_get_wind_model)
    except Exception as exc:
        LOGGER.exception("Could not load the configured wind checkpoint")
        raise HTTPException(503, "The wind estimation model is unavailable. Check the Model A checkpoint installation.") from exc
    try:
        prediction = await run_in_threadpool(predict_wind, model, image_tensor, device)
    except NonFiniteModelOutputError as exc:
        LOGGER.error("Wind model emitted a non-finite output: %s", exc)
        raise HTTPException(503, "The wind model returned an invalid numeric result. No estimate was produced.") from exc
    except Exception as exc:
        LOGGER.exception("Wind prediction failed")
        raise HTTPException(503, "Wind estimation failed. Please try a different satellite image.") from exc
    raw = float(prediction.raw_prediction_kt[0])
    application = float(prediction.application_prediction_kt[0])
    multi_metric = None
    if pressure_hpa is not None:
        from_pressure = wind_from_pressure(pressure_hpa)
        # Compare like with like: both sides of this block describe the raw estimate, so a
        # negative raw output is not silently swapped for the clamped display value.
        difference = raw - from_pressure
        multi_metric = WindMultiMetric(
            provenance=describe("heuristic_estimate", "pressure-comparison", "Atkinson-Holliday",
                                ["User pressure is unverified. Agreement is a threshold comparison."],
                                units={"wind": "kt", "pressure": "hPa"}, inputPressureHpa=pressure_hpa),
            observed_pressure_hpa=round(float(pressure_hpa), 1),
            pressure_derived_wind_kt=round(from_pressure, 1),
            image_derived_pressure_hpa=round(pressure_from_wind(raw), 1),
            image_minus_pressure_kt=round(difference, 1),
            agreement="close" if abs(difference) <= 10 else "moderate" if abs(difference) <= 25 else "poor",
        )
    return WindPredictionResponse(
        provenance=describe("experimental_prediction", "image-wind", "ResNet-18 IR image regression",
                            ["Research TD-C5 thresholds on raw wind. Display clips negative output at zero."],
                            acquiredAt=None, model="Model A", units={"wind": "kt"}, conversion="normalized output x 100",
                            targetAveragingPeriod="1 minute"),
        model="Model A ResNet-18 IR wind regression",
        checkpoint=Path("models/multiyear45_resnet18_ir_weighted.pt").name,
        normalized_model_output=float(prediction.normalized_model_output[0]),
        raw_prediction_kt=raw,
        application_prediction_kt=application,
        predicted_wind_kt=application,
        category=wind_category(raw),
        multi_metric=multi_metric,
    )

@app.post("/predict/trajectory", response_model=TrajectoryResponse)
async def predict_cyclone_trajectory(payload: TrajectoryRequest):
    """Forecast track and intensity to +48 h from a sequence of observed fixes.

    Returns 422 when the observations cannot support a forecast at all - for instance a
    position with no wind and no pressure anywhere in the sequence, where any intensity
    would be invented rather than inferred.
    """
    observations = [observation.model_dump() for observation in payload.observations]
    try:
        result = await run_in_threadpool(trajectory_engine.forecast, payload.cyclone_id, observations)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Trajectory forecast failed for %s", payload.cyclone_id)
        raise HTTPException(503, "The trajectory forecast service is unavailable.") from exc
    return TrajectoryResponse(**result)


@app.post("/predict/forecast", response_model=ForecastResponse)
def predict_cyclone_forecast(payload: ForecastRequest):
    try: return ForecastResponse(**engine.predict_trajectory(payload.cyclone_id,[o.model_dump() for o in payload.observations]))
    except ValueError as exc: raise HTTPException(422, "Invalid forecast inputs.") from exc
    except Exception as exc: raise HTTPException(503, "Research trajectory unavailable.") from exc

@app.get("/cyclones/active")
def list_active_cyclones():
    return {"status": "unavailable", "active_systems": [], "currentCount": None,
            "provenance": describe("unavailable", "registry", "Disconnected", ["No active registry."])}


@app.get("/export/geojson")
def export_geojson(cyclone_id: str = "demo"):
    if cyclone_id != "demo":
        raise HTTPException(422, "Only the synthetic demo is available.")
    fixes = [{"lat": 14.2, "lon": 72.1, "wind_kts": 45, "pressure_hpa": 995},
             {"lat": 14.7, "lon": 72.8, "wind_kts": 52, "pressure_hpa": 989},
             {"lat": 15.1, "lon": 73.5, "wind_kts": 58, "pressure_hpa": 984}]
    result = engine.predict_trajectory("demo", fixes)
    points = [[73.5, 15.1]] + [[p["pred_lon"], p["pred_lat"]] for p in result["prognostic_trajectory"]]
    meta = describe("synthetic_example", "demo-track", "Fixed example inputs and research trajectory",
                    ["Illustrative geometry only. No real cyclone."], freshness="not_applicable",
                    calculation=result["provenance"], units={"coordinates": "degrees longitude, latitude"},
                    inputs=fixes, leadHours=[0, 12, 24, 36, 48, 72])
    return {"type": "FeatureCollection", "features": [{"type": "Feature",
            "properties": {"cyclone_id": "demo", "provenance": meta, "title": "Synthetic example"},
            "geometry": {"type": "LineString", "coordinates": points}}]}


@app.get("/export/bulletin", response_class=PlainTextResponse)
def export_bulletin(cyclone_id: str = "demo"):
    if cyclone_id != "demo":
        raise HTTPException(422, "Only the synthetic demo is available.")
    meta = describe("synthetic_example", "demo-bulletin", "Fixed text template", ["No operational assessment."])
    return (f"SYNTHETIC EXAMPLE | CycloneSense demo-bulletin | synthetic_example\\n"
            f"Generated {meta['generatedAt']} | Fixed text template\\n"
            "No issuer, observations or forecast. Validity and freshness inapplicable. No operational assessment.")
