/**
 * Accessibility check for built sites, with axe-core (WCAG 2.1 A and AA).
 *
 *   node check.mjs <folder-with-built-sites> [--fail-on serious]
 *
 * Every subfolder that contains dist/index.html (Vite) or out/index.html (Next.js)
 * is served locally, scrolled through so reveal animations run, and audited at a
 * phone and a desktop width. Exits 1 if any violation at or above --fail-on
 * (default: serious). Used by CI after scripts/build_exports.py.
 */
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { createRequire } from "node:module";
import puppeteer from "puppeteer";

const require = createRequire(import.meta.url);
const AXE = fs.readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
const LEVELS = ["minor", "moderate", "serious", "critical"];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml", ".json": "application/json",
  ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".txt": "text/plain", ".xml": "application/xml", ".woff2": "font/woff2" };

const args = process.argv.slice(2);
const root = args.find((a) => !a.startsWith("--"));
const failOn = args.includes("--fail-on") ? args[args.indexOf("--fail-on") + 1] : "serious";
if (!root) {
  console.error("usage: node check.mjs <folder> [--fail-on minor|moderate|serious|critical]");
  process.exit(2);
}

function serve(dir) {
  const server = http.createServer((req, res) => {
    const url = decodeURIComponent(new URL(req.url, "http://x").pathname);
    let file = path.join(dir, url);
    if (!file.startsWith(dir)) return res.writeHead(403).end();
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, "index.html");
    if (!fs.existsSync(file)) return res.writeHead(404).end();
    res.writeHead(200, { "Content-Type": TYPES[path.extname(file)] ?? "application/octet-stream" });
    fs.createReadStream(file).pipe(res);
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => resolve(server)));
}

const sites = fs.readdirSync(root, { withFileTypes: true })
  .filter((d) => d.isDirectory())
  .map((d) => ["dist", "out"].map((b) => path.join(root, d.name, b)).find((p) => fs.existsSync(path.join(p, "index.html"))))
  .filter(Boolean);
if (!sites.length) {
  console.error(`no built sites under ${root}`);
  process.exit(2);
}

const browser = await puppeteer.launch({ headless: true, args: ["--no-sandbox"] });
let failed = 0;
for (const site of sites) {
  const server = await serve(path.resolve(site));
  const page = await browser.newPage();
  for (const width of [390, 1280]) {
    await page.setViewport({ width, height: 900 });
    await page.goto(`http://127.0.0.1:${server.address().port}/`, { waitUntil: "networkidle0" });
    await page.evaluate(async () => {
      for (let y = 0; y < document.body.scrollHeight; y += 300) { window.scrollTo(0, y); await new Promise((r) => setTimeout(r, 60)); }
      window.scrollTo(0, 0);
    });
    await new Promise((r) => setTimeout(r, 1200)); // let reveal transitions finish
    await page.evaluate(AXE);
    const { violations } = await page.evaluate(() => window.axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } }));
    const name = `${path.basename(path.dirname(site))} @ ${width}px`;
    if (!violations.length) console.log(`ok    ${name}`);
    for (const v of violations) {
      const bad = LEVELS.indexOf(v.impact) >= LEVELS.indexOf(failOn);
      failed += bad ? 1 : 0;
      console.log(`${bad ? "FAIL" : "warn"}  ${name}: [${v.impact}] ${v.id} (${v.nodes.length}) ${v.help}`);
      for (const n of v.nodes.slice(0, 3)) console.log(`        ${n.target.join(" ")}: ${(n.failureSummary ?? "").split("\n").slice(1).join(" ").slice(0, 160)}`);
    }
  }
  await page.close();
  server.close();
}
await browser.close();
process.exit(failed ? 1 : 0);
