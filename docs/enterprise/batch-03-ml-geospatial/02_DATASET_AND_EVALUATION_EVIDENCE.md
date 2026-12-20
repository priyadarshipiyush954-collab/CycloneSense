# Matched retrospective evaluation

[Evaluator](../../../app/evaluation.py) reads public/demo-storms.json, SHA-256 aca23d8217aec30f4fe404adb18e843701a779ea90fb71b55ca9264992fe3a89. NOAA IBTrACS via kaggle_trial/tracks.csv, NI, 2018-10-08 00 UTC through 2020-12-05 06 UTC. Six storms and 160 six-hour records. Coordinates in degrees, pressure in hPa when present, one-minute wind in kt per fixture metadata. Provider revision unknown. Authorization pending. Other tracked tracks.csv and images_index.csv pairs under kaggle_trial, kaggle_multiyear, kaggle_multiyear45 and kaggle_temporal_test were excluded. No synthetic storm or imagery entered this comparison.

AMPHAN, FANI, TITLI and NIVAR supply the training mean only. GAJA and BUREVI carry held-out labels. Original training membership is not independently certified. The manifest also demonstrates a separate 2020-01-01 temporal split excluding crossing storms. It did not produce these scores. No fitted normalization or random sampling. Validation checks units, identity, domain, time order, cadence and finite required features.

At each anchor use only four past and present fixes and require all eight future targets at +6 through +48 h. GAJA supplies 25 windows and BUREVI 13. Each method has 38 estimates per lead, 304 total, zero withheld within complete windows. Edge anchors without complete context or targets are excluded. Position error uses spherical great-circle distance with radius 6371.0088 km. Velocity extends the last six-hour coordinate change. Wind bias is forecast minus target.

| Method | Mean absolute | Median position | RMSE | Signed wind bias |
|---|---:|---:|---:|---:|
| Position persistence, km | 340.5240 | 272.2920 | 423.6524 | — |
| Constant velocity, km | 181.8062 | 148.4827 | 230.5578 | — |
| NumPy GRU, km | 179.5327 | 147.2816 | 221.1286 | — |
| Last wind, kt | 11.5461 | — | 15.4270 | 0.1974 |
| Training mean wind, kt | 24.3289 | — | 26.2210 | 22.6763 |

[Stage 6 run](https://github.com/priyadarshipiyush954-collab/CycloneSense/actions/runs/50591582664) compares two reports byte for byte. Download matched-evaluation for exact checked-out Git revision, Python and NumPy versions, split IDs, per-lead metrics and digest. Pull request CI can evaluate the temporary merge revision. Overlapping windows in two storms cannot establish skill. No category accuracy, calibration or model improvement claim. The [archived Model A result](../stage-01-audit/05_ML_MODEL_AUDIT.md) of 16.424 kt across 334 predictions and 15 storms is arithmetic only.
