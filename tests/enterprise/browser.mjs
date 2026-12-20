import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";

const browser = await chromium.launch({executablePath:process.env.CHROMIUM_BIN});
try {
  const page = await browser.newPage();
  await page.route("**/*",r=>["http://127.0.0.1:3000","http://127.0.0.1:8100"].includes(new URL(r.request().url()).origin) ? r.continue() : r.abort());
  const click = name=>page.getByRole("button",{name,exact:true}).click();
  const login = async () => {
    await page.getByLabel("Access token").fill(readFileSync(process.env.TEST_KEY+".token","utf8"));
    await click("Connect");
    await page.getByRole("button",{name:"Add site"}).waitFor();
  };
  await page.route("**/api/active-cyclones",r=>r.abort());
  await page.goto("http://127.0.0.1:3000/?view=assets#organization");
  await login();
  const record = page.getByRole("button",{name:"Synthetic restart",exact:true});
  const field = page.getByLabel("Site name");
  if (process.argv[2]==="create") {
    await page.getByText("Organization settings and usage").click();
    await page.getByLabel("Organization name").fill("Synthetic pilot");
    await click("Save organization");
    await page.getByText(/organization.profile_and_plan/).first().waitFor();
    await page.getByText("Organization settings and usage").click();
    await click("Add site");
    await field.fill("Synthetic restart");
    await click("Save record");
    await record.waitFor();
    await record.click();
    await click("Screen site");
    await page.getByText(/Closest distance/).waitFor();
    await page.getByLabel("Track source").selectOption("replay");
    await click("Screen site");
    await page.getByText(/Dashed replay forecast/).waitFor();
    await page.setViewportSize({width:390,height:844});
    assert.ok(await page.evaluate(()=>globalThis.document.documentElement.scrollWidth<=globalThis.innerWidth+1));
    await page.reload();
    await login();
    await record.waitFor();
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
