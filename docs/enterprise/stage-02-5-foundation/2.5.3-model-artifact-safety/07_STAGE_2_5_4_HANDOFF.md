# Reproducible runtime handoff

Stage 2.5.4 has not begun. The observed Windows versions and exact test commands are in [the verification ledger](05_TEST_MATRIX_AND_RESULTS.md). Capture a reproducible dependency set separately for Node monitoring, the NumPy function and the full FastAPI research service. The current broad requirements are insufficient to reproduce the tested environment by themselves.

- Core monitoring uses the Node/Vercel feed contract. An unavailable optional research backend must leave the live feed and last-known states usable.
- The standalone trajectory function needs compatible NumPy, ml/sequence_dataset.py, ml/artifacts.py, app modules, geometry and an approved pinned NPZ for learned inference. Verify packaging against vercel.json. Only the full local runtime exercised the PT alternative.
- Full FastAPI imports the image stack even when Model A is missing. Dockerfile.python still copies the absent Model A file and needs a separate packaging decision. No container build or deployment was validated here. Keep wind closed pending custody and authorization.
- Verify liveness independently of capabilities. Check cold state, one verified initialization, one rejected artifact, fallback reason, restart recovery and no-dependency browser behavior. Keep the tracked replay table available for tests and retain the real Model A exclusion.
- Repeat the file symlink test where supported. Record dependency warnings, resource measurements and the exact release identity before making runtime guarantees.
