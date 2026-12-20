import { useEffect, useState } from "react";
import { enterprise } from "./enterprise";

export type Account = {org:string;token:string;role:string;name:string};
type Data = {
  used:Record<string,number>; remaining:Record<string,number>; reset:string; plan:string;
  members:{subject:string;member:string;role:string}[];
  invites:{recipient:string;id:string}[];
  keys:{prefix:string;id:string;scopes:string[];expires:string;revoked:boolean;expired:boolean}[];
  audit:{action:string;created_at:string;id:string}[];
};

export function call(account:Account,path:string,method="GET",body?:unknown){
  return enterprise(path,{method,headers:{Authorization:"Bearer "+account.token,"X-Organization":account.org,
    "Content-Type":"application/json"},body:body?JSON.stringify(body):undefined});
}

function Roles(){
  return <><option>viewer</option><option>analyst</option><option>owner</option></>;
}

export function Administration({account}:{account:Account}){
  const [data,set]=useState<Data>();
  const [message,notify]=useState("");
  const [secret,reveal]=useState("");
  useEffect(()=>{
    if(!secret)return;
    const timeout=setTimeout(()=>reveal(""),60000);
    return ()=>clearTimeout(timeout);
  },[secret]);
  const [revision,reload]=useState(0);
  const [busy,wait]=useState(false);
  const {org,role,name,token}=account;
  const owner=role==="owner";
  const path="/organizations/"+org;
  useEffect(()=>{
    let mounted=true;
    const urls=["/usage",...(owner?[path+"/members","/invitations","/api-keys","/audit-logs"]:[])];
    void Promise.all(urls.map(url=>call({org,role,name,token},url))).then(([usage,members,invites,keys,audit])=>{
      if(mounted)set({...usage as Data,members,invites,keys,audit} as Data);
    }).catch(()=>{if(mounted){set(undefined);notify("Settings unavailable. Check membership and retry.");}});
    return ()=>{mounted=false;};
  },[revision,org,role,name,token,owner,path]);
  async function send(url:string,method:string,body?:unknown){
    wait(true);notify("");reveal("");
    try{
      const result=await call(account,url,method,body) as {secret?:string;test_token?:string};
      reveal(result.secret??result.test_token??"");notify("Saved");reload(i=>i+1);
    }catch{notify("Change rejected. Check permissions, limits and final owner protection.");}
    finally{wait(false);}
  }
  return <details onToggle={e=>{if(!e.currentTarget.open)reveal("");}}><summary>Organization settings and usage</summary>
    <fieldset disabled={busy} className="records">
      <p role="status">{message}</p>
      <button onClick={()=>reload(i=>i+1)}>Refresh settings</button>
      {secret && <div className="tools"><label>One-time secret<input readOnly value={secret}/></label>
        <button onClick={()=>void navigator.clipboard.writeText(secret).catch(()=>notify("Select and copy manually."))}>Copy secret</button>
        <button onClick={()=>reveal("")}>Dismiss</button><p>Store privately now. This value cannot be retrieved again.</p></div>}
      {data && <>
        <h3>{data.plan} · demonstration limits</h3>
        <p>Monthly counters reset {data.reset}. Active inventory limits do not reset.</p>
        {Object.entries(data.remaining).map(([k,v])=><p key={k}>{k} · {data.used[k]??0} used · {v} remaining</p>)}
        {owner && <>
          <form className="tools" onSubmit={e=>{e.preventDefault();void send(path,"PATCH",Object.fromEntries(new FormData(e.currentTarget)));}}>
            <label>Organization name<input required name="name" defaultValue={name} maxLength={100}/></label>
            <label>Demo profile<select name="plan" defaultValue={data.plan}><option>Demo</option><option>Pilot</option><option>Enterprise</option></select></label>
            <button>Save organization</button>
          </form>
          <h3>Active members</h3>
          {data.members.map(m=><div className="tools" key={m.member}><label>{m.subject}
            <select value={m.role} onChange={e=>void send(path+"/members/"+m.member,"PATCH",{role:e.target.value})}><Roles/></select></label>
            <button onClick={()=>void send(path+"/members/"+m.member,"DELETE")}>Remove member</button></div>)}
          <form className="tools" onSubmit={e=>{e.preventDefault();void send("/invitations","POST",Object.fromEntries(new FormData(e.currentTarget)));}}>
            <label>Recipient identity subject<input name="subject" required maxLength={255}/></label>
            <label>Invitation role<select name="role"><Roles/></select></label><button>Create test invitation</button>
          </form>
          {data.invites.map(i=><p key={i.id}>{i.recipient} <button onClick={()=>void send("/invitations/"+i.id,"DELETE")}>Cancel invitation</button></p>)}
          <h3>Machine access</h3>
          <form className="tools" onSubmit={e=>{e.preventDefault();void send("/api-keys","POST",{scopes:[new FormData(e.currentTarget).get("scope")]});}}>
            <label>Key scope<select name="scope">{["assets","storms","predictions","assessments","reports"].map(k=><option key={k}>{k}:read</option>)}</select></label>
            <button>Create 30-day key</button>
          </form>
          {data.keys.filter(k=>!k.revoked && !k.expired).map(k=><div className="tools" key={k.id}>
            <span>{k.prefix} · {k.scopes.join(", ")} · expires {k.expires}</span>
            <button onClick={()=>void send("/api-keys/"+k.id+"/rotate","POST")}>Rotate key</button>
            <button onClick={()=>void send("/api-keys/"+k.id,"DELETE")}>Revoke key</button></div>)}
          <h3>Recent audit history</h3>
          {data.audit.map(a=><p key={a.id}>{a.created_at} · {a.action}</p>)}
        </>}
      </>}
    </fieldset>
  </details>;
}
