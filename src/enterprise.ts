import { categories, type Site } from "./demoSites";

const local = ["127.0.0.1","localhost"].includes(location.hostname);
const base = local ? "http://127.0.0.1:8100/api/v1" : "/api/v1";
export async function enterprise(path: string, init: RequestInit = {}) {
  const response = await fetch(base+path, {
    ...init, credentials:"omit", cache:"no-store", redirect:"error",
    signal:AbortSignal.timeout(8000),
  });
  if (!response.ok) throw new Error(String(response.status));
  return response.status === 204 ? null : await response.json() as unknown;
}

export type Saved = Site & {org_id:string;version:number;created_at:string;updated_at:string};
const uuid = /^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;
function asset(value: unknown, org: string): Saved {
  const row = value as Saved;
  if (!row || typeof row.id !== "string" || !uuid.test(row.id) || row.org_id !== org ||
    !Number.isSafeInteger(row.version) || row.version < 1 || typeof row.name !== "string" ||
    !row.name.trim() || !categories.includes(row.kind) || !Number.isFinite(row.lat) ||
    !Number.isFinite(row.lon) || Math.abs(row.lat)>90 || Math.abs(row.lon)>180 ||
    !Number.isFinite(Date.parse(row.created_at)) || !Number.isFinite(Date.parse(row.updated_at)))
    throw new Error("invalid");
  return row;
}

export async function identify(token: string) {
  const data = await enterprise("/organizations",{headers:{Authorization:"Bearer "+token}});
  if (!Array.isArray(data) || !data.length || !data.every(o => typeof o?.id==="string" &&
    uuid.test(o.id) && typeof o.name==="string" && ["owner","analyst","viewer"].includes(o.role)))
    throw new Error("invalid");
  return data as {id:string;name:string;role:string}[];
}

export function portfolio(token:string, org:string) {
  const headers = {Authorization:"Bearer "+token,"X-Organization":org};
  return {
    async list(q:string,kind:string,offset:number) {
      const params = new URLSearchParams({q,limit:"20",offset:String(offset)});
      if (kind) params.set("kind",kind);
      const data = await enterprise("/assets?"+params,{headers}) as {items:unknown[];more:boolean};
      if (!Array.isArray(data?.items) || typeof data.more!=="boolean") throw new Error("invalid");
      return {items:data.items.map(row=>asset(row,org)),more:data.more};
    },
    async write(site:Site, version?:number, remove=false) {
      const {name,kind,lat,lon} = site;
      const value = await enterprise("/assets"+(version ? "/"+site.id : ""), {
        method:remove ? "DELETE" : version ? "PATCH" : "POST",
        headers:{...headers,"Content-Type":"application/json",...(version ? {"If-Match":'"'+version+'"'} : {})},
        body:remove ? undefined : JSON.stringify({name,kind,lat,lon}),
      });
      if (!remove) asset(value,org);
    },
  };
}
