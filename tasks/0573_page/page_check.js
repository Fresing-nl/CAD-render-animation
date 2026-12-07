// Task 0573: the pick page in headless Chromium at 1280 and 390 px. node page_check.js <index.html> <frames.json> [shots dir]
const { chromium } = require('playwright');
const fs = require('fs');
const [page, framesFile, shots] = process.argv.slice(2);
const fr = JSON.parse(fs.readFileSync(framesFile, 'utf8')).frames;
const url = 'file://' + page;
function check(c, what) { if (!c) { throw new Error('FAILED: ' + JSON.stringify(what)); } }
(async () => {
  const errors = [], report = {};
  const br = await chromium.launch();
  for (const w of [1280, 390]) {
    const pg = await br.newPage({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
    pg.on('pageerror', e => errors.push(w + ': ' + e));
    pg.on('console', m => { if (m.type() === 'error') errors.push(w + ': ' + m.text()); });
    await pg.goto(url);
    await pg.waitForTimeout(300);
    // the slider shows the prototype's numbers
    for (const p of [0, 30, 60, 85, 100]) {
      await pg.$eval('#master', (e, v) => { e.value = v; e.dispatchEvent(new Event('input')); }, p);
      const sv0 = await pg.innerText('#sv0'), sv1 = await pg.innerText('#sv1');
      const want0 = fr[p]['Crane 1'].share.toFixed(2), want1 = fr[p]['Crane 2'].share.toFixed(2);
      check(sv0.startsWith(want0) && sv1.startsWith(want1), [w, p, sv0, sv1, want0, want1]);
      report[w + 'px share at ' + p + ' %'] = sv0 + ' | ' + sv1;
    }
    // an event stop jumps there
    await pg.click('text=Handed over to crane 1 85 %');
    check(+(await pg.$eval('#master', e => e.value)) === 85, 'event stop');
    report[w + 'px event stop'] = await pg.innerText('#where');
    // a lower tandem limit turns crane 2 red at the start
    await pg.$eval('#master', e => { e.value = 16; e.dispatchEvent(new Event('input')); });
    await pg.fill('#lim', '50');
    const say = await pg.innerText('#say'), cls = await pg.$eval('#say', e => e.className);
    check(cls.includes('bad') && say.includes('Crane 2'), [say, cls]);
    report[w + 'px limit 50 %'] = say;
    await pg.fill('#lim', '75');
    check((await pg.$eval('#say', e => e.className)) === 'say', 'back to green');
    // the hand-over band warns
    await pg.$eval('#master', e => { e.value = 80; e.dispatchEvent(new Event('input')); });
    check((await pg.$eval('#say', e => e.className)).includes('warn'), 'band warning');
    // picks
    await pg.check('input[name=q3][value=count]');
    const out = await pg.innerText('#out');
    check(out.startsWith('0573 pick: 1 lift-item · 2 load-first · 3 count ·') && out.includes('13 dropdown-and-client · note: -'), out);
    report[w + 'px copy line'] = out;
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w + 1, ['wider than the window', w, sw]);
    await pg.$eval('#master', e => { e.value = 60; e.dispatchEvent(new Event('input')); });
    await pg.check('input[name=q3][value=rope-1deg]');
    if (shots) {
      await pg.screenshot({ path: shots + '/p573_' + w + '.png', fullPage: true });
      const m = await pg.$('.mock'); await m.screenshot({ path: shots + '/p573_mock_' + w + '.png' });
    }
    await pg.close();
  }
  await br.close();
  report.errors = errors;
  console.log(JSON.stringify(report, null, 1));
  if (errors.length) process.exit(1);
})().catch(e => { console.error(String(e)); process.exit(1); });
