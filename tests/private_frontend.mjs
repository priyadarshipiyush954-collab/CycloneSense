import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import express from "express";
import { chromium } from "playwright-core";

const root=mkdtempSync(join(tmpdir(),"cyclone-isolation-"));
const out=join(root,"project");
const secret="f".repeat(64);
let browser,server;
try {
  execFileSync(process.execPath,["scripts/private_build.mjs",out],{env:{...process.env,DEMO_ORIGIN_KEY:secret}});
  assert.deepEqual(readdirSync(join(out,"api")),["index.js"]);
  assert.deepEqual(readdirSync(join(out,"dist")).sort(),["assets","coast.json","index.html","release.json"]);
  for(const name of readdirSync(join(out,"dist/assets"))){
    const bytes=readFileSync(join(out,"dist/assets",name));
    assert.ok(!bytes.includes(secret) && !bytes.includes("DEMO_ORIGIN_KEY"));
  }
  const config=JSON.parse(readFileSync(join(out,"vercel.json")));
  assert.equal(config.git.deploymentEnabled,false);
  assert.equal(config.rewrites[0].destination,"/api");
  const app=express();
  app.use((req,res,next)=>{
    for(const h of config.headers[0].headers)res.set(h.key,h.value);
    next();
  });
  app.use("/api",(_,res)=>res.status(503).json({code:"offline"}));
  app.use(express.static(join(out,"dist")));
  server=app.listen(0,"127.0.0.1");
  await new Promise(r=>server.once("listening",r));
  const origin="http://127.0.0.1:"+server.address().port;
  browser=await chromium.launch({executablePath:process.env.CHROMIUM_BIN});
  const page=await browser.newPage();
  page.setDefaultTimeout(8000);
  const blocked=[];
  await page.route("**/*",r=>{
    const url=new URL(r.request().url());
    if(url.origin!==origin || /active-cyclones|cyclone-track|demo-storms|predict\//.test(url.pathname)){
      blocked.push(url.pathname);
      return r.abort();
    }
    return r.continue();
  });
  await page.goto(origin+"/?view=welcome");
  await page.getByRole("link",{name:"Sign in"}).click();
  await page.getByLabel("Access token").waitFor();
  for(const route of ["overview","monitoring","forecast","reports","status"]){
    await page.goto(origin+"/?view="+route);
    await page.locator("h1").waitFor();
    if(route==="overview")await page.getByText(/unknown/i).first().waitFor();
  }
  assert.deepEqual(blocked,[]);
  console.log("Private frontend isolation PASS");
}finally{
  if(browser)await browser.close();
  server?.close();
  rmSync(root,{recursive:true,force:true});
}
