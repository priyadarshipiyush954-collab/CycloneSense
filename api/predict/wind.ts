import type { FunctionResponse } from "../../server/functionResponse.js";
// Vercel serverless function: POST /api/predict/wind.
//
// Model A is a ResNet-18 and needs PyTorch, which is 534 MB against Vercel's 250 MB
// function limit, so the wind estimator cannot run on this deployment. Its checkpoint
// is also absent from the repository.
//
// This exists so the browser gets that explanation instead of a bare 404 from a missing
// route, which the UI would otherwise report as "could not process this image".

import { provenance } from "../../shared/provenance.js";

export default async function handler(_req: unknown, res: FunctionResponse) {
  res.status(503).json({
    provenance: provenance("unavailable", "CycloneSense", "image-wind", null, ["Inference unavailable on this deployment."]),
    code: "RUNTIME_UNSUPPORTED",
    detail: "Image wind regression is unsupported on this deployment.",
  });
}
