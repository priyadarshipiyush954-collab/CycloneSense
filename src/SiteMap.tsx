import { useEffect, useRef, useState } from "react";
import type { Assessment } from "./Screening";
import L from "leaflet";
import { type Site } from "./demoSites";

export function SiteMap({site,saved=false,assessment}: {site: Site;saved?:boolean;assessment?:Assessment}) {
  const ref = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const center=assessment?.evidence.site??site;
    const map = L.map(ref.current!, {scrollWheelZoom:false, maxZoom:9}).setView([center.lat,center.lon],5);
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(ref.current!);
    const ctl = new AbortController();
    fetch("/coast.json", {signal:ctl.signal}).then(r => r.json()).then(g => {
      if (!ctl.signal.aborted) L.geoJSON(g,{interactive:false,style:{color:"#386577",weight:2}}).addTo(map);
    }).catch(() => { if (!ctl.signal.aborted) setFailed(true); });
    L.circleMarker([center.lat,center.lon],{radius:8,color:"#fff",fillColor:"#004897",fillOpacity:1})
      .bindTooltip(saved ? "Saved site" : "Synthetic site", {permanent:true}).addTo(map);
    if(assessment){
      const {points,gaps,sample,segment_end}=assessment.evidence;
      const radius=L.circle([center.lat,center.lon],{radius:assessment.radius_km*1000,color:"#415163",fill:false,weight:1}).addTo(map);
      const track=L.layerGroup().addTo(map);
      const bounds=L.latLngBounds([center.lat,center.lon],[center.lat,center.lon]);
      let previous:L.LatLng|undefined;
      for(const [i,p] of points.entries()){
        if(gaps.includes(i))previous=undefined;
        const origin:number=previous?.lng??center.lon;
        const point=L.latLng(p.lat,p.lon+360*Math.round((origin-p.lon)/360));
        bounds.extend(point);
        if(previous)L.polyline([previous,point],{color:i===segment_end?"#a43c00":"#005465",
          weight:i===segment_end?5:3,dashArray:assessment.kind==="prediction"?"7 5":undefined}).addTo(track);
        L.circleMarker(point,{radius:i===sample?6:2,color:i===sample?"#a43c00":"#005465"}).addTo(track);
        previous=point;
      }
      L.control.layers({},{"Track":track,"Distance filter":radius},{collapsed:false}).addTo(map);
      map.fitBounds(bounds,{padding:[28,28],maxZoom:7});
    }
    return () => { ctl.abort(); observer.disconnect(); map.remove(); };
  }, [site,saved,assessment]);
  return <>
    <div className="site-map" role="region" aria-label="Site location map" ref={ref}/>
    <small>{failed ? "Coastline unavailable" : "Natural Earth coastline"} · Location only. No physical risk assessment.</small>
  </>;
}
