import type { FunctionResponse } from "../server/functionResponse.js";
import { release } from "../server/release";

// Separate functions cannot attest to another process's loaded model state.
export default function handler(_req: unknown, res: FunctionResponse) {
  res.setHeader("Cache-Control", "no-store");
  const capabilities = ["image_wind_regression", "trajectory_sequence", "trajectory_extrapolation",
    "image_morphology_heuristic", "synthetic_demonstration"].map(id => {
    const unsupported = !id.startsWith("trajectory_");
    return { id, state: unsupported ? "unsupported_runtime" : "unknown", available: false,
      reasonCode: unsupported ? "RUNTIME_UNSUPPORTED" : null, artifactVerified: null,
      modelVersion: null, validationStatus: "unverified", operationalEligibility: "not_approved" };
  });
  res.json({ release: release("serverless-capabilities"), serviceStatus: "available", monitoringStatus: "unknown", capabilities });
}
