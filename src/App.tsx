import { Assets } from "./Assets";
import { pages, route, title, stormId, Reports, ServicePanel, useServices } from "./Workspace";
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { describeFeed, failureOf, feedResult, readFeed, type ActiveCycloneResult, type ActiveCyclone } from "../shared/cycloneFeed";
import { LiveMap, PLACES } from "./LiveMap";
import { LAYERS, iso, resolveNrt, slotAt, type Variant } from "./gibs";
import { fetchWeather, type Weather } from "./weather";
import { Card, Gauge, Icon, PressureChart } from "./panels";
import { WindEstimator } from "./WindEstimator";
import {
  WAYPOINT_HIGHLIGHTS, describeLandfall, describePressureChange, describeProvenance, fetchDemoStorms,
  fetchTrajectory, formatPosition, hindcastActual, hindcastObservations, isOutsideHomeBasin,
  observationsFromTrack, scoreHindcast, trackLatLngs,
  type DemoStorm, type DemoStormSet, type HindcastScore, type TrajectoryForecast,
} from "./trajectory";

const DAY = 86_400_000;
const utcDay = (d: Date) => d.toISOString().slice(0, 10);
// Today's daily mosaic only exists once the daytime pass over India has been processed.
const defaultDay = () => utcDay(new Date(Date.now() - (new Date().getUTCHours() < 10 ? DAY : 0)));
const ALERT_TEXT: Record<string, string> = { Red: "Red alert", Orange: "Orange alert", Green: "Green" };
const ALERT_COLOR: Record<string, string> = { Red: "var(--red)", Orange: "var(--orange)", Green: "var(--green)" };
const CITIES = PLACES.filter((p) => p[3] === "city");
const COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const when = (s: string | null) => (s ? new Date(/Z|[+-]\d\d:?\d\d$/.test(s) ? s : s + "Z").toLocaleString("en-IN", { timeZone: "UTC", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hour12: false }) + " UTC" : "unknown");
const kmh = (kt: number) => Math.round(kt * 1.852);

function useReveal() {
  const ref = useRef<HTMLDivElement>(null);
  const [seen, setSeen] = useState(false);
  useEffect(() => {
    if (!ref.current || typeof IntersectionObserver === "undefined" || matchMedia("(prefers-reduced-motion: reduce)").matches) return setSeen(true);
    const io = new IntersectionObserver(([e]) => e.isIntersecting && (setSeen(true), io.disconnect()), { threshold: 0.2 });
    io.observe(ref.current);
    return () => io.disconnect();
  }, []);
  return [ref, seen] as const;
}
function Reveal({ children, delay = 0 }: { children: ReactNode; delay?: number }) {
  const [ref, seen] = useReveal();
  return <div ref={ref} className={`rv ${seen ? "in" : ""}`} style={{ transitionDelay: `${delay}ms` }}>{children}</div>;
}

