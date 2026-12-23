// Included only by the isolated demo packager. Never import from client code.
const id = "[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}";
const paths = {
  GET: ["health","ready","release","metrics","approvals","capabilities","sources","feed-health",
    "auth/(login|callback|session|signout)","me","organizations","organizations/@(/members)?",
    "assets","assets/@(/assessments)?","storms","storms/@(/observations|/forecasts|/nearby-assets)?",
    "predictions","models","models/@(/evaluations)?","assessments","assessments/@","hazard-layers",
    "alert-rules","alert-rules/@","alerts","alerts/@","notification-channels","jobs","jobs/@",
    "scheduler/status","reports","reports/@(/download)?","entitlements","usage","api-keys","audit-logs","invitations"],
  POST: ["auth/logout","assets","assessments","alert-rules","evaluate","alerts/@/(acknowledge|resolve)",
    "reports","api-keys","api-keys/@/rotate"],
  PATCH: ["organizations/@","organizations/@/members/@","assets/@","alert-rules/@"],
  DELETE: ["organizations/@/members/@","assets/@","api-keys/@","invitations/@"]
};
const allow = new Map(Object.entries(paths).map(([method,items]) =>
  [method,new RegExp("^/api/v1/("+items.join("|").replaceAll("@",id)+")$")]));
const deny = status=>new Response(null,{status,headers:{"Cache-Control":"private, no-store"}});
const session = /^__Host-(flow|cyclone)=[A-Za-z0-9_-]+$/;
function redirect(path,location,env){
  if(path==="/api/v1/auth/callback")return location==="/?view=assets&session=1#organization";
  const url=new URL(location);
  if(url.origin!==env.COGNITO_DOMAIN||url.username||url.password||url.hash)return false;
  const param=url.searchParams;
  if(param.getAll("client_id").length!==1||param.get("client_id")!==env.OIDC_CLIENT_ID)return false;
  if(path==="/api/v1/auth/login")return url.pathname==="/oauth2/authorize" &&
    param.getAll("redirect_uri").length===1 && param.get("redirect_uri")===env.PUBLIC_ORIGIN+"/api/v1/auth/callback";
  return path==="/api/v1/auth/signout" && url.pathname==="/logout" &&
    param.getAll("logout_uri").length===1 && param.get("logout_uri")===env.PUBLIC_ORIGIN+"/?view=welcome";
}

export async function forward(req,env,send){
  try{
    const url=new URL(req.url);
    const path=url.pathname;
    if(!allow.get(req.method)?.test(path))return deny(404);
    if(!/^https:\/\/[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}$/.test(env.ENTERPRISE_ORIGIN)
       || !/^https:\/\/[a-z0-9-]+\.auth\.ap-south-1\.amazoncognito\.com$/.test(env.COGNITO_DOMAIN)
       || !env.OIDC_CLIENT_ID || !/^[a-f0-9]{64}$/.test(env.DEMO_ORIGIN_KEY))return deny(503);
    if(url.origin!==env.PUBLIC_ORIGIN || url.protocol!=="https:" ||
      (req.headers.has("origin") && req.headers.get("origin")!==env.PUBLIC_ORIGIN))return deny(403);
    const headers=new Headers({"x-demo-origin":env.DEMO_ORIGIN_KEY});
    for(const key of ["authorization","x-organization","x-csrf","if-match","content-type"]){
      if(req.headers.has(key))headers.set(key,req.headers.get(key));
    }
    const cookies=(req.headers.get("cookie")||"").split(/;\s*/).filter(c=>session.test(c));
    if(cookies.length)headers.set("cookie",cookies.join("; "));
    let body;
    if(req.body){
      const chunks=[];
      let size=0;
      for await(const chunk of req.body){
        size+=chunk.length;
        if(size>65536)return deny(413);
        chunks.push(chunk);
      }
      body=Buffer.concat(chunks);
    }
    const target=new URL(env.ENTERPRISE_ORIGIN);
    target.pathname=path;
    target.search=url.search;
    const res=await send(target,{method:req.method,headers,body,redirect:"manual",cache:"no-store",
      signal:AbortSignal.timeout(12000)});
    const output=new Headers({"Cache-Control":"private, no-store","X-Content-Type-Options":"nosniff"});
    if(res.status>=300 && res.status<400){
      const location=res.headers.get("location");
      if(res.status!==303 || !location || !redirect(path,location,env))return deny(502);
      output.set("location",location);
    }
    for(const key of ["content-type","content-disposition","retry-after","x-request-id","etag"]){
      if(res.headers.has(key))output.set(key,res.headers.get(key));
    }
    for(const cookie of res.headers.getSetCookie()){
      if(!/^__Host-(flow|cyclone)=/.test(cookie)||!/(^|;) *Secure(;|$)/i.test(cookie)||
        !/(^|;) *HttpOnly(;|$)/i.test(cookie)||/;\s*domain=/i.test(cookie))return deny(502);
      output.append("set-cookie",cookie);
    }
    return new Response(res.body,{status:res.status,headers:output});
  }catch{return deny(502);}
}

export default {fetch(req){return forward(req,process.env,fetch);}};
