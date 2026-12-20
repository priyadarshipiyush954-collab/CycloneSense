import express from "express";
import path from "path";
import { registerMonitoring } from "./server/monitoring";

async function startServer() {
  const app = express();
  const PORT = Number(process.env.PORT) || 3000;

  app.disable("x-powered-by");
  if (process.env.NODE_ENV==="production") app.use((_req,res,next)=>{
    res.set({
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self' data: blob: https://gibs.earthdata.nasa.gov; connect-src 'self' https://api.open-meteo.com https://gibs.earthdata.nasa.gov",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "X-Content-Type-Options": "nosniff",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Strict-Transport-Security": "max-age=31536000"
});
    if(process.env.LOCAL_STACK==="1")res.set("Content-Security-Policy",String(res.get("Content-Security-Policy"))+" http://127.0.0.1:8100");
    next();
  });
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