export function App() {
  const [received, setFeed] = useState<ActiveCycloneResult | null>(null);
  const [nrt, setNrt] = useState<{ variant: Variant; delayMin: number } | null | "loading">("loading");
  const [layerId, setLayerId] = useState(LAYERS[0].id);
  const [step, setStep] = useState(0); // frames back from the newest image
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const [opacity, setOpacity] = useState(1);
  const [showCoast, setShowCoast] = useState(true);
  const [showLabels, setShowLabels] = useState(true);
  const [showStorms, setShowStorms] = useState(true);
  const [showTrajectory, setShowTrajectory] = useState(true);
  const [pastTrack, setPastTrack] = useState<[number, number][]>([]);
  const [actualTrack, setActualTrack] = useState<[number, number][]>([]);
  const [fc, setFc] = useState<{ s: "idle" } | { s: "loading" } | { s: "ok"; f: TrajectoryForecast } | { s: "err"; msg: string }>({ s: "idle" });
  // Hindcast demo: GDACS reports no storm for most of the year, so a past storm is the
  // only way to show the forecast at all, and it comes with a known outcome to judge.
  const [demoSet, setDemoSet] = useState<DemoStormSet | null>(null);
  const [demoName, setDemoName] = useState<string | null>(null);
  const [demoStart, setDemoStart] = useState<number | null>(null);
  const [score, setScore] = useState<HindcastScore | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(stormId);
  const [view, setView] = useState<{ center: [number, number]; zoom: number; n: number }>({ center: [17, 82], zoom: 4, n: 0 });
  const [blank, setBlank] = useState(false);
  const [city, setCity] = useState("Chennai");
  const [wx, setWx] = useState<{ s: "loading" } | { s: "ok"; w: Weather } | { s: "err"; msg: string }>({ s: "loading" });
  const [clock, setClock] = useState(() => new Date());
  const [query, setQuery] = useState("");
  const [miss, setMiss] = useState(false);
  const [compact, toggle] = useState(false);
  const [refresh, reload] = useState(0);
  const [filter, searchStorms] = useState("");
  const [local, restrict] = useState(false);
  const [fixes, setFixes] = useState<{lat:number;lon:number;time:string|null}[]>([]);
  const services = useServices();
  const overview = route === "overview";
  const archive = route === "history";
  const mapped = overview || ["forecast","storm","monitoring","history"].includes(route);
  const [replaying, playReplay] = useState(false);
  const [layersOpen] = useState(() => innerWidth > 1400); // starts closed on smaller screens so the map stays visible
  const n = useRef(0);
  const fly = useCallback((center: [number, number], zoom: number) => setView({ center, zoom, n: ++n.current }), []);

  const feed = received && feedResult(received.lastKnown, received.cyclones, received.lastAttempt, failureOf(received), Date.now());
  const history = !!feed?.lastKnown && (feed.state === "stale" || failureOf(feed) !== null);
  const recordLabel = history ? "Last-known" : "Reported";
  const all = feed?.cyclones ?? []; // Iteration only; confirmed counts come from currentCount.
  const nioList = all.filter((c) => c.nio);
  const elsewhere = all.filter((c) => !c.nio);
  const matches = [...nioList, ...(local ? [] : elsewhere)].filter(c => c.name.toLowerCase().includes(filter.trim().toLowerCase()));
  const sel = all.find((c) => c.id === selectedId) ?? (selectedId && route === "storm" ? null : nioList[0] ?? elsewhere[0] ?? null);
  const demoStorm: DemoStorm | null = demoSet?.storms.find((storm) => storm.name === demoName) ?? null;
  const demoIndex = demoStart ?? demoStorm?.default_start_index ?? null;
  const forecastLabel = demoStorm ? `${demoStorm.name} ${demoStorm.season}` : sel?.name ?? null;

  // Without a working Himawari layer, fall back to true colour rather than an empty map.
  const wanted = LAYERS.find((l) => l.id === layerId)!;
  const layer = wanted.kind === "nrt" && nrt === null ? LAYERS[0] : wanted;
  const resolved = nrt !== "loading" && nrt !== null ? nrt : null;
  const isNrt = layer.kind === "nrt";
  const maxStep = isNrt ? 36 : 7;
  const delayMin = (resolved?.delayMin ?? 60) + step * 10;
  const frameDay = utcDay(new Date(Date.parse(defaultDay()) - step * DAY));
  const time = isNrt ? iso(slotAt(delayMin)) : frameDay;
  const variant = isNrt && resolved ? resolved.variant : layer.variants[0];
  const under = utcDay(new Date(Date.parse(isNrt ? defaultDay() : frameDay) - DAY));
  const frameLabel = isNrt
    ? `${slotAt(delayMin).toISOString().slice(11, 16)} UTC / ${slotAt(delayMin).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false })} IST`
    : `${frameDay} (UTC)`;
  const onTileProblem = useCallback((p: boolean) => setBlank(p), []);

  useEffect(() => { if (mapped && !import.meta.env.VITE_PRIVATE_DEMO) resolveNrt(LAYERS.find((l) => l.kind === "nrt")!).then(setNrt).catch(() => setNrt(null)); }, [mapped]);
  useEffect(() => {
    const controller = new AbortController();
    let busy = false;
    const load = async () => {
      if (busy) return;
      busy = true;
      const attempted = new Date().toISOString();
      let failure: "network_error" | "provider_http" | "invalid_json" | "invalid_schema" = "network_error";
      try {
        if(import.meta.env.VITE_PRIVATE_DEMO)throw new Error("Synthetic demo");
        const response = await fetch("/api/active-cyclones", { signal: AbortSignal.any([controller.signal, AbortSignal.timeout(18_000)]) });
        if (!response.ok) { failure = "provider_http"; throw new Error("Feed request failed"); }
        failure = "invalid_json";
        const body: unknown = await response.json();
        failure = "invalid_schema";
        const next = readFeed(body, Date.now());
        if (!controller.signal.aborted) setFeed(prev => !next.lastKnown && prev?.lastKnown && next.state === "unavailable"
          ? feedResult(prev.lastKnown, prev.cyclones, next.lastAttempt, failureOf(next), Date.now()) : next);
      } catch {
        if (!controller.signal.aborted) setFeed(prev => feedResult(prev?.lastKnown ?? null, prev?.cyclones ?? [], attempted, failure, Date.now()));
      } finally { busy = false; }
    };
    void load();
    const t = setInterval(load, 10 * 60_000);
    return () => { controller.abort(); clearInterval(t); };
  }, [refresh]);
  useEffect(() => { const t = setInterval(() => setClock(new Date()), 30_000); return () => clearInterval(t); }, []);

  useEffect(() => {
    if (!received?.freshnessDeadline) return;
    const delay = Date.parse(received.freshnessDeadline) - Date.now();
    if (delay <= 0) return;
    const timer = setTimeout(() => setClock(new Date()), delay);
    return () => clearTimeout(timer);
  }, [received]);

  // The demo storms are a committed static file, so this cannot fail the live dashboard.
  useEffect(() => {
    const ctl = new AbortController();
    if(import.meta.env.VITE_PRIVATE_DEMO)return;
    fetchDemoStorms(ctl.signal).then(data => {
      if (ctl.signal.aborted) return;
      setDemoSet(data);
      if (archive && data.storms.length) setDemoName(data.storms[0].name);
    }).catch(() => {});
    return () => ctl.abort();
  }, [archive]);

  useEffect(() => {
    if (!replaying || !demoStorm || demoIndex === null) return;
    const timer = setTimeout(() => {
      if (demoIndex < demoStorm.usable_start_range[1]) setDemoStart(demoIndex + 1);
      else playReplay(false);
    }, 1800);
    return () => clearTimeout(timer);
  }, [demoIndex, demoStorm, replaying]);

  // Hindcast: forecast from the chosen fix and keep what the storm actually did next.
  useEffect(() => {
    if (!demoStorm || demoIndex === null) return;
    const ctl = new AbortController();
    const observed = demoStorm.fixes.slice(0, demoIndex + 1);
    const actual = hindcastActual(demoStorm, demoIndex, demoSet?.future_fixes ?? 8);
    setPastTrack(observed.map((f) => [f.lat, f.lon] as [number, number]));
    setActualTrack(actual.map((f) => [f.lat, f.lon] as [number, number]));
    // Centre on the whole episode, otherwise the track is a thumbnail in one corner.
    const shown = [...observed, ...actual];
    const lats = shown.map((f) => f.lat);
    const lons = shown.map((f) => f.lon);
    fly([(Math.min(...lats) + Math.max(...lats)) / 2, (Math.min(...lons) + Math.max(...lons)) / 2], 5);
    setScore(null);
    setFc({ s: "loading" });
    fetchTrajectory(demoStorm.id, hindcastObservations(demoStorm, demoIndex, demoSet?.input_fixes ?? 4), ctl.signal, "ibtracs")
      .then((forecast) => {
        if (ctl.signal.aborted) return;
        setFc({ s: "ok", f: forecast });
        setScore(scoreHindcast(forecast.waypoints, actual));
      })
      .catch((cause) => {
        if (!ctl.signal.aborted) setFc({ s: "err", msg: String((cause as Error)?.message ?? cause).slice(0, 180) });
      });
    return () => ctl.abort();
  }, [demoStorm, demoIndex, demoSet, fly]);

  // The selected storm's observed track, then a forecast from its last fixes. The track
  // is a nicety: without it the forecast still runs from the single reported position,
  // and the API reports that it had to pad the input.
  useEffect(() => {
    setFixes([]);
    if (demoName || archive || !mapped) return; // a hindcast is on screen; leave it alone
    if (!sel || history) { setPastTrack([]); setActualTrack([]); setFc({ s: "idle" }); return; }
    const ctl = new AbortController();
    setPastTrack([]);
    setActualTrack([]);
    setScore(null);
    setFc({ s: "loading" });
    void (async () => {
      let observed: { lat: number; lon: number; time: string | null }[] = [];
      try {
        const query = new URLSearchParams({ eventId: sel.id });
        if (sel.episodeId) query.set("episodeId", sel.episodeId);
        const body = await fetch(`/api/cyclone-track?${query}`, { signal: ctl.signal }).then((r) => r.json());
        observed = body?.ok && !body.stale && Array.isArray(body?.track?.observed) ? body.track.observed : [];
        if (ctl.signal.aborted) return;
        setFixes(observed);
        if (observed.length) setPastTrack(trackLatLngs(observed));
      } catch { /* no track geometry: fall back to the reported centre below */ }
      const observations = observed.length
        ? observationsFromTrack(observed, sel.windKt)
        : [{ lat: sel.lat, lon: sel.lon, ...(sel.windKt != null ? { wind_kt: sel.windKt } : {}) }];
      try {
        const forecast = await fetchTrajectory(sel.id, observations, ctl.signal, "gdacs");
        if (!ctl.signal.aborted) setFc({ s: "ok", f: forecast });
      } catch (cause) {
        if (!ctl.signal.aborted) setFc({ s: "err", msg: String((cause as Error)?.message ?? cause).slice(0, 180) });
      }
    })().catch(() => {
      if (!ctl.signal.aborted) setFc({ s: "err", msg: "Track data unavailable." });
    });
    return () => ctl.abort();
  }, [demoName, history, sel, archive, mapped]);

  // Weather for the chosen city, refreshed every 15 minutes.
  useEffect(() => {
    if (!mapped || archive) return;
    const p = CITIES.find((c) => c[0] === city)!;
    const ctl = new AbortController();
    const load = () => fetchWeather(p[1], p[2], ctl.signal).then((w) => setWx({ s: "ok", w })).catch((e) => !ctl.signal.aborted && setWx({ s: "err", msg: String(e?.message ?? e).slice(0, 120) }));
    setWx({ s: "loading" });
    void load();
    const t = setInterval(load, 15 * 60_000);
    return () => { ctl.abort(); clearInterval(t); };
  }, [city, mapped, archive]);

  // Timeline playback: oldest frame to newest, then loop.
  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => setStep((s) => (s <= 0 ? maxStep : s - 1)), 1100 / speed);
    return () => clearInterval(t);
  }, [playing, speed, maxStep]);

  const pick = (c: ActiveCyclone) => { setDemoName(null); playReplay(false); setSelectedId(c.id); fly([c.lat, c.lon], c.nio ? 6 : 5); document.getElementById("map")?.scrollIntoView({ behavior: "smooth", block: "start" }); };
  const chooseLayer = (id: string) => { setLayerId(id); setStep(0); setPlaying(false); };
  const search = (e: FormEvent) => {
    e.preventDefault();
    const q = query.trim().toLowerCase();
    if (!q) return;
    const storm = all.find((c) => c.name.toLowerCase().includes(q));
    const place = PLACES.find((p) => p[0].toLowerCase().includes(q));
    setMiss(!storm && !place);
    if (storm) return pick(storm);
    if (place) { if (place[3] === "city") setCity(place[0]); fly([place[1], place[2]], place[3] === "city" ? 7 : 5); document.getElementById("map")?.scrollIntoView({ behavior: "smooth", block: "start" }); }
  };

  const strongest = [...all].sort((a, b) => (b.windKt ?? 0) - (a.windKt ?? 0))[0];
  const alertCount = (a: string) => all.filter((c) => c.alert === a).length;
  const status = describeFeed(feed);
  const lab = route === "forecast";
  const focused = lab || archive;
  const w = wx.s === "ok" ? wx.w : null;

  const trajectoryPanel = (
    <Card id="trajectory" title="Experimental trajectory" icon="storm" i={7} className="tj-card"
              aside={fc.s === "ok" ? <span className="pill">{fc.f.source === "trained-sequence-model" ? "Experimental sequence model" : "Extrapolation"}</span> : undefined}>
              <p className="note">Historical replay uses NOAA IBTrACS best tracks. Experimental results provide no official advisory.</p>
              {archive && !demoSet && <p>Historical archive not loaded.</p>}
              {demoStorm && <p className="note">Replay uses historical fixes only. Background satellite imagery follows its own date.</p>}
              {demoSet && (
                <div className="tj-demo">
                  <div className="tj-demo-row" role="group" aria-label="Forecast subject">
                    {!archive && <button aria-pressed={!demoName} className={demoName ? "" : "on"} onClick={() => { setDemoName(null); playReplay(false); setDemoStart(null); setScore(null); }}>
                      Reported storm
                    </button>}
                    {demoSet.storms.map((storm) => (
                      <button aria-pressed={demoName === storm.name} key={storm.name} className={demoName === storm.name ? "on" : ""}
                        onClick={() => { playReplay(false); setDemoName(storm.name); setDemoStart(storm.default_start_index); }}
                        title={describeProvenance(storm.provenance)}>
                        {storm.name} <small>{storm.season}</small>
                        {storm.provenance === "held-out" && <b className="unseen">unseen</b>}
                        <span className="sr-only"> {describeProvenance(storm.provenance)}</span>
                      </button>
                    ))}
                  </div>
                  {demoStorm && demoIndex !== null && (
                    <><div className="tools"><button onClick={() => {
                      if (demoIndex === demoStorm.usable_start_range[1]) setDemoStart(demoStorm.usable_start_range[0]);
                      playReplay(!replaying);
                    }}>{replaying ? "Pause replay" : "Play replay"}</button></div>
                    <label className="tj-demo-when">
                      Historical replay start
                      <select value={demoIndex} onChange={(e) => setDemoStart(+e.target.value)}>
                        {demoStorm.fixes.map((f, i) => i >= demoStorm.usable_start_range[0] && i <= demoStorm.usable_start_range[1] ? (
                          <option key={f.time} value={i}>{f.time.slice(0, 16).replace("T", " ")} UTC · {f.wind_kt == null ? "Wind unknown" : Math.round(f.wind_kt) + " kt"}</option>
                        ) : null)}
                      </select>
                    </label></>
                  )}
                  {demoStorm && (
                    <p className="note">
                      Historical best track from {demoSet.source} ({demoStorm.id}). The forecast below runs on the four fixes up to the
                      time chosen; the amber line is what the storm actually did next, so the error is visible
                      rather than claimed.
                    </p>
                  )}
                </div>
              )}
              {!sel && !demoStorm && <p className="muted">No reported storm selected. Pick a historical storm above to see a forecast.</p>}
              {forecastLabel && fc.s === "loading" && <p className="muted">Forecasting {forecastLabel}…</p>}
              {forecastLabel && fc.s === "err" && (
                <p className="warn">No forecast for {forecastLabel}.<small> Reason: {fc.msg}</small></p>
              )}
              {fc.s === "ok" && (!history || !!demoName) && (
                <>
                  {fc.f.source === "physics-extrapolation" && (
                    <p className="warn">Trained trajectory unavailable. Showing heuristic motion extrapolation. {fc.f.provenance?.fallbackReason}</p>
                  )}
                  <p className="tj-region">
                    {fc.f.region} · started from {formatPosition(fc.f.current_metrics.lat, fc.f.current_metrics.lon)}
                  </p>
                  {isOutsideHomeBasin(fc.f.region) && (
                    <p className="warn">
                      Outside the North Indian Ocean. Track and error radius are unvalidated here.
                    </p>
                  )}
                  <p className={`tj-landfall${fc.f.landfall_estimate.projected ? " on" : ""}`}>
                    {describeLandfall(fc.f.landfall_estimate)}
                  </p>
                  <dl className="tj-metrics">
                    <div><dt>Peak wind</dt><dd>{Math.round(fc.f.summary.peak_wind_kt)} kt<small>{kmh(fc.f.summary.peak_wind_kt)} km/h</small></dd></div>
                    <div><dt>Lowest pressure</dt><dd>{Math.round(fc.f.summary.min_pressure_hpa)} hPa<small>deepest on the path</small></dd></div>
                    <div><dt>Pressure to +48 h</dt><dd>{fc.f.summary.pressure_change_hpa > 0 ? "+" : ""}{Math.round(fc.f.summary.pressure_change_hpa)} hPa<small>{describePressureChange(fc.f.summary.pressure_change_hpa)}</small></dd></div>
                    <div><dt>Track length</dt><dd>{Math.round(fc.f.summary.forecast_track_km)} km<small>over 48 hours</small></dd></div>
                  </dl>
                  <p className="tj-class">Research classification (IMD-style thresholds) · {fc.f.summary.intensity_class || "unknown"}</p>
                  {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- keyboard users must be able to scroll the table horizontally */}
                  <div className="table-scroll" role="region" aria-label="Experimental waypoints" tabIndex={0}><table className="tj-table">
                    <caption>Experimental waypoints with uncalibrated error radii</caption>
                    <thead><tr><th scope="col">Lead</th><th scope="col">Position</th><th scope="col">Wind</th><th scope="col">Pressure</th><th scope="col">Cone</th></tr></thead>
                    <tbody>
                      {fc.f.waypoints.filter((w) => WAYPOINT_HIGHLIGHTS.includes(w.forecast_hour)).map((w) => (
                        <tr key={w.forecast_hour}>
                          <th scope="row">+{w.forecast_hour} h<small>{w.validAt ?? "Valid time unknown"}</small></th>
                          <td>{formatPosition(w.lat, w.lon)}</td>
                          <td>{Math.round(w.wind_kt)} kt</td>
                          <td>{Math.round(w.pressure_hpa)} hPa</td>
                          <td>&plusmn;{Math.round(w.uncertainty_radius_km)} km</td>
                        </tr>
                      ))}
                    </tbody>
                  </table></div>
                  {score && demoStorm && (
                    <div className="tj-score">
                      <h3>Experimental replay against historical best track</h3>
                      <p className={`tj-provenance ${demoStorm.provenance}`}>
                        {describeProvenance(demoStorm.provenance)}
                      </p>
                      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex -- keyboard users must be able to scroll the table horizontally */}
                      <div className="table-scroll" role="region" aria-label="Replay comparison" tabIndex={0}><table className="tj-table">
                        <thead><tr><th scope="col">Lead</th><th scope="col">Forecast</th><th scope="col">Best track</th><th scope="col">Miss</th></tr></thead>
                        <tbody>
                          {score.leads.map((lead, i) => {
                            const km = score.errorKm[i];
                            const outcome = hindcastActual(demoStorm, demoIndex ?? 0, demoSet?.future_fixes ?? 8)[i];
                            if (!outcome || km === null) return null;
                            return (
                              <tr key={lead}>
                                <th scope="row">+{lead} h</th>
                                <td>{formatPosition(fc.f.waypoints[i].lat, fc.f.waypoints[i].lon)}</td>
                                <td>{formatPosition(outcome.lat, outcome.lon)}</td>
                                <td className={km < 150 ? "good" : km < 300 ? "fair" : "poor"}>{Math.round(km)} km</td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table></div>
                      <p className="tj-score-sum">
                        {score.meanErrorKm === null ? "No matched fixes to score." : "Mean track error " + Math.round(score.meanErrorKm) + " km over the scored leads."}
                        {demoStorm.landfall_index !== null && demoIndex !== null && (
                          <> First historical zero-distance fix was +{(demoStorm.landfall_index - demoIndex) * (demoSet?.step_hours ?? 6)} h
                          at {formatPosition(demoStorm.fixes[demoStorm.landfall_index].lat, demoStorm.fixes[demoStorm.landfall_index].lon)}.</>
                        )}
                      </p>
                    </div>
                  )}
                  <p className="note">
                    Generated {fc.f.forecast_generated_at || "unknown"}. Reference time {fc.f.provenance?.referenceTime ?? "unknown"}. {fc.f.provenance?.radiusMethod ?? "Radius source unknown"}. Coast proximity alone cannot establish exposure. {fc.f.model || "Model unknown"}. Started from {fc.f.observations_used} input {fc.f.observations_used === 1 ? "fix" : "fixes"}.
                    {fc.f.inputs_imputed.length > 0 && ` Derived rather than observed: ${fc.f.inputs_imputed.join(", ")}.`}
                    {" "}{fc.f.disclaimer}
                  </p>
                </>
              )}
            </Card>
  );

  return (
    <div className={compact ? "app compact" : "app"} data-view={route}>
      <a href={mapped ? "#map" : "#top"} className="skip">{mapped ? "Skip to the map" : "Skip to content"}</a>
      <aside className="side">
        <a href="?view=overview" aria-label="CycloneSense" className="logo"><svg width="30" height="30" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="19" fill="var(--blue)" /><path d="M20 20m-3 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0 M20 8a12 12 0 0 1 12 12 M20 32A12 12 0 0 1 8 20" fill="none" stroke="#fff" strokeWidth="3" strokeLinecap="round" /></svg><span>CycloneSense</span></a>
        <select className="mobile-pages" aria-label="Choose workspace" value={route}
          onChange={e => { location.search = "?view=" + e.target.value; }}>
          {pages.map(([id,label]) => <option key={id} value={id}>{label}</option>)}
        </select>
        <nav aria-label="Sections">
          {pages.map(([id, label, icon]) => (
            <a key={id} aria-label={label} title={label} href={"?view=" + id} aria-current={route === id ? "page" : undefined}><Icon name={icon} /><span>{label}</span></a>
          ))}
        </nav>
        <button className="nav-toggle" aria-expanded={!compact} aria-label={compact ? "Expand navigation" : "Collapse navigation"} onClick={() => toggle(!compact)}>{compact ? "→" : "←  Collapse navigation"}</button>
        <p className="side-note">Research workspace<br/>Build {services.build}</p>
      </aside>

      <main className="main">
        <header className="top" id="top">
          <div className="title"><p>India · Research workspace</p><h1>{title}</h1></div>
          {mapped && !archive && <form onSubmit={search} role="search" className="search">
            <Icon name="search" size={16} />
            <input value={query} onChange={(e) => { setQuery(e.target.value); setMiss(false); }} list="places" placeholder="Search a city, sea or storm" aria-label="Search a city, sea or storm" />
            <datalist id="places">{[...PLACES.map((p) => p[0]), ...all.map((c) => c.name)].map((x) => <option key={x} value={x} />)}</datalist>
            {miss && <span className="miss" role="status">No match</span>}
          </form>}
          <div className="live" title="Dashboard clock">GDACS · {feed?.state ?? "loading"}<b>{clock.toISOString().slice(11, 16)} UTC</b></div>
          <a className="btn" href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer"><Icon name="bell" size={16} />Official warnings</a>
        </header>

        <p className="summary card" style={{ ["--i" as string]: 0 }}><b>{archive ? "Separate live feed" : "Situation summary"}</b> {status} <small>GDACS event awareness. No official advisory feed is integrated. Refer to IMD for official warnings.</small></p>

        {route === "assets" && <Assets/>}
        {route === "reports" && <Reports/>}
        {mapped && <div className="grid">
          {focused && trajectoryPanel}
          <Card id="map" title={demoStorm ? "Historical track · " + demoStorm.name : "Satellite imagery"} icon="map" i={1} className="map-card" aside={<span className="pill">{layer.label}</span>}>
            <div className="map-wrap">
              <LiveMap layer={layer} variant={variant} under={under} time={time} opacity={opacity} showCoast={showCoast} showLabels={showLabels} showStorms={showStorms && !demoName && !archive}
                showTrajectory={showTrajectory && (!history || !!demoName)} pastTrack={pastTrack} forecast={fc.s === "ok" ? fc.f : null} actualTrack={actualTrack}
                markerLabel={recordLabel} cyclones={all} selectedId={sel?.id ?? null} onSelect={setSelectedId} view={view} onTileProblem={onTileProblem} />
              {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions -- Escape from any nested input closes native details and restores summary focus */}
              <details className="layers" open={layersOpen} onKeyDown={(event) => {
                if (event.key === "Escape") {
                  event.currentTarget.open = false;
                  event.currentTarget.querySelector("summary")?.focus();
                }
              }}>
                <summary><Icon name="layers" size={16} />Layers</summary>
                <div role="radiogroup" aria-label="Satellite layer">
                  {LAYERS.map((l) => (
                    <label key={l.id} className={l.id === layer.id ? "on" : ""}>
                      <input type="radio" name="layer" checked={l.id === layer.id} onChange={() => chooseLayer(l.id)} />
                      <span>{l.label}{l.kind === "nrt" && (nrt === "loading" ? " (checking)" : nrt === null ? " (unavailable)" : "")}</span>
                    </label>
                  ))}
                </div>
                <label className="slider">Imagery opacity<input type="range" min="0.2" max="1" step="0.05" value={opacity} onChange={(e) => setOpacity(+e.target.value)} /></label>
                <label className="chk"><input type="checkbox" checked={showCoast} onChange={(e) => setShowCoast(e.target.checked)} />Coastlines</label>
                <label className="chk"><input type="checkbox" checked={showLabels} onChange={(e) => setShowLabels(e.target.checked)} />City and sea names</label>
                {!demoName && !archive && <label className="chk"><input type="checkbox" checked={showStorms} onChange={(e) => setShowStorms(e.target.checked)} />{recordLabel} cyclone markers</label>}
                <label className="chk"><input type="checkbox" checked={showTrajectory} onChange={(e) => setShowTrajectory(e.target.checked)} />Track and forecast cone</label>
              </details>
              {showTrajectory && (!history || !!demoName) && fc.s === "ok" && (
                <ul className="tj-legend" aria-label="Track legend">
                  <li><i className="observed" />{demoName ? "Historical best track" : "GDACS reported track"}</li>
                  <li><i className="forecast" />{fc.f.source === "trained-sequence-model" ? "Experimental model" : "Motion extrapolation"}</li>
                  {actualTrack.length > 1 && <li><i className="actual" />Later best-track fixes</li>}
                  <li><i className="cone" />Uncalibrated error radius</li>
                </ul>
              )}
              {/* Hidden during a hindcast: the map is showing a historical storm, so a
                  card describing a different, live one belongs to a different picture. */}
              {sel && !demoName && !archive && (
                <div className="storm" aria-live="polite">
                  <div className="s-head"><b>{recordLabel}: {sel.name}</b><span className="alert" style={{ background: ALERT_COLOR[sel.alert] ?? "var(--mute)" }}>{ALERT_TEXT[sel.alert] ?? sel.alert}</span></div>
                  <dl>
                    <dt>Location</dt><dd>{sel.nio ? "Bay of Bengal / Arabian Sea" : "Outside the North Indian Ocean"}</dd>
                    <dt>Wind</dt><dd>{sel.windKt != null ? `${sel.windKt} kt (${kmh(sel.windSource?.kt ?? sel.windKt)} km/h)` : "not reported"}</dd>
                    <dt>Position</dt><dd>{Math.abs(sel.lat).toFixed(1)}°{sel.lat >= 0 ? "N" : "S"} {Math.abs(sel.lon).toFixed(1)}°{sel.lon >= 0 ? "E" : "W"}</dd>
                    <dt>Event start</dt><dd>{when(sel.from)}</dd>
                    <dt>Record modified</dt><dd>{when(sel.updated)}</dd>
                  </dl>
                  <div className="s-act"><button onClick={() => fly([sel.lat, sel.lon], 6)}>Fly to storm</button>{sel.url && <a href={sel.url} target="_blank" rel="noreferrer">GDACS report</a>}</div>
                </div>
              )}
            </div>
            {(blank || (wanted.kind === "nrt" && nrt === null)) && (
              <p className="banner" role="status">
                {wanted.kind === "nrt" && nrt === null ? "The near real-time layer is not answering, so true colour is shown." : "This image is not available yet. Use the timeline to step back."}
              </p>
            )}
            <p className="note">NASA GIBS {variant.layer}. Requested {time}. Acquisition time unknown. Visual context only. {layer.note} Dimmer areas are filled in from the previous day's true colour. Click the map once to zoom with the scroll wheel.</p>
          </Card>

          {!archive && <div className="rail">
            <Card id="alerts" title="Storm alerts" icon="bell" i={2} aside={<span className="pill">{feed?.currentCount != null ? feed.currentCount + " active" : "Current count unknown"}</span>}>
              <div className="tools">
                <button onClick={() => reload(v => v+1)}>Refresh feed</button>
                <input type="search" placeholder="Filter storms" aria-label="Filter storms" value={filter} onChange={e => searchStorms(e.target.value)}/>
                <label><input type="checkbox" checked={local} onChange={e => restrict(e.target.checked)}/> Near India only</label>
              </div>
              <p role="status">{status}</p>
              {route === "storm" && selectedId && !sel && <p>Requested storm unavailable. Select another report.</p>}
              {!matches.length && all.length > 0 && <p>No matching reports.</p>}
              {feed?.lastKnown && <p className="note">Provider-reported GDACS events. Observation time unknown. Retrieved {feed.lastSuccess}. Alert colours indicate humanitarian impact. Wind averaging period unknown. Retrieval age measures feed access only.</p>}
              <ul className="alerts">
                {matches.map((c) => (
                  <li key={c.id}>
                    <button onClick={() => pick(c)} aria-pressed={sel?.id === c.id}>
                      <i style={{ background: ALERT_COLOR[c.alert] ?? "var(--mute)" }} />
                      <span><b>{recordLabel}: {c.name}</b><small>{ALERT_TEXT[c.alert] ?? c.alert}{c.windKt != null ? `, ${c.windKt} kt` : ", wind unknown"}{c.nio ? ", near India" : ", other basin"}</small><small>Updated {when(c.updated)}</small></span>
                    </button>
                  </li>
                ))}
              </ul>
              {sel && !demoName && <p className="note">Selected track · {fixes.length ? fixes.length + " reported fixes" : "Unknown"}<br/>
                {route !== "storm" && <a href={"?view=storm&storm=" + encodeURIComponent(sel.id)}>Inspect selected storm →</a>}</p>}
              {feed?.ok && <p className="note">Source: {feed.source}. {feed.stale ? "Last successful update. " : ""}Colours are GDACS humanitarian levels, not IMD categories.</p>}
            </Card>

            {route === "storm" && sel && !demoName && <section className="work"><h2>{recordLabel} · {sel.name}</h2>
              <p>GDACS · {sel.windKt == null ? "Wind unknown" : sel.windKt + " kt"} · Averaging period unknown</p>
              <h3>Reported track</h3>
              {!fixes.length && <p>Track fixes unavailable.</p>}
              <ol>{fixes.map((fix,i) => <li key={i}>{when(fix.time)} · {fix.lat}°, {fix.lon}°</li>)}</ol>
            </section>}
            {(overview || route === "monitoring") && <Card id="weather" title="Current conditions" icon="temp" i={3} aside={
              <select value={city} onChange={(e) => setCity(e.target.value)} aria-label="City">{CITIES.map((c) => <option key={c[0]}>{c[0]}</option>)}</select>}>
              {wx.s === "loading" && <p className="muted">Loading weather…</p>}
              {wx.s === "err" && <p className="warn">The weather service could not be reached. <small>Reason: {wx.msg}</small></p>}
              {w && (
                <>
                  <div className="now"><b>{Math.round(w.temp)}°C</b>
                    <ul><li>Humidity {Math.round(w.humidity)}%</li><li>Pressure {Math.round(w.pressure)} hPa</li><li>Wind {Math.round(w.windKmh)} km/h from {COMPASS[Math.round(w.windDir / 45) % 8]}</li><li>Gusts {Math.round(w.gustKmh)} km/h</li></ul></div>
                  <h3>Pressure, 48 hours</h3>
                  <PressureChart series={w.series} nowIndex={w.nowIndex} />
                  {w.tendency3h !== null && (
                    <p className={`tend ${w.tendency3h <= -3 ? "fast" : ""}`}>
                      {Math.abs(w.tendency3h).toFixed(1)} hPa {w.tendency3h < 0 ? "fall" : "rise"} in the last 3 hours.
                      {w.tendency3h <= -3 && " A fall this fast can mean a storm or front is approaching. Check official bulletins."}
                    </p>
                  )}
                  <p className="note">Weather data by <a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo.com</a>, model values at {city}, valid {w.time}. Surface pressure at the city. Retrieved {w.provenance.retrievedAt ?? "unknown"}.</p>
                </>
              )}
            </Card>}
          </div>}

          <div className="bottom">
            {!focused && route !== "monitoring" && trajectoryPanel}
            <Card id="timeline" title="Timeline playback" icon="clock" i={4}>
              <div className="tl">
                <button className="round" onClick={() => setPlaying((p) => !p)} aria-label={playing ? "Pause" : "Play"}><Icon name={playing ? "pause" : "play"} size={18} /></button>
                <button className="round ghost" onClick={() => { setStep(0); setPlaying(false); }} aria-label="Jump to latest image" title="Latest"><Icon name="skip" size={16} /></button>
                <div className="seg" role="group" aria-label="Playback speed">{[1, 2, 4].map((s) => <button key={s} aria-pressed={speed === s} onClick={() => setSpeed(s)}>{s}x</button>)}</div>
                <output className="frame">{frameLabel}</output>
              </div>
              <input className="scrub" type="range" min="0" max={maxStep} value={maxStep - step} aria-label="Image time" onChange={(e) => { setStep(maxStep - +e.target.value); setPlaying(false); }} />
              <div className="ticks"><span>{isNrt ? "6 hours earlier" : "7 days earlier"}</span><span>Latest</span></div>
              <p className="note">{isNrt ? "Each step is 10 minutes." : "Each step is one day."} Frames load as they play, so the first loop can be slow.</p>
            </Card>

            {overview && <><Card title="Live indicators" icon="dash" i={5}>
              <div className="gauges">
                <Gauge value={strongest?.windKt ?? null} max={180} text={strongest?.windKt != null ? String(strongest.windKt) : "–"} label={recordLabel + " strongest wind"} caption="knots, scale to 180" color="var(--blue)" />
                <Gauge value={feed?.lastKnown ? nioList.length : null} max={5} text={feed?.lastKnown ? String(nioList.length) : "—"} label="Near India" caption={recordLabel + " events"} color="var(--orange)" />
                <Gauge value={feed?.lastKnown?.reportedCount ?? null} max={10} text={feed?.lastKnown ? String(all.length) : "—"} label="Worldwide" caption={recordLabel + " events"} color="var(--teal)" />
                <Gauge value={isNrt ? delayMin : step} max={isNrt ? 360 : 7} text={isNrt ? `${delayMin}m` : `${step}d`} label="Request offset" caption={isNrt ? "before current slot" : "days back"} color="var(--violet)" />
              </div>
            </Card>

            <Card title={recordLabel + " storm strength"} icon="storm" i={6} aside={<span className="pill">{feed?.lastKnown ? recordLabel + ": " + alertCount("Red") + " red · " + alertCount("Orange") + " orange · " + alertCount("Green") + " green" : "Unknown"}</span>}>
              {all.length === 0 ? <p className="muted">{status}</p> : (
                <ul className="bars">
                  {[...all].sort((a, b) => (b.windKt ?? 0) - (a.windKt ?? 0)).map((c) => (
                    <li key={c.id}><span>{c.name}</span><div><i style={{ width: `${Math.min(100, ((c.windKt ?? 0) / 180) * 100)}%`, background: ALERT_COLOR[c.alert] ?? "var(--mute)" }} /></div><b>{c.windKt != null ? `${c.windKt} kt` : "n/a"}</b></li>
                  ))}
                </ul>
              )}
            </Card></>}
          </div>
        </div>}
        {(overview || ["research","status","forecast"].includes(route)) && <ServicePanel services={services} feed={feed} replay={!!demoSet}/>}

        {(overview || route === "research" || route === "forecast") && <section id="research" className="about">
          <Reveal><h2>The research</h2>
            <p>CycloneSense joins NOAA IBTrACS storm records with NASA MODIS satellite chips and keeps all observations from each storm in one split. Model A is an experimental infrared wind estimator. Archived errors describe past evaluations only. This research estimate is not an official intensity advisory.</p></Reveal>
          <Reveal delay={80}><WindEstimator /></Reveal>
          <Reveal delay={120}><h2 id="safety">Official warnings come first</h2>
            <p>CycloneSense is a research project, not a warning system. For warnings and evacuation advice, follow the India Meteorological Department and your state disaster authority.</p>
            <p><a href="https://mausam.imd.gov.in/" target="_blank" rel="noreferrer">IMD weather and cyclone bulletins</a></p></Reveal>
        </section>}
        <footer className="credits"><a href="?view=welcome">About CycloneSense</a> · Imagery: NASA GIBS / EOSDIS, JMA Himawari. Cyclone positions: GDACS. Weather: Open-Meteo.com (CC BY 4.0). Coastlines: Natural Earth.</footer>
      </main>
    </div>
  );
}
