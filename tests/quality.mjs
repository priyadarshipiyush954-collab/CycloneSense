import { chromium } from "playwright-core";
import { createRequire } from "node:module";
import assert from "node:assert/strict";
import { dashboardFixture } from "./dashboardFixture.mjs";

const mode = process.argv[2];
assert(process.env.CHROMIUM_BIN, "Set CHROMIUM_BIN to an installed Chrome or Edge");
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_BIN });
console.log(browser.version());
const { server, select } = await dashboardFixture();
const origin = "http://127.0.0.1:" + server.address().port;
const axe = createRequire(import.meta.url).resolve("axe-core/axe.min.js");
const button = (page, name) => page.getByRole("button", { name, exact: true });
const focused = async locator => assert(await locator.evaluate(el => el === el.ownerDocument.activeElement));
async function components(page, scenario) {
  assert(await button(page, "Estimate wind").isDisabled());
  if (scenario === "healthy") {
    await button(page, "Fly to storm").click();
    await page.getByRole("button", { name: /Reported: Fixture Storm/ }).last().click();
    await page.getByText(/Experimental waypoints with uncalibrated/).first().waitFor();
    const search = page.getByLabel("Search a city, sea or storm");
    await search.fill("zz-invalid-city");
    await search.press("Enter");
    await page.getByText("No match", { exact: true }).waitFor();
  } else if (scenario === "unavailable") {
    await page.getByText("Current count unknown", { exact: true }).waitFor();
    assert.doesNotMatch(await page.locator("body").innerText(), /\b0 active\b/);
    // Exercise the real polling interval without a reload or ten minutes of wall time.
    for (const [state, message] of [
      ["confirmed-empty", "0 active storms in"],
      ["failed-after-zero", "Refresh failed."],
      ["healthy", "1 active storms in"],
    ]) {
      select(state);
      await page.clock.fastForward(600_001);
      await page.getByText(message).first().waitFor();
      if (state === "failed-after-zero") {
        assert.doesNotMatch(await page.locator("body").innerText(), /\b0 active\b/);
        await page.getByText("Current count unknown", { exact: true }).waitFor();
      }
    }
  } else if (scenario === "replay") {
    await page.getByRole("combobox", { name: "Historical replay start" }).waitFor();
    assert.match(await page.locator("body").innerText(), /Motion extrapolation/);
  } else if (scenario === "missing") {
    let requests = 0;
    page.on("request", r => { if (r.url().endsWith("/predict/wind")) requests++; });
    const upload = page.getByLabel(/Choose a satellite image/);
    await upload.setInputFiles({ name: "invalid.txt", mimeType: "text/plain", buffer: Buffer.from("test") });
    await page.getByRole("alert").filter({hasText:"Choose an image file"}).waitFor();
    await upload.setInputFiles({ name: "sample.png", mimeType: "image/png", buffer: Buffer.from("fixture") });
    assert(await button(page, "Estimate wind").isDisabled());
    await page.getByRole("spinbutton", { name: /Central pressure/ }).press("Enter");
    assert.equal(requests, 0);
  } else {
    if (scenario === "long-name") {
      await page.getByRole("button", {name:/Reported: CycloneCyclone/}).last().waitFor();
    } else assert.match(await page.locator("body").innerText(), /Partial GDACS coverage/);
    await button(page, "2x").click();
    assert.equal(await button(page, "2x").getAttribute("aria-pressed"), "true");
  }
}

