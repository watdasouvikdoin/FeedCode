// End-to-end: drives the real UI against a running API (fake LLM) through `npm run preview`.
// Covers sign up, projects, a review, history filters, stats, the 429 path and sign out.
import { mkdir, readFile } from "node:fs/promises";
import { chromium } from "playwright";

const BASE = process.env.BASE ?? "http://localhost:4173";
const out = "screenshots/e2e";
await mkdir(out, { recursive: true });
const fixtures = await readFile("src/lib/fixtures.ts", "utf8");
const code = JSON.parse(fixtures.match(/FIXTURE_CODE = (".*?");\n/s)[1]);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
const step = (name) => console.log("ok", name);
const shot = (name) => page.screenshot({ path: `${out}/${name}.png`, fullPage: true });
const email = `e2e-${Date.now()}@example.com`;

await page.goto(`${BASE}/app/stats`);
await page.waitForURL("**/signin");
step("protected route redirects to sign in");

await page.getByLabel("Email").fill(email);
await page.getByRole("link", { name: "Create an account" }).click();
await page.waitForURL("**/signup");
if ((await page.getByLabel("Email").inputValue()) !== email) throw new Error("email not carried to sign up");
await page.getByLabel("Password").fill("short");
await page.getByRole("button", { name: /Create account/ }).click();
await page.getByText("Use at least 8 characters.").waitFor();
await page.getByLabel("Password").fill("e2e-password-123");
await page.getByRole("button", { name: /Create account/ }).click();
await page.waitForURL("**/app/review");
step("email carried from sign in to sign up; sign up lands on new review");

await page.getByRole("link", { name: "Projects" }).first().click();
await page.getByText("No projects yet.").waitFor();
await page.getByLabel("Project name").fill("payments-service");
await page.getByRole("button", { name: "Create project" }).click();
await page.getByText("payments-service", { exact: true }).waitFor();
await page.getByLabel("Project name").fill("payments-service");
await page.getByRole("button", { name: "Create project" }).click();
await page.getByText("You already have a project called payments-service.").waitFor();
await shot("projects");
step("project created; duplicate name rejected with 409 message");

await page.getByRole("link", { name: "New review" }).first().click();
await page.getByRole("button", { name: /Review code/ }).click();
await page.getByText("Paste some code to review.").waitFor();
await page.getByLabel("Code", { exact: true }).fill(code);
await page.getByLabel("File name").fill("orders.py");
await page.getByLabel("Project").selectOption({ label: "payments-service" });
await page.getByRole("button", { name: /Review code/ }).click();
await page.waitForURL(/\/app\/reviews\/\d+$/);
await page.getByRole("heading", { level: 1 }).waitFor();
const heading = await page.getByRole("heading", { level: 1 }).innerText();
const cards = await page.locator("li.card-in").count();
if (cards < 1) throw new Error("no comment cards rendered");
await page.locator("li.card-in").nth(cards - 1).getByRole("button").click();
await shot("result");
step(`review completed: "${heading.replace(/\n/g, " ")}", ${cards} cards`);

await page.getByRole("link", { name: "History" }).first().click();
await page.getByRole("cell", { name: "orders.py" }).waitFor();
await page.getByLabel("Has severity").selectOption("info");
await page.getByText("Nothing matches these filters.").waitFor();
await page.getByRole("button", { name: "Clear filters" }).click();
await page.getByRole("cell", { name: "orders.py" }).waitFor();
await shot("history");
step("history lists the review; filters and clear work");

await page.getByRole("link", { name: "Stats" }).first().click();
await page.getByText("Issues by severity").waitFor();
await shot("stats");
step("stats render from the API");

// Rate limit is 3 per minute in this run: two more succeed, the next one gets 429.
for (let i = 0; i < 3; i++) {
  await page.getByRole("link", { name: "New review" }).first().click();
  await page.getByLabel("Code", { exact: true }).fill("def add(a, b):\n    return a + b\n");
  await page.getByRole("button", { name: /Review code/ }).click();
  if (i < 2) await page.waitForURL(/\/app\/reviews\/\d+$/);
}
await page.getByText(/Try again in \d+ seconds\./).waitFor();
await shot("rate-limited");
step("429 shows a countdown");

await page.getByRole("link", { name: "Projects" }).first().click();
await page.getByRole("button", { name: "Delete payments-service" }).click();
await page.getByRole("button", { name: "Yes, delete" }).click();
await page.getByText("No projects yet.").waitFor();
step("project deleted after confirm");

await page.getByRole("button", { name: "Sign out" }).click();
await page.goto(`${BASE}/app/history`);
await page.waitForURL("**/signin");
step("sign out clears the session");

await browser.close();
