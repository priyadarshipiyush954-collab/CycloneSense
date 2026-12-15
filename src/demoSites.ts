export const categories = ["Port", "Warehouse", "Industrial facility", "Logistics terminal", "Coastal infrastructure"];
export interface Site { id: string; name: string; kind: string; lat: number; lon: number }
export interface SiteStore {
  list(): Site[];
  save(site: Site): void;
  remove(id: string): void;
}

// Per-page lifetime by design. No network or browser storage of user entries.
export function demoSites(): SiteStore {
  let sites: Site[] = [
    {id:"east", name:"Lotus Quay", kind:"Port", lat:17.7, lon:83.3},
    {id:"west", name:"Indigo Yard", kind:"Logistics terminal", lat:19, lon:72.9},
    {id:"south", name:"Monsoon Depot", kind:"Warehouse", lat:13.1, lon:80.3},
  ];
  return {
    list: () => [...sites],
    save(site) { sites = [site, ...sites.filter(s => s.id !== site.id)]; },
    remove(id) { sites = sites.filter(s => s.id !== id); },
  };
}
