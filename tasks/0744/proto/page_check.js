// Task 0744: the pick page in headless Chromium at 1280 and 390 px. node page_check.js <index.html> <data.json> [shots dir]
const { chromium } = require('playwright');
const fs = require('fs');
const [page, dataFile, shots] = process.argv.slice(2);
const D = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const http = require('http');
const server = http.createServer((q, r) => { r.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); r.end(fs.readFileSync(page)); });
let url = '';
function check(c, what) { if (!c) { throw new Error('FAILED: ' + JSON.stringify(what)); } }
const near = (a, b, tol) => Math.abs(a - b) <= tol;
(async () => {
  const errors = [], report = {};
  await new Promise(r => server.listen(0, '127.0.0.1', r));
  url = 'http://127.0.0.1:' + server.address().port + '/';
  const br = await chromium.launch();
  for (const w of [1280, 390]) {
    const ctx = await br.newContext({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: url.slice(0, -1) });
    const pg = await ctx.newPage();
    pg.on('pageerror', e => errors.push(w + ': ' + e));
    pg.on('console', m => { if (m.type() === 'error') errors.push(w + ': ' + m.text()); });
    await pg.goto(url);
    await pg.waitForTimeout(300);
    // the hand sums: two cranes
    for (const k of ['1', '2', '2b']) {
      const h = D.hand[k];
      const r = await pg.evaluate(o => window.sketch.set({ h1: o[0], h2: o[1] }), h.hooks);
      check(near(r.statics.holds[0].F, h.crane[0], 0.01) && near(r.statics.holds[1].F, h.crane[1], 0.01) &&
            near(Math.abs(r.cut.V), h.cut.shear_t, 0.01) && near(Math.abs(r.cut.Mb), h.cut.bending_tm, 0.02), [w, k, r]);
      report[w + 'px two cranes ' + h.hooks.join(' / ')] = (await pg.innerText('#r1')) + ' | ' + (await pg.innerText('#r2')) + ' | ' + (await pg.innerText('#fl'));
    }
    check((await pg.innerText('#say')).includes("readings alone don't prove it"), 'equal readings warning');
    // crane + frame
    await pg.evaluate(() => window.sketch.mode('frame'));
    for (const F of ['60', '50', '40']) {
      const h = D.hand['3'][F];
      const r = await pg.evaluate(f => window.sketch.set({ pull: f }), +F);
      check(near(r.statics.holds[1].F, h.feet[0], 0.01) && near(r.statics.holds[2].F, h.feet[1], 0.01) &&
            near(Math.abs(r.cut.V), h.cut.shear_t, 0.01) && near(Math.abs(r.cut.Mb), h.cut.bending_tm, 0.02), [w, F, r]);
      report[w + 'px frame ' + F + ' t'] = (await pg.innerText('#r2')) + ' | ' + (await pg.innerText('#fl'));
    }
    const tip = await pg.evaluate(() => window.sketch.set({ pull: 35 }));
    check(near(tip.statics.holds[0].F, 40, 0.01) && (await pg.$eval('#say', e => e.className)).includes('bad'), ['tips', tip]);
    report[w + 'px frame 35 t'] = await pg.innerText('#say');
    // the page's own release simulation against the prototype's
    if (w === 1280) {
      let r = await pg.evaluate(() => { window.sketch.set({ pull: 50, h1: 2 }); return window.sketch.release().peak; });
      check(near(r['crane 1'], D.release.frame50.sim_peak, 0.01 * D.release.frame50.sim_peak), ['frame50', r]);
      report['release frame 50 t: page / prototype'] = r['crane 1'].toFixed(2) + ' / ' + D.release.frame50.sim_peak;
      await pg.evaluate(() => window.sketch.mode('two'));
      r = await pg.evaluate(() => { window.sketch.set({ h1: 1, h2: 8 }); return window.sketch.release().peak; });
      const want = D.release['case2_zeta0.02'].sim_peak;
      check(near(r['crane 1'], want[0], 0.01 * want[0]) && near(r['crane 2'], want[1], 0.01 * want[1]), ['case2', r, want]);
      report['release hooks 1 / 8: page / prototype (first 2 s)'] = r['crane 1'].toFixed(2) + ', ' + r['crane 2'].toFixed(2) + ' / ' + want.join(', ');
    } else await pg.evaluate(() => window.sketch.mode('two'));
    // drag crane 1's hook with the mouse: the readings follow
    await pg.evaluate(() => window.sketch.set({ h1: 1, h2: 8 }));
    await pg.locator('#sk').scrollIntoViewIfNeeded();
    const before = await pg.innerText('#r1');
    const hk = await pg.locator('.hook[data-h="h1"] rect').boundingBox();
    const svgBox = await pg.locator('#svg').boundingBox();
    await pg.mouse.move(hk.x + hk.width / 2, hk.y + hk.height / 2);
    await pg.mouse.down();
    await pg.mouse.move(hk.x + hk.width / 2 + svgBox.width / 780 * 60, hk.y + hk.height / 2, { steps: 6 });
    await pg.mouse.up();
    const after = await pg.innerText('#r1');
    check(near(parseFloat(after), 60, 0.3) && after !== before, ['drag', before, after]);
    report[w + 'px drag crane 1 by 1 m'] = before + ' -> ' + after + ' · ' + (await pg.innerText('#say'));
    // the button plays the release
    await pg.evaluate(() => window.sketch.set({ h1: 1, h2: 8 }));
    await pg.click('#go');
    await pg.waitForTimeout(1500);
    const clock = await pg.innerText('#clock');
    check(clock.includes('last bolt out'), ['play', clock]);
    report[w + 'px playing'] = clock + ' · ' + (await pg.innerText('#r1'));
    if (shots) await pg.locator('#sk').screenshot({ path: shots + '/p744_sketch_' + w + '.png' });
    await pg.click('#back');
    // picks and the Copy line
    const def = await pg.innerText('#line');
    check(def === '0744 pick: 1 a · 2 b · 3 b · 4 a · 5 a · 6 a · 7 a ·', def);
    await pg.check('input[name=c4][value=b]');
    const out = await pg.innerText('#line');
    check(out === '0744 pick: 1 a · 2 b · 3 b · 4 b · 5 a · 6 a · 7 a ·', out);
    await pg.click('#copy');
    await pg.waitForTimeout(200);
    const said = await pg.innerText('#copied');
    let clip = '';
    try { clip = await pg.evaluate(() => navigator.clipboard.readText()); } catch (e) { clip = 'unreadable: ' + e; }
    check(said.startsWith('Copied') && clip === out, ['copy', said, clip]);
    report[w + 'px copy line'] = clip;
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w + 1, ['wider than the window', w, sw]);
    const stars = await pg.$$eval('.star', e => e.length);
    check(stars === 7, ['stars', stars]);
    if (shots) await pg.screenshot({ path: shots + '/p744_' + w + '.png', fullPage: true });
    await ctx.close();
  }
  await br.close();
  server.close();
  report.errors = errors;
  console.log(JSON.stringify(report, null, 1));
  if (errors.length) process.exit(1);
})().catch(e => { console.error(String(e)); process.exit(1); });
