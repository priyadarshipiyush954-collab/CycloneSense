# Manifest and trust policy

ml/artifacts.py defines frozen Manifest records, serializable with dataclasses.asdict. Schema 1 identifies files by basename, format suffix, family, runtime and revision. The application fixes bob-tabular-gru, four-fixes-v1, eight-leads-v1 and sequence_dataset-v1 as software contract labels. These labels do not assign a training version. Model version, external authorization, owner, dataset, training and evaluation references remain null. Validation is unverified and eligibility is not_approved.

Expected identities came from Git blobs at 3938bf6669cddff45a54915abf27f34901e33975, independently of working-tree bytes.

| File | Bytes | SHA-256 |
|---|---:|---|
| bob_trajectory_gru.npz | 556846 | b4158aca12e12a422adcd3435c268e5a780c440a5b30af8a6f7ada2c246d7295 |
| bob_trajectory_gru.pt | 606533 | 42271c76669a7acd69056a06663460b6095ccfdefe931350cda1e755638f2126 |

Serving accepts only PINS. The root is application configuration. The verifier permits a single safe basename, rejects nonregular files and reparse points on the root and file, and checks containment. It compares stat size, actual byte count and streaming SHA-256 in 64 KiB chunks. The file ceiling is 2 MiB. The decoder receives the immutable verified snapshot through BytesIO. Replacing the pathname cannot replace that snapshot.

ZIP preflight limits declared expansion to 8 MiB and 64 distinct members. NPZ requires the exact array set, no pickle, expected float32 shapes and finite values. PyTorch uses weights_only=True and CPU mapping once, with strict keys, tensor shapes, dtypes and finiteness. The installed code supplies the architecture. Both paths check feature order, input steps, leads, horizon, normalization and delta scale. Unknown bytes cannot self-authorize through embedded metadata.

Small test manifests exercise verification. They cannot enter load_verified outside the pin set. Model A has no pin. No automatic artifact fetch or path parameter exists.
