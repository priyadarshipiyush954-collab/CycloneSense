import express from "express";
import path from "path";
import { registerMonitoring } from "./server/monitoring";

async function startServer() {
  const app = express();
  const PORT = Number(process.env.PORT) || 3000;

  registerMonitoring(app);

  if (process.env.NODE_ENV !== "production") {
    const { createServer: createViteServer } = await import("vite");
    const vite = await createViteServer({ server: { middlewareMode: true }, appType: "spa" });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (_req, res) => res.sendFile(path.join(distPath, "index.html")));
  }

  const server = app.listen(PORT, "0.0.0.0", () => console.log(`CycloneSense running on http://0.0.0.0:${PORT}`));
  process.once("SIGTERM", () => server.close());
}

startServer().catch(() => { console.error("Server startup failed"); process.exitCode = 1; });
