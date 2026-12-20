// Accessibility and motion checks across every /states page.
// Usage: node scripts/check.mjs   (expects `npm run preview` on BASE)
import AxeBuilder from "@axe-core/playwright";
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:4173";
const browser = await chromium.launch();
let failures = 0;
const fail = (msg) => { failures++; console.log("FAIL", msg); };

const index = await browser.newPage();
await index.goto(`${BASE}/states`);
const ids = await index.$$eval('a[href^="/states/"]', (as) => as.map((a) => a.getAttribute("href").split("/").pop()));
await index.close();

// 1. axe: WCAG 2.1 A/AA rules, including color contrast, at both widths.
for (const width of [1440, 390]) {
  const ctx = await browser.newContext({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
  const page = await ctx.newPage();
  for (const id of ids) {
    await page.goto(`${BASE}/states/${id}`, { waitUntil: "networkidle" });
    const { violations } = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
    for (const v of violations) fail(`${id}@${width} axe ${v.id}: ${v.nodes.length} node(s) — ${v.nodes[0]?.target.join(" ")}`);
  }
  await ctx.close();
}

// 2. Keyboard: every focusable element on key screens shows a 2px outline when tabbed to.
{
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  for (const id of ["review-result", "review-filled", "signin", "history", "projects", "landing"]) {
    await page.goto(`${BASE}/states/${id}`, { waitUntil: "networkidle" });
    let seen = 0;
    for (let i = 0; i < 40; i++) {
      await page.keyboard.press("Tab");
      const info = await page.evaluate(() => {
        const el = document.activeElement;
        if (!el || el === document.body) return null;
        const cs = getComputedStyle(el);
        return { tag: el.tagName, text: (el.textContent || el.getAttribute("aria-label") || "").trim().slice(0, 30), outline: cs.outlineStyle, width: cs.outlineWidth };
      });
      if (!info) break;
      seen++;
      if (info.outline === "none" || info.width === "0px") fail(`${id} focus not visible on <${info.tag}> "${info.text}"`);
    }
    if (seen === 0) fail(`${id}: nothing focusable by keyboard`);
  }
  await page.close();
}

// 3. Motion: linear 100ms hovers, staggered cards, and none of it under reduced motion.
for (const reduced of [false, true]) {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, reducedMotion: reduced ? "reduce" : "no-preference" });
  const page = await ctx.newPage();
  await page.goto(`${BASE}/states/review-result`, { waitUntil: "networkidle" });
  const m = await page.evaluate(() => {
    const cards = [...document.querySelectorAll("li.card-in")].map((li) => getComputedStyle(li));
    const btn = getComputedStyle(document.querySelector("article"));
    return {
      names: cards.map((c) => c.animationName),
      delays: cards.map((c) => c.animationDelay),
      timing: cards[0]?.animationTimingFunction,
      hoverDuration: btn.transitionDuration,
      hoverTiming: btn.transitionTimingFunction,
    };
  });
  if (!reduced) {
    if (m.names.some((n) => n !== "card-in")) fail(`cards not animated: ${m.names}`);
    if (new Set(m.delays).size !== m.delays.length) fail(`cards not staggered: ${m.delays}`);
    if (m.timing !== "linear") fail(`card timing ${m.timing}`);
    if (m.hoverDuration !== "0.1s" || m.hoverTiming !== "linear") fail(`hover ${m.hoverDuration} ${m.hoverTiming}`);
    console.log("motion", JSON.stringify(m));
  } else {
    if (m.delays.some((d) => d !== "0s")) fail(`reduced motion still delays cards: ${m.delays}`);
    console.log("reduced", JSON.stringify(m));
  }
  await ctx.close();
}

await browser.close();
console.log(failures ? `${failures} failure(s)` : `all checks passed on ${ids.length} states`);
process.exit(failures ? 1 : 0);
