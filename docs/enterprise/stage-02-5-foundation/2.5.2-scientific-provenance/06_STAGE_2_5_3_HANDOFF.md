# Handoff for model availability

Stage 2.5.3 has not begun. Its starting points are app/main.py _get_wind_model, ml/wind_inference.py load_wind_model, app/trajectory.py TrajectoryEngine, api/predict/wind.ts and src/WindEstimator.tsx. The serverless wind route returns 503. The trajectory engine can run NumPy, PyTorch or motion extrapolation. Preserve the actual method and independent official availability in every path.

Before enabling a model, establish the custodian, authorized source, artifact digest, model identity, preprocessing, input domain and evaluation lineage. Obtain scientific review of training overlap, wind averaging, uncertainty and intended use. Keep missing versions unknown. Rights and scientific approvals remain open.

Future work should exercise absent, corrupt, incompatible and approved fixture artifacts with bounded failures. Preserve the existing feed, historical replay, mock wind, export identity and forecast-time checks. Confirm the monitoring dashboard remains usable during model outages. This handoff authorizes no model loading, training or deployment.
