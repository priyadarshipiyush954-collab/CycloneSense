import path from "node:path";
import type express from "express";
import { existsSync } from "node:fs";
import { release } from "./release";
import { getActiveCyclones, getCycloneTrack } from "./gdacs";
import { registerWindPredictionProxy } from "./windProxy";
import { registerTrajectoryProxy } from "./trajectoryProxy";

export function registerMonitoring(app: express.Application) {
  const health = (_req: express.Request, res: express.Response) => res.json({ status: "ok", service: "cyclonesense", release: release("monitoring") });
  app.get("/health", health);
  app.get("/api/health", health);

  app.get("/ready", (_req, res) => {
    const ready = process.env.NODE_ENV !== "production" ||
      ["index.html", "demo-storms.json", "coast.json"].every(file => existsSync(path.join("dist", file)));
    res.status(ready ? 200 : 503).json({ ready });
  });
  registerWindPredictionProxy(app);
  registerTrajectoryProxy(app);

  app.get("/api/active-cyclones", async (_req, res) => {
    res.set("Cache-Control", "no-store");
    res.json(await getActiveCyclones());
  });

  // One storm's observed track and GDACS's own cone, for the map's history polyline.
  app.get("/api/cyclone-track", async (req, res) => {
    const eventId = String(req.query.eventId ?? "").trim();
    if (!/^[0-9]{1,12}$/.test(eventId)) {
      res.status(400).json({ ok: false, error: "Pass eventId as the numeric GDACS event id." });
      return;
    }
    const episode = String(req.query.episodeId ?? "").trim();
    res.set("Cache-Control", "public, max-age=300");
    res.json(await getCycloneTrack(eventId, /^[0-9]{1,12}$/.test(episode) ? episode : null));
  });
}
