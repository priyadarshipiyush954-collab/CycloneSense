import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { chromium } from "playwright-core";
import { dashboardFixture } from "./dashboardFixture.mjs";

const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_BIN });
const { server, select } = await dashboardFixture();
const origin = "http://127.0.0.1:" + server.address().port;
const errors = [];
try {
  const page = await browser.newPage({ reducedMotion:"reduce" });
  page.on("pageerror", e => errors.push(e.message));
  page.setDefaultTimeout(6500);
  await page.addInitScript({path:createRequire(import.meta.url).resolve("axe-core/axe.min.js")});
  await page.route("**/*", r => r.request().url().startsWith(origin + "/") ? r.continue() : r.abort());
  const button = name => page.getByRole("button",{name,exact:true});
  const text = value => page.getByText(value,{exact:true}).first().waitFor();
  for (const route of ["overview","monitoring","storm","assets","forecast","history","research","reports","status"]) {
    select(route === "history" ? "unavailable" : "healthy");
    await page.goto(origin + "/?view=" + route);
    const heading = await page.locator("h1").innerText();
    await page.reload();
    assert.equal(await page.locator("h1").innerText(),heading);
    await page.locator('[data-view="' + route + '"]').waitFor();
    assert.equal(await page.title(), heading + " · CycloneSense");
    if (route === "overview") assert.equal(await page.getByText("System capabilities").count(),0);
    if (route === "history") {
      await page.getByLabel("Historical replay start").waitFor();
      const start = await page.getByLabel("Historical replay start").inputValue();
      await button("Play replay").click();
      await page.waitForFunction(v => globalThis.document.querySelector(".tj-demo-when select").value !== v,start);
      if (await button("Pause replay").isVisible()) await button("Pause replay").click();
    }
    if (route === "forecast") {
      await text("Experimental sequence model");
      const path = "**/api/predict/trajectory";
      await page.route(path, async r => {
        const result = await r.fetch();
        const json = await result.json();
        json.summary.peak_wind_kt = null;
        await r.fulfill({json});
      });
      await page.reload();
      await page.getByText(/No forecast for Fixture Storm/).waitFor();
      assert.equal(await page.locator(".tj-metrics").count(),0);
      await page.unroute(path);
      await page.reload();
      await text("Experimental sequence model");
    }
    if (route === "storm") await text("Reported track");
    if (route === "status") {
      await page.route("**/api/capabilities", r => r.fulfill({json:{capabilities:[
        {id:"image_wind_regression",state:"ready",available:true,artifactVerified:false}
      ]}}));
      await page.reload();
      await text("Monitoring readiness");
      const wind = page.locator(".model-row").filter({hasText:"Model A"});
      await wind.getByText("Unknown",{exact:true}).waitFor();
      assert.doesNotMatch(await wind.innerText(), /Available/);
    }
    if (route === "research") await text("Model A weights are missing.");
    if (route === "monitoring") {
      const input = page.getByLabel("Filter storms");
      await input.fill("absent");
      await text("No matching reports.");
      await input.clear();
      select("unavailable");
      await button("Refresh feed").click();
      await text("Current count unknown");
      select("healthy");
      await button("Refresh feed").click();
      await text("1 active");
    }
    if (route === "assets") {
      await button("New synthetic site").click();
      await page.getByLabel("Fictional name").fill("Test jetty");
      await button("Save site").click();
      await text("Test jetty");
      await button("Edit site").click();
      await page.getByLabel("Fictional name").fill("Test yard");
      await button("Save site").click();
      await page.getByLabel("Search sites").fill("Test yard");
      await page.getByLabel("Filter category").selectOption("Port");
      await text("Test yard");
      await button("Remove site").click();
      await text("No sites match this selection.");
      await page.getByLabel("Search sites").clear();
    }
    if (route === "reports") {
      await button("Download synthetic bulletin").click();
      await text("Verified synthetic export unavailable on this runtime.");
      await page.route("**/export/bulletin?*", r => r.fulfill({body:"SYNTHETIC EXAMPLE | CycloneSense demo-bulletin | synthetic_example"}));
      const file = page.waitForEvent("download");
      await button("Download synthetic bulletin").click();
      assert.equal((await file).suggestedFilename(),"synthetic-example.txt");
    }
    for (const width of [1440,320]) {
      await page.setViewportSize({width,height:850});
      await page.evaluate(() => globalThis.document.fonts.ready.then(() => true));
      const findings = await page.evaluate(async () => {
        const result = await globalThis.axe.run({runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa","best-practice"]}});
        return result.violations.map(v => [v.id,v.nodes.map(n => n.target)]);
      });
      const actual = await page.evaluate(() => globalThis.document.documentElement.scrollWidth);
      if (actual !== width || findings.length) errors.push({route,width,actual,findings});
      console.log(route,width,actual,JSON.stringify(findings));
      if (width === 1440) {
        await button("Collapse navigation").click();
        assert.equal(await button("Expand navigation").getAttribute("aria-expanded"),"false");
        await button("Expand navigation").click();
      }
    }
  }
  await page.getByLabel("Choose workspace").selectOption("assets");
  await text("Synthetic portfolio");
  assert.deepEqual(errors,[]);
} finally {
  server.close();
  await browser.close();
}
