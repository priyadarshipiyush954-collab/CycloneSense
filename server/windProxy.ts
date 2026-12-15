import { Readable } from "node:stream";
import type { Application } from "express";

/** Forward multipart wind uploads to FastAPI without buffering the image in Node. */
export function registerWindPredictionProxy(
  app: Application,
  apiBase = process.env.PYTHON_API_URL || "http://127.0.0.1:8000",
) {
  app.get("/api/capabilities", async (_req, res) => {
    res.set("Cache-Control", "no-store");
    try {
      const response = await fetch(new URL("/capabilities", apiBase), { signal: AbortSignal.timeout(5000) });
      if (!response.ok) throw new Error();
      res.json(await response.json());
    } catch {
      res.status(503).json({ code: "CAPABILITIES_UNAVAILABLE", detail: "Research capabilities unknown." });
    }
  });
  app.post("/api/predict/wind", async (req, res) => {
    const contentType = req.headers["content-type"];
    if (!contentType?.toLowerCase().startsWith("multipart/form-data;")) {
      res.status(415).json({ code: "INVALID_INPUT", detail: "Please upload an image using multipart form data." });
      return;
    }
    try {
      const options: RequestInit & { duplex: "half" } = {
        method: "POST",
        headers: { "content-type": contentType },
        body: Readable.toWeb(req) as ReadableStream<Uint8Array>,
        duplex: "half",
        signal: AbortSignal.timeout(120_000),
      };
      const upstream = await fetch(new URL("/predict/wind", apiBase), options);
      res.status(upstream.status);
      const responseType = upstream.headers.get("content-type");
      if (responseType) res.setHeader("content-type", responseType);
      res.send(Buffer.from(await upstream.arrayBuffer()));
    } catch (error) {
      console.error("Wind inference API proxy failed", error);
      if (!res.headersSent) {
        res.status(503).json({ code: "INFERENCE_FAILED", detail: "The wind estimation service is unavailable. Start the Python API and try again." });
      }
    }
  });
}
