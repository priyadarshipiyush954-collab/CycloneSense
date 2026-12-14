# Model and artifact inventory

| Capability | Previous boundary | Current behavior |
|---|---|---|
| image_wind_regression | ml/wind_inference.py expected models/multiyear45_resnet18_ir_weighted.pt, absent from the base. FastAPI retried failures. | No authorized digest or custody. app/main.py checks presence only. Missing or unverified yields 503. Vercel lacks the full PyTorch runtime. |
| trajectory_sequence, NumPy | NumpyForecaster.load used allow_pickle=False but trusted filenames. | models/bob_trajectory_gru.npz, 556846 bytes. Preferred, pinned, tested with NumPy. |
| trajectory_sequence, PyTorch | load_forecaster explicitly enabled unrestricted deserialization. | models/bob_trajectory_gru.pt, 606533 bytes. Restricted CPU state dictionary, selected only when NPZ is absent. Tested independently. |
| trajectory_extrapolation | Existing straight-line motion and weakening | Weight-free heuristic when sequence unavailable. Requires usable inputs and coastline resources. |
| image_morphology_heuristic | app/main.py grayscale statistics | Weight-free research rules, uncalibrated scores, null temperature and pressure proxies. |
| synthetic_demonstration | Preset grid, bulletin and fixed GeoJSON inputs | Explicit examples. GeoJSON and legacy /predict/forecast pass through the same trajectory engine. Replay retains retrospective IBTrACS metadata. |

The standalone api/predict/trajectory.py uses the same engine. The legacy app/model.py preset helper requires no trained classifier. Existing model-directory CSV and JSON files are historical metrics or predictions. Neither authorizes inference. The trajectory artifacts are pinned to Git content only. No external custodian was established.

Offline training, conversion and audit scripts have separate local file entry points. These include ml/train_chips.py, ml/train_trajectory.py, ml/model.py, ml/wind_inference.py, ml/numpy_forecaster.py export and scripts/evaluate_* and comparison utilities. They are outside HTTP selection. No reachable joblib or direct pickle loader was found. Never use those offline helpers to inspect unknown artifacts.
