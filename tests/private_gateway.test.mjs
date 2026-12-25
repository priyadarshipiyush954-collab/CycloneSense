import {test} from "node:test";
import assert from "node:assert/strict";
import {forward} from "../server/privateGateway.mjs";
const env={PUBLIC_ORIGIN:"https://private.invalid",ENTERPRISE_ORIGIN:"https://api.invalid",
  COGNITO_DOMAIN:"https://fixture.auth.ap-south-1.amazoncognito.com",OIDC_CLIENT_ID:"fixture",
  DEMO_ORIGIN_KEY:"1".repeat(64)};
function call(path,send,init={},cfg=env){
  return forward(new Request(env.PUBLIC_ORIGIN+"/api/v1/"+path,init),cfg,send);
}
test("allowlist, size and origin checks precede forwarding",async()=>{
  let calls=0;
  const send=()=>{calls++;throw Error();};
  for(const path of ["//other.invalid","%2f%2fevil","jobs/../invalid","predictions/trajectory","auth/login/extra"])
    assert.equal((await call(path,send)).status,404);
  assert.equal((await call("assets",send,{headers:{origin:"https://other.invalid"}})).status,403);
  assert.equal((await call("assets",send,{method:"POST",body:"x".repeat(65537)})).status,413);
  assert.equal((await call("assets",send,{}, {...env,ENTERPRISE_ORIGIN:"http://localhost"})).status,503);
  assert.equal(calls,0);
});
test("pinned destination and cookie separation",async()=>{
  const result=await call("assets?q=https://other.invalid",async(url,opt)=>{
    assert.equal(url.origin,env.ENTERPRISE_ORIGIN);
    assert.equal(opt.redirect,"manual");
    assert.equal(opt.headers.get("cookie"),"__Host-cyclone=fixture");
    assert.equal(opt.headers.get("x-demo-origin"),env.DEMO_ORIGIN_KEY);
    for(const k of ["forwarded","x-forwarded-host","x-vercel-protection-bypass"])assert.ok(!opt.headers.has(k));
    assert.equal(opt.headers.get("authorization"),"Bearer fixture");
    assert.equal(opt.headers.get("x-csrf"),"token");
    return new Response("[]",{headers:{"x-demo-origin":"hidden","cache-control":"public"}});
  },{headers:{"x-demo-origin":"forged",cookie:"private=secret; __Host-cyclone=fixture",forwarded:"fake",
    "x-forwarded-host":"other.invalid","x-vercel-protection-bypass":"fake",authorization:"Bearer fixture","x-csrf":"token"}});
  assert.equal(result.status,200);
  assert.ok(!result.headers.has("x-demo-origin"));
  assert.match(result.headers.get("cache-control"),/no-store/);
});
test("preserve two session cookies and only expected redirects",async()=>{
  const move=location=>async()=>new Response(null,{status:303,headers:[["location",location],
    ["set-cookie","__Host-flow=; HttpOnly; Path=/; Secure; Max-Age=0"],
    ["set-cookie","__Host-cyclone=fixture; HttpOnly; Path=/; Secure"]]});
  const ok=await call("auth/callback",move("/?view=assets&session=1#organization"));
  assert.equal(ok.headers.getSetCookie().length,2);
  const login=env.COGNITO_DOMAIN+"/oauth2/authorize?client_id=fixture&redirect_uri="+env.PUBLIC_ORIGIN+"/api/v1/auth/callback";
  assert.equal((await call("auth/login",move(login))).status,303);
  for(const dest of ["https://other.invalid",login+"&redirect_uri=https://bad.invalid",login.replace("private","other")])
    assert.equal((await call("auth/login",move(dest))).status,502);
  assert.equal((await call("auth/signout",move(env.COGNITO_DOMAIN+"/logout?client_id=fixture&logout_uri="+encodeURIComponent(env.PUBLIC_ORIGIN+"/?view=welcome")))).status,303);
});
