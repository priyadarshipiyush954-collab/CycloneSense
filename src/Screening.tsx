import { useEffect, useMemo, useState } from "react";
import { enterprise, type Saved } from "./enterprise";
import { SiteMap } from "./SiteMap";

type Storm = { id:string; code:string; name:string; classification:string };
type Replay = { id:string; org_id:string; storm_id:string; method:string; generated_at:string };
export type Assessment = {
  id:string; asset_id:string; asset_version:number; org_id:string; generated_at:string;
  freshness:string; distance_km:number; radius_km:number; kind:string;
  evidence:{
    site:{lat:number;lon:number}; storm:string; source:string; classification:string;
    coverage:string; inside:boolean; sample:number|null; segment_end:number|null;
    gaps:number[]; points:{lat:number;lon:number;time:string}[];
  };
};

function checked(value:unknown, site:Saved) {
  const item=value as Assessment;
  if(item.org_id!==site.org_id || item.asset_id!==site.id || !Number.isFinite(item.distance_km) ||
    !Number.isFinite(item.radius_km) || !Array.isArray(item.evidence.points) || !item.evidence.points.length ||
    !Array.isArray(item.evidence.gaps) || [item.evidence.site,...item.evidence.points].some(p=>
      !Number.isFinite(p.lat)||!Number.isFinite(p.lon)||Math.abs(p.lat)>90||Math.abs(p.lon)>180)) throw Error();
  return item;
}

export function Screening({site,token,writable}:{site:Saved;token:string;writable:boolean}) {
  const headers=useMemo(()=>({Authorization:"Bearer "+token,"X-Organization":site.org_id}),[token,site.org_id]);
  const [storms,list]=useState<Storm[]>([]);
  const [storm,select]=useState("");
  const [source,choose]=useState("historical");
  const [radius,change]=useState("250");
  const [history,update]=useState<Assessment[]>([]);
  const [replays,save]=useState<Replay[]>([]);
  const [selected,show]=useState("");
  const [message,report]=useState("");
  const [busy,wait]=useState(false);
  const active=history.find(a=>a.id===selected)??history[0];
  const evidence=active?.evidence;
  useEffect(()=>{
    let mounted=true;
    void Promise.all(["/storms?limit=100","/predictions?limit=100","/assets/"+site.id+"/assessments"].map(
      path=>enterprise(path,{headers}))).then(([events,results,records])=>{
        if(!mounted)return;
        if(!Array.isArray(events)||!Array.isArray(results)||!Array.isArray(records))throw Error();
        const available=events.filter(s=>import.meta.env.VITE_PRIVATE_DEMO?s.code==="synthetic":s.code==="ibtracs"||s.classification==="provider_reported");
        list(available);
        select(import.meta.env.VITE_PRIVATE_DEMO?(available[0]?.id??""):available.find(s=>s.code==="ibtracs")?.id??"");
        save(results.filter(r=>r.org_id===site.org_id));
        update(records.map(row=>checked(row,site)));
      }).catch(()=>{if(mounted)report("Screening records unavailable. Refresh records to retry.");});
    return ()=>{mounted=false;};
  },[headers,site]);
  async function run(){
    wait(true);report("");
    const post=(path:string,body:unknown)=>enterprise(path,{headers:{...headers,"Content-Type":"application/json"},
      method:"POST",body:JSON.stringify(body)});
    try{
      let method=source;
      if(source==="replay"){
        const fixes=await enterprise("/storms/"+encodeURIComponent(storm)+"/observations?limit=100",{headers});
        if(!Array.isArray(fixes)||fixes.length<4)throw Error();
        const anchor=fixes.sort((a,b)=>Date.parse(a.observed_at)-Date.parse(b.observed_at))[3];
        const pred=await post("/predictions/trajectory",{storm_id:storm,observation_id:anchor.id}) as Replay;
        if(pred.org_id!==site.org_id || pred.storm_id!==storm)throw Error();
        save(items=>[pred,...items]);choose(pred.id);method=pred.id;
      }
      const forecast=method!=="historical" && method!=="current";
      const row=checked(await post("/assessments",{asset_id:site.id,storm_id:storm,radius_km:Number(radius),
        kind:forecast?"prediction":method,prediction_id:forecast?method:undefined}),site);
      update(items=>[row,...items].slice(0,25));show(row.id);
    }catch{report("No eligible position or screening unavailable. Saved history is unchanged.");}
    finally{wait(false);}
  }
  const provider=storms.find(s=>s.id===storm)?.classification==="provider_reported";
  const end=evidence?.segment_end;
  return <section>
    <h3>Geometric screening</h3>
    {writable && <form className="tools" onSubmit={e=>{e.preventDefault();void run();}}>
      <label>Storm<select aria-label="Storm" value={storm} onChange={e=>{
        select(e.target.value);choose(import.meta.env.VITE_PRIVATE_DEMO||storms.find(s=>s.id===e.target.value)?.code==="ibtracs"?"historical":"current");
      }} required>
        <option value="">Choose storm</option>
        {storms.map(s=><option key={s.id} value={s.id}>{s.name} · {s.code}</option>)}
      </select></label>
      <label>Track source<select value={source} onChange={e=>choose(e.target.value)}>
        {!provider && <option value="historical">{import.meta.env.VITE_PRIVATE_DEMO?"Synthetic track":"Historical best track"}</option>}
        <option value="current">Current position if available</option>
        {!provider && !import.meta.env.VITE_PRIVATE_DEMO && <option value="replay">Replay from first four fixes</option>}
        {replays.filter(r=>r.storm_id===storm).map(r=><option key={r.id} value={r.id}>{r.method} · {r.generated_at}</option>)}
      </select></label>
      <label>Radius (km)<input type="number" min="1" max="2000" required value={radius} onChange={e=>change(e.target.value)}/></label>
      <button disabled={busy||!storm}>{busy?"Calculating…":"Screen site"}</button>
    </form>}
    {message && <p role="status">{message}</p>}
    <p>Distance filter only. Physical hazard, vulnerability and loss are unavailable.</p>
    {active && evidence && <><div className="tools"><label>Saved assessments (latest 25)
      <select value={active.id} onChange={e=>show(e.target.value)}>
        {history.map(a=><option value={a.id} key={a.id}>{a.evidence.storm} · {a.kind} · {a.generated_at}</option>)}
      </select></label></div>
      <p aria-live="polite"><strong>Closest distance {active.distance_km.toFixed(2)} km</strong> · {evidence.inside?"Inside":"Outside"} {active.radius_km} km · {active.freshness==="current"?"current at last retrieval only":active.freshness} · site v{active.asset_version}</p>
      <p>{evidence.storm} · {evidence.source} · {evidence.classification} · {evidence.coverage} · {active.generated_at}</p>
      <p>{end ? "Nearest segment between "+evidence.points[end-1].time+" and "+evidence.points[end].time :
        "Nearest sample at "+evidence.points[evidence.sample??0].time}. No impact time inferred.</p>
      <p>{active.kind==="prediction"?"Dashed replay forecast · uncalibrated":"Solid observed path"} · orange marks the closest sample or segment. Circle shows the saved distance filter.</p>
    </>}
    <SiteMap site={site} saved assessment={active}/>
  </section>;
}
