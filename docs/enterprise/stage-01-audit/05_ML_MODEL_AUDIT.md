# ML model audit

Audited revision: `987261d1860856e13392bf919a5f78375e1a00b1` (local `main`). Repository paths below are relative to the root at this revision.

## Tasks, inputs and serving paths

| Task | Method, training and target | Serving evidence |
|---|---|---|
| Morphology | RGB 224×224 ResNet-18 classifier; cross-entropy, AdamW. The seven labels are clear, developing, curved_band, central_dense_overcast, eye, sheared and dissipating. `ml/model.py:16–33`, `ml/dataset.py`, `ml/train.py:46–54`. | Classifier CLI expects `models/cyclonesense_resnet18.pt`, absent here. The current pattern API uses brightness and contrast rules. Sheared and dissipating cannot win those branches. Its 12×12 grid measures brightness deviation; it is not learned Grad-CAM. `app/main.py:42–76`. |
| Detection | Single-image intensity threshold and image operations in `ml/detection.py:26–156`. | Experimental helper. No matching current route for the legacy UI's combined detection/classification request. |
| Model A wind intensity | ResNet-18 regression on rendered MODIS IR as RGB, resize to 224 and ImageNet normalization. Target is USA one-minute wind / 100. Category-weighted Huber loss, AdamW. Historical run: 5 epochs, batch 32, LR 0.0003, seed 42. `ml/train_chips.py:154–210`, `models/multiyear45_metrics_ir_weighted.json`. | `ml/wind_inference.py:43–128` restores knots, separates raw and zero-floored wind, rejects nonfinite output and validates model metadata. FastAPI expects absent `models/multiyear45_resnet18_ir_weighted.pt`. Uploaded images need not resemble the training palette or crop. No validated per-image uncertainty. |
| TCIR intensity | Original 201×201×4 swaths; default IR1 and passive microwave channels resized to 224. Two-channel ResNet-18, continuous wind, Smooth L1 loss, AdamW. `ml/tcir_dataset.py:26–48`, `ml/train_tcir.py:24–55`. | Experimental. Sample-level random split risks correlated fixes from the same storm across partitions. No verified checkpoint, HDF5 evaluation or integration. |
| Trajectory, wind and pressure | Tabular GRU on four 6-hour fixes and seven features: lat/lon, position changes, wind, pressure, distance to land. Eight 6-hour leads to +48h. Normalized inputs, position deltas and normalized intensity targets. Great-circle track error, degree MAE and intensity MSE; AdamW. Optional vision branch exists. `ml/sequence_dataset.py`, `ml/train_trajectory.py:88–120,244–269`. | Both `models/bob_trajectory_gru.npz` and `.pt` exist. Engine prefers NumPy tabular weights, then local PyTorch, then labelled motion extrapolation. Missing history can be padded and inputs imputed. The legacy adapter extends to +72h. `app/trajectory.py:601–679,733–766,834–875`. |

## Recalculated from archived rows

Source: `reports/negative_prediction_audit_20261023_01/raw_vs_clipped_predictions.csv`. Filtered model A, grouped by partition. Error is raw prediction minus observed wind, in knots. MAE is the mean absolute error; RMSE is the square root of the mean squared error. No checkpoint was rerun for these metrics.

| Partition | Images / storms | MAE (kt) | RMSE (kt) | Raw negative / nonfinite |
|---|---:|---:|---:|---:|
| 2018–2020 train | 487 / 15 | 13.995 | 17.210 | 9 / 0 |
| 2018–2020 validation | 319 / 15 | 17.313 | 22.978 | 3 / 0 |
| 2018–2020 test | 334 / 15 | 16.424 | 20.864 | 3 / 0 |
| 2021–2023 temporal diagnostic | 512 / 15 | 17.212 | 22.066 | 3 / 0 |

There was no evidence of a missing factor of 100 in the shared serving boundary. The negative values are consistent with an unconstrained regression output. Flooring preserves a nonnegative display but does not repair model bias or calibrate confidence. Keep raw metrics for comparisons. The archived Model C comparison reports 7 negative values in the original test and 9 in the temporal partition; these are historical counts. See `reports/production_readiness_20261023_01/raw_vs_clipped_metrics.csv`.

## Historical metrics, claims and unavailable evidence

- **Wind baseline.** Recorded test MAE was 21.96 kt for the train-mean predictor and 16.42 kt for Model A. Exact category accuracy was 47.6% for Model A. These are wind-derived TD–C5 categories, separate from the seven morphology labels. `models/multiyear45_metrics_ir_weighted.json`.
- **Trajectory validation.** The artifact records 247 training and 83 validation windows, five validation storms, 64 epochs, zero pretraining overlap storms and selection on validation performance. Across-lead MAE was 154.99 km versus 163.14 km for persistent motion. At +48h the recorded RMSE was 337.21 km. Wind and pressure validation MAE averaged 13.52 kt and 8.44 hPa. These figures were read, not recomputed. `models/bob_trajectory_metrics.json:159–171` and its per-lead arrays.
- **Operational limits.** Best-track training features can be revised after issue time. Live fixes may have only a centre and current wind. Coast-distance features also come from different sources at training and serving. The loaded-model choice does not establish skill for every basin displayed. Cone radii use lead-wise RMSE; calibrated coverage is unknown. `src/trajectory.ts`, `app/trajectory.py:202–219,369–393,672–679,733–766`.
- **Documentation claims.** The demo describes structural confidence. Preset probabilities, synthetic saliency and flags in `app/model.py:87–125` are not evidence of trained ViT attribution. A different checkout's Model A fingerprint was recorded in `reports/production_integration_20261023_102207/summary.md`.
- **Unavailable.** Independent seven-class accuracy, fresh 2024+ wind evaluation, calibrated uncertainty, skill against issued operational forecasts and a verified live checkpoint identity. No training, production request or unsafe model deserialization was part of this audit. See [dataset evidence](06_DATASET_AUDIT.md).
