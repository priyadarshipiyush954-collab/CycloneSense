import { useEffect, useMemo, useState } from "react";
import { identify, portfolio, type Saved } from "./enterprise";
import { categories, type Site } from "./demoSites";
import { Screening } from "./Screening";

function reason(err:unknown) {
  const messages:Record<string,string> = {
    "401":"Authentication required. Sign in again.", "403":"Membership or write permission required.",
    "412":"Site changed. Refresh before editing.", "422":"Check the name, category and coordinates.",
    "404":"Site no longer available.", "503":"Enterprise database or identity service unavailable.",
  };
  return (err instanceof Error && messages[err.message]) || "Enterprise API unavailable or invalid response. Retry.";
}

export function Portfolio() {
  const [session, connect] = useState<{token:string;orgs:Awaited<ReturnType<typeof identify>>}>();
  const [org, choose] = useState("");
  const [error, report] = useState("");
  const [busy, wait] = useState(false);
  if (!session) return <section className="work">
    <h2>Authentication required</h2>
    <p>Use an authorized short-lived access token for this session. Only synthetic test data is permitted. Reloading requires authentication again.</p>
    <form className="tools" onSubmit={e=>{
      e.preventDefault();
      const token = String(new FormData(e.currentTarget).get("token")).trim();
      e.currentTarget.reset();
      wait(true); report("");
      identify(token).then(orgs=>{choose(orgs[0].id); connect({token,orgs});})
        .catch(err=>report(reason(err))).finally(()=>wait(false));
    }}>
      <label>Access token<input name="token" autoComplete="off" type="password" required maxLength={8192}/></label>
      <button className="btn" disabled={busy}>Connect</button>
    </form>
    {error && <p role="alert">{error}</p>}
  </section>;
  return <section className="work">
    <h2>Organization portfolio</h2>
    <div className="tools"><select aria-label="Organization" value={org} onChange={e=>choose(e.target.value)}>
      {session.orgs.map(o=><option key={o.id} value={o.id}>{o.name} · {o.role}</option>)}
    </select><button onClick={()=>connect(undefined)}>Disconnect</button></div>
    <Records key={org} token={session.token} org={org} writable={session.orgs.find(o=>o.id===org)?.role!=="viewer"}/>
  </section>;
}

function Records({token,org,writable}:{token:string;org:string;writable:boolean}) {
  const client = useMemo(()=>portfolio(token,org),[token,org]);
  const [page,show] = useState<{items:Saved[];more:boolean}>();
  const [selected,select] = useState("");
  const [query,search] = useState("");
  const [kind,filter] = useState("");
  const [offset,move] = useState(0);
  const [revision,refresh] = useState(0);
  const [error,report] = useState("");
  const [busy,wait] = useState(false);
  const [draft,edit] = useState<(Site & {version?:number})>();
  useEffect(()=>{
    let active=true;
    show(undefined); report(""); edit(undefined);
    const timer=setTimeout(()=>client.list(query,kind,offset).then(result=>{
      if (active) show(result);
    }).catch(err=>{if (active) report(reason(err));}),180);
    return ()=>{active=false; clearTimeout(timer);};
  },[client,query,kind,offset,revision]);
  const current=page?.items.find(s=>s.id===selected) ?? page?.items[0];
  async function save(site:Site & {version?:number}, remove=false) {
    wait(true); report("");
    try {
      await client.write(site,site.version,remove);
      search(""); filter(""); move(0); select(site.id); refresh(n=>n+1);
    } catch(err) { report(reason(err)); }
    finally { wait(false); }
  }
  return <fieldset disabled={busy} className="records">
    <div className="tools">
      <input type="search" aria-label="Search saved sites" placeholder="Search saved sites" maxLength={100} value={query} onChange={e=>{move(0);search(e.target.value);}}/>
      <select aria-label="Saved category" value={kind} onChange={e=>{move(0);filter(e.target.value);}}>
        <option value="">All categories</option>{categories.map(k=><option key={k}>{k}</option>)}
      </select>
      <button onClick={()=>refresh(n=>n+1)}>Refresh records</button>
      {writable && page && <button onClick={()=>edit({id:"",name:"",kind:categories[0],lat:15,lon:80})}>Add site</button>}
    </div>
    {error && <p role="alert">{error}</p>}
    {!page && !error && <p role="status">Loading records…</p>}
    {draft && <form className="tools" onSubmit={e=>{e.preventDefault();void save(draft);}}>
      <label>Site name<input required maxLength={100} value={draft.name} onChange={e=>edit({...draft,name:e.target.value})}/></label>
      <label>Category<select value={draft.kind} onChange={e=>edit({...draft,kind:e.target.value})}>{categories.map(k=><option key={k}>{k}</option>)}</select></label>
      {(["lat","lon"] as const).map(k=>{
        const max=k==="lat"?90:180;
        return <label key={k}>{k==="lat"?"Latitude":"Longitude"}<input type="number" required step="any" min={-max} max={max}
          value={Number.isFinite(draft[k])?draft[k]:""} onChange={e=>edit({...draft,[k]:e.target.valueAsNumber})}/></label>;
      })}
      <button className="btn">Save record</button><button type="button" onClick={()=>edit(undefined)}>Cancel</button>
    </form>}
    {page && <div className="portfolio"><div>
      {page.items.map(s=><button key={s.id} className="site" aria-pressed={current===s} onClick={()=>{select(s.id);edit(undefined);}}>{s.name}</button>)}
      <div className="tools"><button disabled={!offset} onClick={()=>move(offset-20)}>Previous</button>
        <button disabled={!page.more} onClick={()=>move(offset+20)}>Next</button></div>
    </div>{current ? <div><h3>{current.name}</h3><p>{current.kind} · {current.lat}°, {current.lon}°</p>
      <small>Created {current.created_at} · Updated {current.updated_at}</small>
      {writable && <div className="tools"><button onClick={()=>edit(current)}>Edit record</button>
        <button onClick={()=>void save(current,true)}>Archive record</button></div>}
      <Screening key={current.id+current.version} site={current} token={token} writable={writable}/>
    </div> : <p>No matching records.</p>}</div>}
  </fieldset>;
}
