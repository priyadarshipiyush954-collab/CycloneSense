import { Portfolio } from "./Portfolio";
import { Registry } from "./Registry";
import { enterprise } from "./enterprise";
import { useEffect, useState } from "react";
import type { ActiveCycloneResult } from "../shared/cycloneFeed";

export const pages = [
  ["overview","Overview","dash"], ["monitoring","Live Monitoring","map"],
  ["storm","Storm Intelligence","storm"], ["assets","Coastal Assets","layers"],
  ["forecast","Forecast Lab","flask"], ["history","Historical Analysis","clock"],
  ["research","Research and Models","temp"], ["reports","Alerts and Reports","bell"],
  ["status","System Status","shield"],
];
const researchBase = import.meta.env.VITE_API_URL?.trim().replace(/\/$/, "") ?? "";
const params = new URLSearchParams(location.search);
export const [route, title] = pages.find(([key]) => params.get("view") === key) ?? pages[0];
export const stormId = params.get("storm");

type Info = Record<string, unknown>;
const object = (x: unknown): Info => x && typeof x === "object" && !Array.isArray(x) ? x as Info : {};
const sha = (x: unknown) => typeof x === "string" && /^[0-9a-f]{40}$/.test(x) ? x.slice(0,10) : "Unknown";
const models = [
  ["trajectory_sequence","Learned trajectory"], ["trajectory_extrapolation","Motion extrapolation"],
  ["image_wind_regression","Wind regression · Model A"], ["image_morphology_heuristic","Image morphology · heuristic"],
  ["synthetic_demonstration","Synthetic examples"],
];

export function useServices() {
  const [backend,setBackend] = useState<Info[]>([]);
  useEffect(()=>{
    void Promise.all(["/health","/ready","/capabilities"].map(path=>enterprise(path).then(object).catch(()=>({})))).then(setBackend);
  },[]);
  const [data, setData] = useState<Info[]>([]);
  useEffect(() => {
    const ctl = new AbortController();
    const get = async (url: string) => {
      try {
        const res = await fetch(url, {cache:"no-store",signal:AbortSignal.any([ctl.signal,AbortSignal.timeout(6000)])});
        return res.ok || (url === "/ready" && res.status === 503) ? object(await res.json()) : {};
      } catch { return {}; }
    };
    void Promise.all(["/api/health","/ready",researchBase ? researchBase + "/capabilities" : "/api/capabilities","/release.json"].map(get)).then(result => {
      if (!ctl.signal.aborted) setData(result);
    });
    return () => ctl.abort();
  }, []);
  const [health={}, ready={}, api={}, build={}] = data;
  const capabilities = Array.isArray(api.capabilities) ? api.capabilities.map(object) : [];
  const release = object(api.release);
  return {
    identity:backend[2]?.managed===true?"Managed configuration present · hosted verification pending":
      backend[2]?.identityConfigured===true?"Bearer verification configured":backend[2]?.identityConfigured===false?"Unconfigured":"Unknown",
    enterprise:backend[0]?.alive === true ? "Responding" : "Unknown",
    database:backend[1]?.database === true ? "Ready" : "Not verified",
    build:sha(build.commitSha), server:sha(object(health.release).commitSha), research:sha(release.commitSha),
    live:health.status === "ok" && health.service === "cyclonesense" ? "Responding" : "Unknown",
    ready:ready.ready === true ? "Ready" : ready.ready === false ? "Not ready" : "Unknown",
    api:release.runtimeProfile === "research-api" && api.serviceStatus === "available" ? "Responding" : "Unknown",
    models:models.map(([id,label]) => {
      const c = capabilities.find(item => item.id === id);
      const state = c?.state;
      const learned = id === "image_wind_regression" || id === "trajectory_sequence";
      const status = state === "ready" && c?.available === true && (!learned || c.artifactVerified === true) ? "Available" :
        typeof state === "string" && ["missing","disabled","loading","unsupported_runtime","verification_failed","unverified","failed","fixture"].includes(state)
          ? state.replaceAll("_"," ") : "Unknown";
      const method = typeof c?.method === "string" && /^(numpy|pytorch|torch)[a-z0-9_-]*$/i.test(c.method) ? c.method : "";
      const verified = c?.artifactVerified === true ? "Verified" : c?.artifactVerified === false ? "Unverified" : "Unknown";
      return [label,status,method,verified];
    }),
  };
}

