import { useEffect, useRef, useState } from "react";
import L from "leaflet";
import { type Site } from "./demoSites";

export function SiteMap({site,saved=false}: {site: Site;saved?:boolean}) {
  const ref = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const map = L.map(ref.current!, {scrollWheelZoom:false, maxZoom:9}).setView([site.lat,site.lon],5);
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(ref.current!);
    const ctl = new AbortController();
    fetch("/coast.json", {signal:ctl.signal}).then(r => r.json()).then(g => {
      if (!ctl.signal.aborted) L.geoJSON(g,{interactive:false,style:{color:"#386577",weight:2}}).addTo(map);
    }).catch(() => { if (!ctl.signal.aborted) setFailed(true); });
    L.circleMarker([site.lat,site.lon],{radius:8,color:"#fff",fillColor:"#004897",fillOpacity:1})
      .bindTooltip(saved ? "Saved site" : "Synthetic site", {permanent:true}).addTo(map);
    return () => { ctl.abort(); observer.disconnect(); map.remove(); };
  }, [site,saved]);
  return <>
    <div className="site-map" role="region" aria-label="Site location map" ref={ref}/>
    <small>{failed ? "Coastline unavailable" : "Natural Earth coastline"} · Location only. No physical risk assessment.</small>
  </>;
}
