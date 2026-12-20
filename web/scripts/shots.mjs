// Screenshot every /states/<id> page at desktop and mobile widths.
// Usage: node scripts/shots.mjs <phase-name> [state-id ...]
// Expects the app to be served at BASE (default http://localhost:4173, `npm run preview`).
import { mkdir } from "node:fs/promises";
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:4173";
const [phase = "latest", ...only] = process.argv.slice(2);
const WIDTHS = [
  { name: "1440", width: 1440, height: 900 },
  { name: "390", width: 390, height: 844 },
];

const browser = await chromium.launch();
const index = await browser.newPage();
await index.goto(`${BASE}/states`);
const ids = (await index.$$eval('a[href^="/states/"]', (as) => as.map((a) => a.getAttribute("href").split("/").pop())))
  .filter((id) => only.length === 0 || only.includes(id));
await index.close();

const out = `screenshots/${phase}`;
await mkdir(out, { recursive: true });
for (const w of WIDTHS) {
  // Reduced motion so staggered cards are captured in their final position.
  const ctx = await browser.newContext({ viewport: { width: w.width, height: w.height }, reducedMotion: "reduce", deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  for (const id of ids) {
    await page.goto(`${BASE}/states/${id}`, { waitUntil: "networkidle" });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: `${out}/${id}-${w.name}.png`, fullPage: true });
  }
  await ctx.close();
}
await browser.close();
console.log(`${ids.length * WIDTHS.length} screenshots in ${out}/`);
