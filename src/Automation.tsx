import { useEffect, useState } from "react";
import { call, type Account } from "./Administration";
import { enterprise } from "./enterprise";

type RecordRef={id:string;created_at:string};
type Evidence={asset_id:string;storm_id:string;kind:string;generated_at:string;freshness:string;distance_km:number;
  evidence:{storm:string;classification:string;site:{lat:number;lon:number}}}&RecordRef;
type Rule=RecordRef & {name:string;asset:string;storm:string;kind:string;threshold:number;channel:string;enabled:boolean;cooldown:number;frequency:number};
type Alert=RecordRef & {status:string;delivery:string;evidence:{classification:string;distance_km:number;threshold:number;coverage:string;limits:string;valid_time:string;source:string}};
type State={assessments:Evidence[];rules:Rule[];alerts:Alert[];reports:(RecordRef & {kind:string;format:string;bytes:number})[];
  channels:{kind:string;enabled:boolean}[];status:{recent:boolean;pending:number;reports:boolean}};

export function Automation({account,compact=false}:{account:Account;compact?:boolean}){
  const [data,set]=useState<State>();
  const [refresh,reload]=useState(0);
  const [message,notify]=useState("");
  const [busy,wait]=useState(false);
  const [selection,choose]=useState("");
  const [edit,select]=useState<Rule>();
  const [kind,type]=useState("screening");
  const {org,token,name,role}=account;
  const write=role!=="viewer";
  useEffect(()=>{
    let mounted=true;
    void Promise.all(["/assessments?limit=100","/alert-rules","/alerts?limit=100","/reports","/notification-channels","/scheduler/status"]
      .map(url=>call({org,token,name,role},url))).then(([assessments,rules,alerts,reports,channels,status])=>{
      if(mounted)set({assessments,rules,alerts,reports,channels,status} as State);
    }).catch(()=>{if(mounted){set(undefined);notify("Automation unavailable. Retry to refresh.");}});
    return ()=>{mounted=false;};
  },[org,token,name,role,refresh]);
  async function action(path:string,body?:unknown,method="POST"){
    wait(true);notify(path==="/reports"?"Generating report…":"Saving…");
    try{
      const result=await call(account,path,method,body) as {created?:number};
      notify(result.created!==undefined?result.created+" new alerts":path==="/reports"?"Report generated":"Saved");
      select(undefined);reload(n=>n+1);
    }catch{notify("Request failed. Check evidence, limits and permissions. Refresh before retrying.");}
    finally{wait(false);}
  }
  async function download(id:string,format:string){
    try{
      const data=await enterprise("/reports/"+encodeURIComponent(id)+"/download",
        {headers:{Authorization:"Bearer "+token,"X-Organization":org}},true);
      if(!(data instanceof Blob)||!["application/pdf","text/csv"].includes(data.type.split(";")[0]))throw Error();
      const a=document.createElement("a");
      a.href=URL.createObjectURL(data);a.download="cyclonesense-"+id+"."+format;a.click();
      setTimeout(()=>URL.revokeObjectURL(a.href),2000);
    }catch{notify("Download unavailable. Refresh to retry.");}
  }
  const current=data?.assessments.find(a=>a.id===selection)??data?.assessments[0];
  return <fieldset disabled={busy} className="records">
    <legend>Organization automation</legend>
    <div className="tools"><button onClick={()=>{notify("");reload(n=>n+1);}}>Refresh activity</button></div>
    <p role="status">{message||(!data?"Loading activity…":"")}</p>
    {data && <>
      <p>Scheduler and worker · {data.status.recent?"recent run":"no recent success"} · {data.status.pending} pending deliveries · reports {data.status.reports?"available":"unavailable"}</p>
      <p>In-app and isolated tests only. No operational delivery or official warnings.</p>
      {!compact && <>
        {write && <div className="tools"><label>Assessment evidence<select value={current?.id??""} onChange={e=>choose(e.target.value)}>
          {data.assessments.map(a=><option key={a.id} value={a.id}>{a.evidence.storm} · {a.kind} · {a.distance_km.toFixed(1)} km · {a.freshness} · {a.generated_at}</option>)}
        </select></label></div>}
        {current?<p>Site {current.evidence.site.lat}°, {current.evidence.site.lon}° · {current.evidence.classification} · {current.distance_km.toFixed(2)} km</p>:
          <p>Screen a saved site in Coastal Assets to select evidence here.</p>}
        <h3>Screening rules</h3>
        {write && current && <form key={edit?.id??"new"} className="tools" onSubmit={e=>{
          e.preventDefault();const values=new FormData(e.currentTarget);
          void action("/alert-rules"+(edit?"/"+edit.id:""),{asset:current.asset_id,storm:current.storm_id,kind:current.kind,
            threshold:Number(values.get("threshold")),name:values.get("name"),channel:values.get("channel"),
            frequency:Number(values.get("frequency")),cooldown:Number(values.get("cooldown")),enabled:edit?.enabled??true},edit?"PATCH":"POST");
        }}>
          <label>Rule name<input name="name" required maxLength={80} defaultValue={edit?.name}/></label>
          <label>Distance filter (km)<input type="number" name="threshold" required min={1} max={2000} defaultValue={edit?.threshold??250}/></label>
          <label>Frequency (s)<input type="number" name="frequency" required min={60} max={86400} defaultValue={edit?.frequency??300}/></label>
          <label>Cooldown (s)<input type="number" name="cooldown" required min={60} max={604800} defaultValue={edit?.cooldown??3600}/></label>
          <label>Delivery<select name="channel" defaultValue={edit?.channel??"inbox"}>{data.channels.filter(c=>c.enabled||c.kind===edit?.channel).map(c=><option key={c.kind}>{c.kind}</option>)}</select></label>
          <button>{edit?"Save rule":"Create rule"}</button>
          {edit && <button type="button" onClick={()=>select(undefined)}>Cancel edit</button>}
        </form>}
        {data.rules.map(({id,created_at,...r})=><div className="tools" key={id}>
          <span>{r.name} · {r.kind} · {r.threshold} km · {r.channel} · {r.enabled?"enabled":"disabled"}</span>
          {write && <>
            <button onClick={()=>{
              const a=data.assessments.find(a=>a.asset_id===r.asset&&a.storm_id===r.storm&&a.kind===r.kind);
              if(!a){notify("Matching evidence outside recent history.");return;}
              choose(a.id);select({...r,id,created_at});
            }}>Edit rule</button>
            <button onClick={()=>{const {name,asset,storm,kind,threshold,channel,cooldown,frequency}=r;
              void action("/alert-rules/"+id,{name,asset,storm,kind,threshold,channel,cooldown,frequency,enabled:!r.enabled},"PATCH");
            }}>{r.enabled?"Disable":"Enable"}</button>
          </>}
        </div>)}
        {write && <div className="tools"><button onClick={()=>void action("/evaluate")}>Evaluate due rules</button></div>}
        {role==="owner" && <div className="tools">{["email-test","webhook-test"].map(kind=>{
          const enabled=data.channels.some(c=>c.kind===kind&&c.enabled);
          return <button key={kind} onClick={()=>void action("/notification-channels",{kind,enabled:!enabled})}>{enabled?"Disable ":"Enable "}{kind}</button>;
        })}</div>}
        <h3>Alerts · {data.alerts.filter(a=>a.status==="open").length} open among latest 100</h3>
        {!data.alerts.length && <p>No recorded alerts.</p>}
        {data.alerts.map(a=><details id={"alert-"+a.id} key={a.id}>
          <summary>{a.status} · {a.evidence.classification} · {a.evidence.distance_km.toFixed(2)} km · {a.delivery}</summary>
          <p>{a.evidence.source} · {a.evidence.valid_time} · {a.evidence.coverage} · {a.evidence.threshold} km filter · {a.evidence.limits}</p>
          {write && ["open","acknowledged"].includes(a.status) && <div className="tools">
            {a.status==="open" && <button onClick={()=>void action("/alerts/"+a.id+"/acknowledge")}>Acknowledge</button>}
            <button onClick={()=>void action("/alerts/"+a.id+"/resolve")}>Resolve</button></div>}
        </details>)}
        <h3>Evidence reports</h3>
        {write && <div className="tools"><label>Report type<select value={kind} onChange={e=>type(e.target.value)}>
          <option value="screening">Selected assessment</option><option value="historical">Historical storm</option><option value="summary">Organization summary</option>
        </select></label>
        {["pdf","csv"].map(format=><button key={format} disabled={!current&&kind!=="summary"} onClick={()=>void action("/reports",
          {format,kind,assessment:kind==="screening"?current?.id:undefined,storm:kind==="historical"?current?.storm_id:undefined})}>Generate {format.toUpperCase()}</button>)}</div>}
        {!data.reports.length && <p>No reports yet.</p>}
        {data.reports.map(r=><div className="tools" key={r.id}><span>{r.created_at} · {r.kind} · {r.bytes} bytes</span>
          <button onClick={()=>void download(r.id,r.format)}>Download {r.format.toUpperCase()}</button></div>)}
      </>}
    </>}
  </fieldset>;
}
