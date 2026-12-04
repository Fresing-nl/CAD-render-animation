// Task 0537: how long a guide page takes to open in Chromium, and how far a reader scrolls to each section.
//
//   node tasks/0537/open_time.js <page.html> [runs=5] [anchor-list.json]
//
// Opens the page (file://) in a fresh headless Chromium tab at 1920 x 1080 each run and prints the median of:
// DOMContentLoaded, load, first contentful paint, and the page height in screens. With an anchor list
// (["joints", "poses", ...]) it also prints how many screens down each anchor lies (median and the farthest).
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

(async () => {
  const page_path = path.resolve(process.argv[2]);
  const runs = parseInt(process.argv[3] || "5", 10);
  const anchors = process.argv[4] ? JSON.parse(fs.readFileSync(process.argv[4], "utf8")) : [];
  const browser = await chromium.launch();
  const res = [];
  let offsets = null;
  for (let i = 0; i < runs; i++) {
    const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
    const page = await ctx.newPage();
    const t0 = Date.now();
    await page.goto("file://" + page_path, { waitUntil: "load", timeout: 120000 });
    const wall = Date.now() - t0;
    const m = await page.evaluate(() => {
      const nav = performance.getEntriesByType("navigation")[0];
      const fcp = performance.getEntriesByName("first-contentful-paint")[0];
      return { dcl: nav.domContentLoadedEventEnd, load: nav.loadEventEnd, fcp: fcp ? fcp.startTime : -1,
               screens: document.documentElement.scrollHeight / innerHeight };
    });
    m.wall = wall;
    res.push(m);
    if (!offsets && anchors.length) {
      offsets = await page.evaluate((ids) => ids.map((id) => {
        const el = document.getElementById(id);
        return el ? el.getBoundingClientRect().top / innerHeight : null;
      }), anchors);
    }
    await ctx.close();
  }
  await browser.close();
  const med = (k) => { const v = res.map((r) => r[k]).sort((a, b) => a - b); return v[Math.floor(v.length / 2)]; };
  const out = { file: page_path, mb: +(fs.statSync(page_path).size / 1e6).toFixed(2), runs,
                dcl_ms: Math.round(med("dcl")), load_ms: Math.round(med("load")), fcp_ms: Math.round(med("fcp")),
                wall_ms: Math.round(med("wall")), screens: +med("screens").toFixed(0) };
  if (offsets) {
    const v = offsets.filter((x) => x !== null).sort((a, b) => a - b);
    out.anchors = v.length;
    out.screens_to_section_median = +v[Math.floor(v.length / 2)].toFixed(0);
    out.screens_to_section_max = +v[v.length - 1].toFixed(0);
  }
  console.log(JSON.stringify(out));
})();
