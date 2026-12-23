import { useState } from "react";
import { call, type Account } from "./Administration";

export function Guide({account}:{account:Account}){
  const [progress,set]=useState<boolean[]>([]);
  const [state,status]=useState("");
  const [read,confirm]=useState(false);
  const owner=account.role==="owner";
  async function refresh(){
    set([]);status("Checking records…");
    try {
      const [assets,assessments,rules,reports,profile]=await Promise.all([
        call(account,"/assets?limit=1"),call(account,"/assessments?limit=1"),
        call(account,"/alert-rules"),call(account,"/reports"),
        owner?call(account,"/audit-logs?action=organization.profile_and_plan&limit=1"):Promise.resolve([])
      ]);
      const sites=(assets as {items:unknown[]}).items;
      if(![sites,assessments,rules,reports,profile].every(Array.isArray))throw Error();
      set([profile,sites,assessments,rules,reports].map(v=>(v as unknown[]).length>0));
      status("Organization records checked.");
    }catch{status("Progress unavailable. Check permissions and retry.");}
  }
  const done=(i:number)=>progress[i]?" ✓ Recorded":"";
  const complete=progress[1]&&progress[2]&&progress[4]&&read&&(!owner||progress[0]);
  return <details className="guide">
    <summary>First site review</summary>
    <p>Connected to {account.name} as {account.role}. Confirm the organization above. Use synthetic data only.</p>
    {account.role==="viewer"&&<p>Ask an analyst or owner to make changes. You have read access only.</p>}
    <ol>
      <li>{owner?"Save the profile under Organization settings and usage.":"Confirm the profile with the owner."}{done(0)}</li>
      <li>In <a href="?view=assets#organization">Saved sites</a>, add a site and save its coordinates.{done(1)}</li>
      <li>Select the site, choose a historical storm or eligible reported track and select Screen site. Review the closest distance and evidence.{done(2)}</li>
      <li>Optional · In <a href="?view=reports">Alerts and Reports</a>, create a distance rule or skip to reporting.{done(3)}</li>
      <li>Generate and download a report from the same workspace.{done(4)}</li>
    </ol>
    <p>Token users must reconnect after switching workspaces. Recheck the organization. Progress reflects shared records at the last refresh.</p>
    <label><input type="checkbox" checked={read} onChange={e=>confirm(e.target.checked)}/> I understand that distance cannot predict damage or safety and replay is experimental.</label>
    <p><button disabled={state==="Checking records…"} onClick={()=>void refresh()}>Refresh progress</button></p>
    <p role="status">{complete?"Review complete · Site, assessment and report recorded. Limitations reviewed for this session.":state}</p>
  </details>;
}
