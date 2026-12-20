# Registry and inference

Migration 003 seeds five identities. The API can read these and reviewed evaluations. It can only append and read private predictions. The owner registers a summary after checking revision shape, fixture digest, ineligibility and model digest. Review the actual revision and metrics before import. The tool does not attest to authorship. Version UUIDs are database-local. Unknown training revisions and training datasets are null. The database cannot select a file or authorize weights.

| Method | Inputs, processing and output | Runtime and evidence |
|---|---|---|
| Trajectory GRU | Four six-hour fixes, position, wind and pressure via sequence_dataset-v1 to eight leads through 48 h | Preferred CPU NumPy, bob_trajectory_gru.npz SHA-256 b4158aca12e12a422adcd3435c268e5a780c440a5b30af8a6f7ada2c246d7295 |
| Trajectory GRU alternative | Same tabular contract | Restricted CPU PyTorch state dictionary bob_trajectory_gru.pt SHA-256 42271c76669a7acd69056a06663460b6095ccfdefe931350cda1e755638f2126, only when preferred file absent |
| Motion | Timed fixes to extrapolated track with weakening | Weight-free heuristic, distinct from the evaluation's linear baseline |
| Model A | Infrared image to wind in kt, ResNet-18 | PyTorch unavailable for this capability. No authorized digest or checkpoint. Custody, provenance and preprocessing approval open |
| Morphology | Grayscale image statistics to heuristic scores | Research rules without weights or calibrated probabilities |

All remain unverified for operational use. Registry availability and runtime verification are separate in Research and Forecast Lab. See [artifact controls](../../../ml/artifacts.py) and [prior inventory](../stage-02-5-foundation/2.5.3-model-artifact-safety/01_MODEL_AND_ARTIFACT_INVENTORY.md). No pin or weight changes.

The analyst supplies a storm and anchor observation. The service selects four chronological IBTrACS inputs through that anchor, calls the configured research service with an eight-second HTTP timeout per operation and caps response bytes at 256 KiB. It checks method, digest, classification, coordinates, leads and valid times before recording the actor, request, units, generation time, inputs and result. Failures return structured errors. No upload or arbitrary model path is accepted. RLS separates predictions. A heuristic is labeled separately.

## Future authorized work only

The offline preflight records the pinned evaluation split, budgets, seed, baseline and empty checkpoint metadata. It cannot train. For a future authorized cloud experiment, use an isolated CPU job with the separate training environment, read-only approved data and no egress. Require a reviewed manifest and enforce the plan's CPU and time caps externally. Adapt ml/train_trajectory.py to the approved explicit storm partition before fitting. Its default split is independent and single-storm reuse is unacceptable. Set seed, epochs, batch size, max windows, --no-pretrained-vision and new checkpoint and metrics paths. Record environment, revision, actual split and candidate digest outside the trusted model directory. Repeat matched evaluation on independent data before considering promotion.
