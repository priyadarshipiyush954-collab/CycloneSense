import { useEffect, useState } from "react";
import { enterprise } from "./enterprise";

interface Version {id:string; code:string; family:string; limitation:string; artifact_sha256:string|null}
interface Metric { overall:{mae:number; n:number} }

export function Registry(){
  const [models,setModels] = useState<Version[]>();
  const [metrics,setMetrics] = useState<Record<string,Metric>>();
  useEffect(()=>{
    let active=true;
    void enterprise("/models").then(async data=>{
      if (!Array.isArray(data) || data.some(m=>typeof m?.family!=="string" || typeof m.code!=="string" ||
         typeof m.limitation!=="string" || (m.artifact_sha256 && typeof m.artifact_sha256!=="string"))) throw Error();
      if (active) setModels(data);
      const model=data.find(m=>m.code==="numpy");
      if(!model) return;
      const reports=await enterprise("/models/"+encodeURIComponent(model.id)+"/evaluations?limit=1");
      const values=Array.isArray(reports) && reports[0]?.evidence?.metrics;
      if(active && values) setMetrics(values);
    }).catch(()=>{if(active)setModels(v=>v??[]);});
    return ()=>{active=false;};
  },[]);
  return <section><h2>Registered methods</h2>
    <p>Registry entries describe identities. See runtime status below for availability.</p>
    {!models ? <p>Loading registry…</p> : !models.length ? <p>Registry unavailable.</p> :
      models.map(m=><div className="model-row" key={m.id}><strong>{m.family} · {m.code}</strong>
        <span>{m.artifact_sha256?.slice(0,12) || "No digest"}</span><small>{m.limitation}</small></div>)}
    <h3>Retrospective comparison</h3>
    {metrics ? <><p>Two labeled held-out storms. Overlapping windows provide insufficient evidence for operational skill.</p>
      {["persistence","velocity","numpy"].map(k=>{
        const score=metrics[k]?.overall;
        return Number.isFinite(score?.mae) && Number.isInteger(score.n) ?
          <p key={k}>{k} · mean position error {score.mae.toFixed(2)} km · {score.n} matched estimates</p>:null;
      })}</> : <p>Matched evaluation unavailable.</p>}
  </section>;
}
