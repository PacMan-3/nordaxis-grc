// Run against an isolated local case with NX_TEST_ANALYST and NX_TEST_REVIEWER.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
(async () => {
  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROME_PATH || undefined,
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1440, height: 1000 },
      locale: "en-CA",
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(String(e)));
    page.setDefaultTimeout(7500);
    await page.goto("http://127.0.0.1:8766/");
    const click = (name) =>
      page.getByRole("button", { name, exact: true }).first().click();
    const menu = (name) =>
      page.locator("nav").getByText(name, { exact: true }).click();
    const snap = async (name) => {
      if (!process.env.NX_PREVIEW) return;
      fs.mkdirSync(process.env.NX_PREVIEW, { recursive: true });
      await page.screenshot({
        path: path.join(process.env.NX_PREVIEW, name + ".png"),
        fullPage: true,
      });
    };
    await page.getByText("Risk heatmap").waitFor();
    await snap("overview");
    await page.locator(".heat:enabled").first().click();
    await page.getByText("Clear selection").waitFor();
    await click("Clear selection");
    const login = async (role, code) => {
      await page.locator("header .account").click();
      await page.locator("aside select").selectOption(role);
      await page.locator("input[type=password]").fill(code);
      await click("Sign in");
      await page.locator("aside").waitFor({ state: "hidden" });
    };
    await login("analyst", process.env.NX_TEST_ANALYST);
    await click("Inspect R-001");
    await page
      .locator("aside textarea")
      .fill("Bounded acceptance until the recovery exercise.");
    await click("Propose acceptance");
    await page
      .locator("td")
      .getByText("Pending", { exact: true })
      .first()
      .waitFor();
    await login("reviewer", process.env.NX_TEST_REVIEWER);
    await click("Inspect R-001");
    await page
      .locator("aside textarea")
      .fill("Approved pending quarterly retest.");
    await click("Accept");
    await page
      .locator("td .tag")
      .getByText("Accepted", { exact: true })
      .or(page.locator("td").getByText("Accepted", { exact: true }))
      .first()
      .waitFor();
    await page.reload();
    await page
      .locator("td")
      .getByText("Accepted", { exact: true })
      .first()
      .waitFor();
    await menu("Control testing");
    await click("Inspect IT-01");
    await page.getByText("View follow-up").click();
    await page.getByText("No matching records.").waitFor();
    await click("Close");
    await menu("Loss modelling");
    await click("Run simulation");
    await page.getByText("Selected investments held fixed").waitFor();
    await page.locator('button:has-text("Run simulation")').waitFor();
    await menu("Control library");
    await click("Inspect A.5.1");
    await click("Close");
    await menu("Third parties");
    await click("Inspect V-001");
    await page.getByText("Due diligence").waitFor();
    await click("Close");
    await menu("Policy checks");
    await page.getByText("Policy evidence").waitFor();
    await menu("Continuity");
    await click("Accelerate ledger");
    await page.getByText("Use baseline").waitFor();
    await menu("Activity");
    await page.getByText("Approved pending quarterly retest.").waitFor();
    await menu("Overview");
    await page.setViewportSize({ width: 390, height: 844 });
    await snap("mobile");
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    assert.deepEqual(errors, []);
    console.log("UI smoke passed on desktop and mobile");
  } catch (e) {
    console.error(e);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
