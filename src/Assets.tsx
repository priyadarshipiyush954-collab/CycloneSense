import { useState } from "react";
import { categories, demoSites, type Site } from "./demoSites";
import { SiteMap } from "./SiteMap";
import { Portfolio } from "./Portfolio";

export function Assets() {
  const [privateMode, change] = useState(location.hash === "#organization");
  return <>
    <div className="tools">
      <button aria-pressed={!privateMode} onClick={()=>{history.replaceState(null,"",location.pathname+location.search); change(false);}}>Synthetic demo</button>
      <button aria-pressed={privateMode} onClick={()=>{history.replaceState(null,"","#organization"); change(true);}}>Saved sites</button>
    </div>
    {privateMode ? <Portfolio/> : <Demo/>}
  </>;
}

function Demo() {
  const [store] = useState(demoSites);
  const [sites, setSites] = useState(store.list);
  const [id, select] = useState(sites[0].id);
  const [draft, edit] = useState<Site | null>(null);
  const [query, search] = useState("");
  const [kind, filter] = useState("");
  const matches = sites.filter(s => (!kind || kind === s.kind) && s.name.toLowerCase().includes(query.trim().toLowerCase()));
  const current = matches.find(s => s.id === id) ?? matches[0];
  return <section className="work">
    <h2>Synthetic portfolio</h2>
    <p>Fictional locations only. Never enter customer data. Changes reset when you leave or reload this page.</p>
    <div className="tools">
      <input aria-label="Search sites" placeholder="Search sites" value={query} onChange={e => search(e.target.value)}/>
      <select aria-label="Filter category" value={kind} onChange={e => filter(e.target.value)}>
        <option value="">All categories</option>{categories.map(k => <option key={k}>{k}</option>)}
      </select>
      <button className="btn" onClick={() => edit({id:crypto.randomUUID(),name:"",kind:categories[0],lat:15,lon:80})}>New synthetic site</button>
    </div>
    {draft && <form className="tools" onSubmit={e => {
      e.preventDefault();
      store.save({...draft,name:draft.name.trim()});
      setSites(store.list()); select(draft.id); search(""); filter(""); edit(null);
    }}>
      <label>Fictional name<input autoComplete="off" required pattern=".*\S.*" maxLength={60} value={draft.name} onChange={e => edit({...draft,name:e.target.value})}/></label>
      <label>Category<select value={draft.kind} onChange={e => edit({...draft,kind:e.target.value})}>{categories.map(k => <option key={k}>{k}</option>)}</select></label>
      {(["lat","lon"] as const).map(key => {
        const limit = key === "lat" ? 85 : 180;
        return <label key={key}>{key === "lat" ? "Latitude" : "Longitude"}
          <input type="number" required min={-limit} max={limit} step="any" value={Number.isFinite(draft[key]) ? draft[key] : ""}
            onChange={e => edit({...draft,[key]:e.target.valueAsNumber})}/></label>;
      })}
      <button className="btn">Save site</button><button type="button" onClick={() => edit(null)}>Cancel</button>
    </form>}
    <div className="portfolio">
      <div>{matches.map(s => <button className="site" key={s.id} aria-pressed={current?.id === s.id} onClick={() => {select(s.id); edit(null);}}>{s.name}<small>{s.kind}</small></button>)}</div>
      {current ? <div><h3>{current.name}</h3><p>{current.kind} · {current.lat}°, {current.lon}°</p>
        <div className="tools"><button onClick={() => edit(current)}>Edit site</button>
          <button onClick={() => {store.remove(current.id); setSites(store.list()); edit(null);}}>Remove site</button></div>
        <SiteMap key={current.id} site={current}/>
      </div> : <p role="status">No sites match this selection.</p>}
    </div>
  </section>;
}
