// Task 0537: type each query of queries.json into route A's search box and report the rank of the expected section.
//   node tasks/0537/search_test.js <route A page> tasks/0537/queries.json [screenshot-dir]
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
(async () => {
  const qs = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
  const shots = process.argv[4];
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1400, height: 900 } });
  await page.goto("file://" + path.resolve(process.argv[2]));
  const t0 = Date.now();
  await page.focus("#fr-q");
  const first = Date.now() - t0;
  const indexMs = await page.evaluate(() => window.FR_INDEX_MS);
  const rows = [];
  for (const [q, want] of qs) {
    await page.fill("#fr-q", q);
    const r = await page.evaluate(() => Array.from(document.querySelectorAll("#fr-res a")).map((a) => a.dataset.id));
    const rank = r.findIndex((id) => want.includes(id)) + 1;
    rows.push({ q, want: want[0], rank, top: r[0] || "-" });
  }
  console.log(JSON.stringify({ first_focus_ms: first, index_build_ms: indexMs, rows }, null, 0));
  if (shots) {
    await page.fill("#fr-q", "turntabel");
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(shots, "a_search_typo.png"), clip: { x: 0, y: 0, width: 1000, height: 760 } });
    await page.fill("#fr-q", "drag chain");
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(shots, "a_search_chain.png"), clip: { x: 0, y: 0, width: 1000, height: 760 } });
    await page.keyboard.press("Escape");
    await page.evaluate(() => { location.hash = "cylinders"; });
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(shots, "a_contents.png"), clip: { x: 0, y: 0, width: 1400, height: 900 } });
  }
  await browser.close();
})();
