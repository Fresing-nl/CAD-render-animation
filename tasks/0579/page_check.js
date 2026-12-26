// Task 0579: the pick page in headless Chromium (see page_check.py). node page_check.js <index.html> <plans.json> [shots]
const { chromium } = require('playwright');
const fs = require('fs');
const [page, refFile, shots] = process.argv.slice(2);
const plans = JSON.parse(fs.readFileSync(refFile, 'utf8'));
function check(c, what) { if (!c) { throw new Error('FAILED: ' + JSON.stringify(what).slice(0, 600)); } }
(async () => {
  const errors = [], report = {};
  const br = await chromium.launch();
  for (const w of [1280, 390]) {
    const pg = await br.newPage({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
    pg.on('pageerror', e => errors.push(w + ': ' + e));
    pg.on('console', m => { if (m.type() === 'error') errors.push(w + ': ' + m.text()); });
    await pg.goto('file://' + page);
    const bad = await pg.evaluate((plans) => {
      let n = 0, bad = [];
      for (const p of plans) for (let f = 1; f <= 300; f++) {
        const r = frameAt(p, f), q = p.want[f - 1]; n++;
        if (r[0] !== q[0] || r[1] !== q[1]) { bad.push([f, r, q]); if (bad.length > 3) return bad; }
      }
      return [n, bad];
    }, plans);
    check(bad[1].length === 0, bad);
    report[w + 'px: page rule = prototype'] = bad[0] + ' frames of 200 random plans';
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w + 1, ['wider than the window', w, sw]);
    const imgs = await pg.evaluate(() => [...document.images].filter(i => !i.complete || i.naturalWidth === 0).length);
    check(imgs === 0, ['broken pictures', imgs]);
    report[w + 'px pictures'] = await pg.evaluate(() => document.images.length);
    if (shots) await pg.screenshot({ path: shots + '/p579_' + w + '.png', fullPage: false });
    await pg.close();
  }
  const pg = await br.newPage({ viewport: { width: 1280, height: 900 } });
  pg.on('pageerror', e => errors.push('mock: ' + e));
  await pg.goto('file://' + page);
  await pg.waitForFunction(() => document.getElementById('vid').readyState >= 1);
  const at = async (fr) => { await pg.evaluate((fr) => { const s = document.getElementById('t'); s.value = fr; s.dispatchEvent(new Event('input')); }, fr);
    await pg.waitForTimeout(250); return pg.innerText('#state'); };
  report['mock 1.0 s'] = await at(25);
  check(report['mock 1.0 s'].includes('playing') && report['mock 1.0 s'].includes('video at 1.00'), report);
  report['mock 3.0 s'] = await at(75);
  check(report['mock 3.0 s'].includes('paused') && report['mock 3.0 s'].includes('video at 2.00'), report);
  report['mock 6.0 s'] = await at(150);
  check(report['mock 6.0 s'].includes('video at 4.00'), report);
  const vt = await pg.evaluate(() => document.getElementById('vid').currentTime);
  report['mock <video> time at 6 s'] = vt;
  check(Math.abs(vt - 4.02) < 0.05, ['video element time', vt]);
  report['mock 9.0 s'] = await at(225);
  check(report['mock 9.0 s'].includes('standby'), report);
  if (shots) await pg.locator('.mock').screenshot({ path: shots + '/p579_mock.png' });
  const lineTxt = await pg.innerText('#out');
  const n = await pg.evaluate(() => N);
  for (let i = 1; i <= n; i++) check(lineTxt.includes(' ' + i + ' '), ['copy line', i, lineTxt]);
  report['copy line'] = lineTxt;
  check(errors.length === 0, errors);
  report['script errors'] = 0;
  await br.close();
  console.log(JSON.stringify(report));
})().catch(e => { console.error(String(e)); process.exit(1); });