async function keyboard(page, scenario) {
  const key = value => page.keyboard.press(value);
  const skip = page.getByRole("link", {name:"Skip to the map"});
  await key("Tab");
  await focused(skip);
  await key("Tab");
  await key("Tab");
  await focused(page.viewportSize().width <= 820 ? page.getByLabel("Choose workspace") :
    page.getByRole("link", {name:"Overview", exact:true}));
  await key("Shift+Tab");
  await key("Shift+Tab");
  await focused(skip);
  await key("Enter");
  await key("Tab");
  const map = page.getByRole("application");
  await focused(map);
  assert(await map.evaluate(el => el.matches(":focus-visible")));
  for (let i=0; i<15 && await map.evaluate(el => el.contains(el.ownerDocument.activeElement)); i++) await key("Tab");
  const summary = page.getByText("Layers", {exact:true});
  await focused(summary);
  if (!await summary.evaluate(el => el.parentElement.open)) await key("Enter");
  await key("Tab");
  await key("ArrowDown");
  await focused(page.getByRole("radio", {checked:true}));
  const layers = await page.locator("details.layers").boundingBox();
  const live = !["unavailable", "replay"].includes(scenario);
  const storm = live ? await page.locator(".storm").boundingBox() : null;
  if (storm) assert(layers.y + layers.height <= storm.y + 1, "layers cover storm details");
  const zoom = page.getByRole("button", {name:"Zoom in"});
  assert(await zoom.isVisible());
  await key("Escape");
  await focused(summary);
  const zoomBox = await zoom.boundingBox();
  const legend = live ? await page.locator(".tj-legend").boundingBox() : null;
  if (legend) assert(legend.y + legend.height <= zoomBox.y || legend.y >= zoomBox.y + zoomBox.height, "legend covers zoom");
  const play = button(page, "Play");
  await play.focus();
  await key("Space");
  await button(page, "Pause").waitFor();
  await key("Enter");
  await play.waitFor();
  const city = page.getByRole("combobox", {name:"City",exact:true});
  const before = await city.inputValue();
  await city.focus();
  await key("ArrowDown");
  if (await city.inputValue() === before) await key("ArrowUp");
  assert.notEqual(await city.inputValue(), before);
  await page.getByRole("spinbutton", {name:/Central pressure/}).focus();
  await key("Shift+Tab");
  await focused(page.getByLabel(/Choose a satellite image/));
  assert(await page.locator(".wind-file").evaluate(el => globalThis.getComputedStyle(el).outlineStyle !== "none"));
}
let failures = 0;
assert(["axe","components","keyboard","bad-button","bad-assertion"].includes(mode));
try {
  for (const [scenario, width, height] of [["healthy",1440,900],["unavailable",390,844],["replay",320,568],["missing",768,1024],["partial",1024,768],["long-name",320,568]]) {
    select(scenario);
    const page = await browser.newPage({ viewport: { width, height }, hasTouch: width <= 768, reducedMotion: "reduce" });
    page.setDefaultTimeout(7000);
    await page.route("**/*", route => route.request().url().startsWith(origin + "/") ? route.continue() : route.abort());
    if (mode === "axe" || mode === "bad-button") await page.addInitScript({ path: axe });
    if (mode === "components" && scenario === "unavailable") await page.clock.install({ time: Date.now() - 1_200_000 });
    await page.goto(origin);
    if (mode === "bad-assertion") assert.equal(await page.getByRole("main").count(), 2, "component-control");
    await page.getByText("Model A weights are missing.", { exact: true }).waitFor();
    if (scenario === "replay" && mode !== "keyboard") {
      await page.getByRole("group", {name:"Forecast subject"}).getByRole("button").nth(1).click();
      await page.getByText("Experimental replay against historical best track").waitFor();
    }
    if (scenario === "healthy") await page.getByText("Experimental sequence model", { exact: true }).first().waitFor();
    await page.evaluate(() => globalThis.document.fonts.ready.then(() => true));
    assert(await page.getByRole("heading", {name:"Storm alerts"}).isVisible());
    assert(await page.getByRole("application").evaluate(el => el.clientHeight > 0 && el.clientWidth > 0));
    assert.match(await page.locator("main").innerText(), /No official advisory feed is integrated/);
    console.log(scenario, width, await page.evaluate(() => globalThis.document.documentElement.scrollWidth));
    assert.equal(await page.evaluate(() => globalThis.document.documentElement.scrollWidth), width, "page overflow");
    if (mode === "components" || mode === "keyboard") {
      if (mode === "components") await components(page, scenario);
      else {
        await keyboard(page, scenario);
        if (scenario === "replay") {
          const subject = page.getByRole("group", {name:"Forecast subject"}).getByRole("button").nth(1);
          await subject.press("Enter");
          await page.getByText("Experimental replay against historical best track").waitFor();
          assert.equal(await subject.getAttribute("aria-pressed"), "true");
          await page.getByRole("region", {name:"Replay comparison"}).press("ArrowRight");
        }
      }
      console.log(mode, scenario, "PASS");
      await page.close();
      continue;
    }
    if (mode === "bad-button") await page.setContent("<html lang='en'><title>Control</title><main><button></button></main></html>");
    const result = await page.evaluate(async () => {
      const report = await globalThis.axe.run({runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa","best-practice"]}});
      return { passes:report.passes.length, review:report.incomplete.map(r => r.id), violations:report.violations.map(v=>[v.id,v.impact,v.nodes.map(n=>[n.target.join(),n.failureSummary])]) };
    });
    console.log(JSON.stringify(result));
    if (mode === "bad-button") assert(!result.violations.some(v => v[0] === "button-name"), "axe-button-name");
    failures += result.violations.length;
    await page.close();
  }
  assert.equal(failures, 0, mode);
} finally {
  server.close();
  await browser.close();
}