export function ServicePanel({services, feed, replay}: {services:ReturnType<typeof useServices>;feed:ActiveCycloneResult|null;replay:boolean}) {
  const rows = [
    ["Enterprise API",services.enterprise],["Identity configuration",services.identity],["Database readiness",services.database],
    ["Monitoring liveness",services.live],["Monitoring readiness",services.ready],["Research API",services.api],
    ["GDACS feed",feed?.state ?? "Unknown"],["Last successful retrieval",feed?.lastSuccess ?? "Unknown"],
    ["Historical replay",replay ? "Archive loaded" : "Not loaded"],["Official advisories","No integration"],
    ["Build / monitoring / capability release", [services.build,services.server,services.research].join(" / ")],
  ];
  return <section className="work"><h2>System capabilities</h2>
    <dl className="readings">{rows.map(([key,value]) => <div key={key}><dt>{key}</dt><dd>{value}</dd></div>)}</dl>
    {route === "status" && <><IngestionStatus/><details><summary>Private automation status</summary><Portfolio mode="status"/></details></>}
    {(route === "forecast" || route === "research") && <Registry/>}
    <h2>Research runtime</h2>
    {services.models.map(([label,status,method,verified],i) => <div className="model-row" key={label}>
      <strong>{label}</strong><span>{status} {method}</span>{(i === 0 || i === 2) && <small>Artifact · {verified}</small>}
    </div>)}
    <p>NumPy and PyTorch availability depends on the responding runtime. A separate function cannot attest to another service’s loaded weights. Model A requires authorized, verified weights. No method is approved for operational forecasts.</p>
  </section>;
}

export function Reports() {
  const [message, setMessage] = useState("");
  async function download(kind: string) {
    setMessage("Checking synthetic export…");
    try {
      const response = await fetch(researchBase + "/export/" + kind + "?cyclone_id=demo", {signal:AbortSignal.timeout(6000)});
      if (!response.ok) throw new Error();
      const text = await response.text();
      if (kind === "geojson") {
        const geo = JSON.parse(text);
        if (geo?.type !== "FeatureCollection" || geo.features.length !== 1 ||
          geo.features[0].properties.cyclone_id !== "demo" ||
          geo.features[0].properties.provenance.sourceClass !== "synthetic_example") throw new Error();
      } else if (!text.startsWith("SYNTHETIC EXAMPLE | CycloneSense demo-bulletin")) throw new Error();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(new Blob([text], {type:"text/plain"}));
      link.download = "synthetic-example." + (kind === "geojson" ? "geojson" : "txt");
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
      setMessage("Synthetic example prepared.");
    } catch { setMessage("Verified synthetic export unavailable on this runtime."); }
  }
  return <section className="work"><h2>Research exports</h2>
    <p>Only fixed synthetic examples are eligible. These files contain no customer sites or current incident reports.</p>
    <div className="tools">{["geojson","bulletin"].map(kind => <button key={kind} onClick={() => void download(kind)}>Download synthetic {kind}</button>)}</div>
    <p role="status">{message}</p><h2>Private alerts and reports</h2>
    <Portfolio mode="reports"/>
  </section>;
}


function IngestionStatus() {
  const [sources, setSources] = useState<Info[]>();
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    setSources(undefined);
    enterprise("/feed-health").then(data => {
      if (!Array.isArray(data) || !data.every(s => typeof s?.code === "string" &&
        typeof s.provider === "string" && typeof s.product === "string" &&
        ["healthy","degraded","stale","unavailable","unknown"].includes(s.state))) throw new Error();
      if (active) setSources(data.map(object));
    }).catch(() => { if (active) setSources([]); });
    return () => {active=false;};
  }, [attempt]);
  const display = (value: unknown) => typeof value === "string" || typeof value === "number" ? value : "Unknown";
  return <section className="ingestion">
    <h2>Data ingestion</h2>
    <p>Manual imports are independent of live monitoring. Historical and synthetic records cannot establish current activity.</p>
    <div className="tools"><button onClick={() => retry(v => v+1)}>Refresh source status</button></div>
    {!sources ? <p role="status">Loading source status…</p> :
      !sources.length ? <p role="status">Ingestion status unavailable.</p> :
      sources.map(s => <details key={String(s.code)}>
        <summary>{display(s.provider)} · {display(s.product)} · {display(s.state)}</summary>
        <dl className="readings">
          {Object.entries({scope:"Coverage",classification:"Source class",authorization_status:"Authorization",
            rights:"Data rights",last_attempt:"Last attempt",last_success:"Last success",accepted:"Accepted",
            rejected:"Rejected",snapshot_id:"Accepted snapshot",deadline:"Freshness deadline",failure:"Failure reason"})
            .map(([key,label]) => <div key={key}><dt>{label}</dt><dd>{key==="failure" && s.failure===null && typeof s.last_attempt==="string" ? "None reported" : display(s[key])}</dd></div>)}
        </dl>
      </details>)}
  </section>;
}
