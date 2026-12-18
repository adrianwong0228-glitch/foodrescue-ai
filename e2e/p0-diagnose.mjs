// P0 diagnostic: instrumented end-to-end test with console + network logging.
// Verifies: click fires handler? request sent? response? DB change? UI feedback?
import { chromium } from "playwright";

const BASE = "http://localhost:5180";
const API = "http://127.0.0.1:8000/api";

const log = (...a) => console.log("[test]", ...a);

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage();

const consoleMsgs = [];
page.on("console", (m) => consoleMsgs.push(`[${m.type()}] ${m.text()}`));
page.on("pageerror", (e) => consoleMsgs.push(`[pageerror] ${e.message}`));

const requests = [];
page.on("request", (r) => {
  if (r.url().includes(":8000")) requests.push({ method: r.method(), url: r.url() });
});
const responses = [];
page.on("response", (r) => {
  if (r.url().includes(":8000")) responses.push({ method: r.request().method(), url: r.url(), status: r.status() });
});

async function dbCounts() {
  const d = await (await fetch(`${API}/donations`)).json();
  const a = await (await fetch(`${API}/matching/assignments`)).json();
  return { donations: d.length, assignments: a.length,
           titles: d.filter(x => x.title.includes("P0")).map(x => x.title) };
}

// ---------- TEST 1: Surplus create ----------
log("=== TEST 1: Surplus create ===");
let before = await dbCounts();
log("before:", JSON.stringify(before));

await page.goto(`${BASE}/surplus`);
await page.waitForLoadState("networkidle");
await page.getByPlaceholder("Title, e.g. Vegetable crates").fill("P0 Test Item");
await page.getByRole("button", { name: "Register surplus" }).click();
await page.waitForTimeout(2500);

let after = await dbCounts();
log("after:", JSON.stringify(after));
log("console errors:", consoleMsgs.filter(m => m.startsWith("[error]") || m.startsWith("[pageerror]")));
log("POST requests seen:", requests.filter(r => r.method === "POST"));
log("POST responses seen:", responses.filter(r => r.method === "POST"));
const t1 = after.donations > before.donations;

// ---------- TEST 2: Matching accept ----------
log("\n=== TEST 2: Matching accept ===");
consoleMsgs.length = 0; requests.length = 0; responses.length = 0;
before = await dbCounts();

await page.goto(`${BASE}/matching`);
await page.waitForLoadState("networkidle");
await page.waitForTimeout(800);
// click first open donation card
const card = page.locator("button:has(p)").filter({ hasText: /#1|surplus/i }).first();
await card.click();
await page.waitForTimeout(1500);
await page.getByRole("button", { name: /Accept kg/ }).first().locator("xpath=preceding-sibling::input").fill("1").catch(() => {});
const acceptBtn = page.getByRole("button", { name: /Accept kg/ }).first();
const enabled = await acceptBtn.isEnabled();
log("accept enabled:", enabled);
if (enabled) {
  await acceptBtn.click();
  await page.waitForTimeout(2500);
}
after = await dbCounts();
log("after:", JSON.stringify(after));
log("console errors:", consoleMsgs.filter(m => m.startsWith("[error]") || m.startsWith("[pageerror]")));
log("POST requests:", requests.filter(r => r.method === "POST"));
log("POST responses:", responses.filter(r => r.method === "POST"));
const t2 = after.assignments > before.assignments;

// ---------- TEST 3: What-If simulate ----------
log("\n=== TEST 3: What-If simulate ===");
consoleMsgs.length = 0; requests.length = 0; responses.length = 0;

await page.goto(`${BASE}/whatif`);
await page.waitForLoadState("networkidle");
await page.waitForTimeout(800);
await page.getByRole("spinbutton", { name: "Storage reduction (kg)" }).fill("30");
await page.getByRole("button", { name: "Run simulation" }).click();
await page.waitForTimeout(2500);
const resultVisible = await page.getByText("Rescued — baseline").isVisible().catch(() => false);
log("result panel visible:", resultVisible);
log("console errors:", consoleMsgs.filter(m => m.startsWith("[error]") || m.startsWith("[pageerror]")));
log("POST requests:", requests.filter(r => r.method === "POST"));
log("POST responses:", responses.filter(r => r.method === "POST"));
const t3 = resultVisible;

log("\n=== SUMMARY ===");
log("T1 surplus create:", t1 ? "PASS" : "FAIL");
log("T2 matching accept:", t2 ? "PASS" : "FAIL");
log("T3 whatif simulate:", t3 ? "PASS" : "FAIL");
log("\nALL console messages:");
consoleMsgs.slice(0, 30).forEach(m => console.log("  ", m));

await browser.close();
process.exit(t1 && t2 && t3 ? 0 : 1);
