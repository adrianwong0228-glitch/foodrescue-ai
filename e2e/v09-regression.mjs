// v0.9 regression: reset, donor select, compare panel, success feedback, mobile layout
import { chromium } from "playwright";

const BASE = "http://localhost:5180";
const API = "http://127.0.0.1:8000/api";
const log = (...a) => console.log("[test]", ...a);

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();
const errors = [];
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
page.on("pageerror", (e) => errors.push(e.message));

const results = {};

// T1: donor dropdown present and functional
await page.goto(`${BASE}/surplus`);
await page.waitForLoadState("networkidle");
const donorSelect = page.locator("select").first();
results.t1_donor_select = (await donorSelect.locator("option").count()) > 1;

// T2: create with explicit donor shows success message
await page.getByPlaceholder("Title, e.g. Vegetable crates").fill("RC Test Bread");
await donorSelect.selectOption({ index: 1 });
await page.getByRole("button", { name: "Register surplus" }).click();
await page.waitForTimeout(2000);
results.t2_success_msg = await page.getByText(/Registered donation #/).isVisible().catch(() => false);

// T3: Matching compare panel
await page.goto(`${BASE}/matching`);
await page.waitForLoadState("networkidle");
await page.waitForTimeout(600);
await page.getByRole("button", { name: /Greedy vs Solver/ }).click();
await page.waitForTimeout(4000);
results.t3_compare = await page.getByText("objective proven optimal").isVisible().catch(() => false);
results.t3_rows = await page.locator("table tbody tr").count();
// execute the optimiser plan and verify re-validation feedback
await page.getByRole("button", { name: /Execute optimiser plan/ }).click();
await page.waitForTimeout(3000);
results.t3_execute = await page.getByText(/executed \d+ pairs/).isVisible().catch(() => false);

// T4: demo reset from sidebar
await page.getByRole("button", { name: /Reset demo data/ }).click();
// button flips to "Resetting…" then "✅ Reset done" before reload; poll for either
let seen = false;
for (let i = 0; i < 20; i++) {
  if (await page.getByText(/Resetting|Reset done/).count() > 0) { seen = true; break; }
  await page.waitForTimeout(200);
}
results.t4_reset = seen;

// verify reset actually cleaned assignments
const assigns = await (await fetch(`${API}/matching/assignments`)).json();
results.t4_db_clean = assigns.length === 0;

// T5: mobile viewport layout
await page.setViewportSize({ width: 390, height: 844 });
await page.goto(`${BASE}/dashboard`);
await page.waitForLoadState("networkidle");
await page.waitForTimeout(1000);
const overflow = await page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 2");
results.t5_mobile_no_hscroll = !overflow;

// T6: dark mode toggle
await page.setViewportSize({ width: 1280, height: 720 });
await page.getByRole("button", { name: /Dark mode/ }).click();
await page.waitForTimeout(400);
results.t6_dark = await page.evaluate("document.documentElement.classList.contains('dark')");

results.console_errors = errors.length; results._err_details = errors.slice(0,3);
log(JSON.stringify(results, null, 2));
await browser.close();
const pass = results.t1_donor_select && results.t2_success_msg && results.t3_compare && results.t3_execute &&
             results.t4_reset && results.t4_db_clean && results.t5_mobile_no_hscroll &&
             results.t6_dark && errors.length === 0;
process.exit(pass ? 0 : 1);
