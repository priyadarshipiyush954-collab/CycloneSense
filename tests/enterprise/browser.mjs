import { createRequire } from "node:module";
import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const browser = await chromium.launch({executablePath:process.env.CHROMIUM_BIN});
try {
  const page = await browser.newPage();
  await page.addInitScript({path:createRequire(import.meta.url).resolve("axe-core/axe.min.js")});
  const scan=async label=>{
    const failures=await page.evaluate(async()=> (await globalThis.axe.run({runOnly:{type:"tag",
      values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa","best-practice"]}}))
      .violations.map(v=>[v.id,v.nodes.map(n=>n.target)]));
    console.log(label,JSON.stringify(failures));
    assert.deepEqual(failures,[]);
  };
  await page.route("**/*",r=>["http://127.0.0.1:3000","http://127.0.0.1:8100"].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort());
  const click = name=>page.getByRole("button",{name,exact:true}).click();
  const login = async () => {
    await page.getByLabel("Access token").fill(readFileSync(process.env.TEST_KEY+".token","utf8"));
    await click("Connect");
    await page.getByRole("button",{name:"Add site"}).waitFor();
  };
  await page.route("**/api/active-cyclones",r=>r.abort());
  await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto("http://127.0.0.1:3000/?view=welcome");
  await page.getByText("Synthetic site",{exact:true}).waitFor();
  await scan("landing");
  await page.setViewportSize({width:320,height:700});
  assert.ok(await page.evaluate(()=>globalThis.document.documentElement.scrollWidth<=321));
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  assert.ok(await page.getByRole("link",{name:"Sign in"}).evaluate(el=>el.matches(":focus-visible")));
  await page.keyboard.press("Enter");
  await page.getByLabel("Access token").waitFor();
  await scan("sign in");
  await page.setViewportSize({width:1280,height:800});
  await login();
  const record = page.getByRole("button",{name:"Synthetic restart",exact:true});
  const field = page.getByLabel("Site name");
  if (process.argv[2]==="create") {
    await page.locator("summary").filter({hasText:/^Organization settings and usage$/}).click();
    await page.getByLabel("Organization name").fill("Synthetic pilot");
    await click("Save organization");
    await page.getByText(/organization.profile_and_plan/).first().waitFor();
    await page.locator("summary").filter({hasText:/^Organization settings and usage$/}).click();
    await click("Add site");
    await field.fill("Synthetic restart");
    await click("Save record");
    await record.waitFor();
    await record.click();
    await page.getByRole("combobox",{name:"Storm",exact:true}).selectOption({label:"GAJA · ibtracs"});
    await click("Screen site");
    await page.getByText(/Closest distance/).waitFor();
    await page.getByLabel("Track source").selectOption("replay");
    await click("Screen site");
    await page.getByText(/Dashed replay forecast/).waitFor();
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>globalThis.document.documentElement.scrollWidth<=globalThis.innerWidth+1));
    await page.goto("http://127.0.0.1:3000/?view=reports");
    await page.getByLabel("Access token").fill(readFileSync(process.env.TEST_KEY+".token","utf8"));
    await click("Connect");
    const evidence=page.getByRole("combobox",{name:/Assessment evidence/});
    await page.getByLabel("Rule name").fill("Pilot replay");
    const choice=await evidence.locator("option").filter({hasText:"GAJA · historical"}).first().getAttribute("value");
    await evidence.selectOption(choice);
    await page.getByLabel("Distance filter (km)").fill("2000");
    await click("Create rule");
    await page.getByText(/Pilot replay · historical/).first().waitFor();
    await click("Evaluate due rules");
    await page.locator("summary").filter({hasText:/^open · historical_best_track.*inbox/}).first().click();
    await click("Acknowledge");
    await page.locator("summary").filter({hasText:/^acknowledged · historical_best_track/}).first().waitFor();
    for(const format of ["PDF","CSV"]){
      await click("Generate "+format);
      await page.getByText("Report generated",{exact:true}).waitFor();
      const download=page.waitForEvent("download");
      await page.getByRole("button",{name:"Download "+format,exact:true}).first().click();
      assert.ok((await download).suggestedFilename().endsWith("."+format.toLowerCase()));
    }
    await page.locator("summary").filter({hasText:/^Organization settings and usage$/}).click();
    await click("Refresh settings");
    await page.getByText(/reports · [0-9]+ used/).first().waitFor();
    await scan("organization and keys");
    await click("Create 30-day key");
    const secret=page.getByLabel("One-time secret");
    await secret.waitFor();
    const headers={Authorization:"Bearer "+await secret.inputValue()};
    const api="http://127.0.0.1:8100/api/v1/assets";
    assert.equal((await page.request.get(api,{headers})).status(),200);
    await page.getByRole("button",{name:"Revoke key",exact:true}).first().click();
    await secret.waitFor({state:"detached"});
    await page.getByText(/key.revoke/).first().waitFor();
    assert.equal((await page.request.get(api,{headers})).status(),401);
    console.log("Synthetic organization journey passed");
    await page.goto("http://127.0.0.1:3000/?view=assets#organization");
    await page.reload();
    await login();
    await record.waitFor();
    await page.getByText("First site review").click();
    await page.getByLabel(/I understand that distance/).check();
    await click("Refresh progress");
    await page.getByText(/Review complete/).waitFor();
    await scan("onboarding");
  } else {
    await record.click();
    await page.getByText(/Dashed replay forecast/).waitFor();
    await click("Edit record");
    await field.fill("Synthetic revised");
    await click("Save record");
    await page.getByRole("heading",{name:"Synthetic revised"}).waitFor();
    await click("Archive record");
    await page.getByRole("button",{name:"Synthetic revised"}).waitFor({state:"detached"});
    assert.equal(await page.getByRole("alert").count(),0);
  }
  await page.goto("http://127.0.0.1:3000/?view=status");
  await page.getByText("Database readiness", {exact:true}).waitFor();
  await page.locator(".ingestion summary").filter({hasText:"IBTrACS replay subset"}).click();
  await page.locator(".ingestion dd").filter({hasText:"160"}).first().waitFor();
  await page.goto("http://127.0.0.1:3000/?view=research");
  await page.getByText(/numpy · mean position error/).waitFor();
  await page.goto("http://127.0.0.1:3000/?view=forecast");
  await page.getByText(/numpy · mean position error/).waitFor();
  console.log(process.argv[2],"browser persistence passed");
} finally { await browser.close(); }
