import type { FunctionResponse } from "../server/functionResponse.js";
// Vercel serverless function; the Express server (server.ts) serves the same route for Docker.
import { getActiveCyclones } from "../server/gdacs.js";

export default async function handler(_req: unknown, res: FunctionResponse) {
  res.setHeader("Cache-Control", "no-store");
  res.status(200).json(await getActiveCyclones());
}
