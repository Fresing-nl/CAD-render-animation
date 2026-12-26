// Task 0537: today's page picture, and route B's checks: index.html#anchor goes on to the chapter page, the search
// on a chapter page finds a section on another page, Enter opens it.
//   node tasks/0537/shots_b.js <today's user_guide.html> <route B folder> <picture folder>
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const [today, bdir, shots] = process.argv.slice(2).map((p) => path.resolve(p));
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1400, height: 900 } });
  await p.goto("file://" + today); await p.screenshot({ path: path.join(shots, "today.png") });
  await p.goto("file://" + bdir + "/index.html#cylinders"); await p.waitForTimeout(500);
  console.log("redirect:", p.url().split("/").pop());
  await p.fill("#fr-q", "turntable"); await p.waitForTimeout(200);
  console.log("B search first:", await p.evaluate(() => document.querySelector("#fr-res a").getAttribute("href")));
  await p.keyboard.press("Enter"); await p.waitForTimeout(500); console.log("after Enter:", p.url().split("/").pop());
  await p.screenshot({ path: path.join(shots, "b_page.png") });
  await b.close();
})();
