// Task 0580: the pick page in headless Chromium at 1280 and 390 px – no script errors, no sideways scroll, every picture
// loads, the mock-up answers clicks, the Copy line names every pick. node page_check.js <index.html> [shots folder]
const { chromium } = require('playwright');
const [page, shots] = process.argv.slice(2);
function check(c, what) { if (!c) throw new Error('FAILED: ' + JSON.stringify(what).slice(0, 600)); }
(async () => {
  const errors = [], report = {};
  const br = await chromium.launch();
  for (const w of [1280, 390]) {
    const ctx = await br.newContext({ viewport: { width: w, height: 900 }, permissions: ['clipboard-read', 'clipboard-write'] });
    const pg = await ctx.newPage();
    pg.on('pageerror', e => errors.push(w + ': ' + e));
    pg.on('console', m => { if (m.type() === 'error') errors.push(w + ': ' + m.text()); });
    await pg.goto('file://' + page);
    await pg.waitForLoadState('load');
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w, ['wider than the window', w, sw]);
    const broken = await pg.evaluate(() => [...document.images].filter(i => !i.complete || i.naturalWidth === 0).length);
    check(broken === 0, ['broken pictures', broken]);
    report[w + 'px pictures'] = await pg.evaluate(() => document.images.length);
    // the mock-up: pick rows, press buttons
    await pg.click('[data-pick="path"]');
    check((await pg.innerText('#vtag')).includes('path'), 'path view');
    await pg.click('[data-pt="set2"]');
    check((await pg.innerText('#toast')).includes('Point 2 = the current view'), 'point 2');
    await pg.click('[data-pick="fr"]');
    await pg.click('[data-do="steer"]');
    check((await pg.innerText('#vtag')).includes('Steering'), 'steer');
    await pg.click('[data-lens="85"]');
    check((await pg.innerText('#toast')).includes('85'), 'lens');
    report[w + 'px mock-up'] = 'rows + buttons answer';
    if (shots) await pg.screenshot({ path: shots + '/p580_' + w + '.png' });
    if (shots && w === 1280) await pg.locator('.mock').screenshot({ path: shots + '/p580_mock.png' });
    // the copy line
    await pg.click('input[name="move"][value="lock"]');
    await pg.fill('#note', 'test note');
    await pg.click('#copy');
    const out = await pg.innerText('#out');
    const n = await pg.evaluate(() => document.querySelectorAll('.choice').length);
    for (let i = 1; i <= n; i++) check(out.includes(' ' + i + ' ') || out.includes(' ' + i + ' moves'), ['copy line', i, out]);
    check(out.startsWith('0580 pick: 1 look') && out.includes('4 lock') && out.endsWith('note: test note'), out);
    const clip = await pg.evaluate(() => navigator.clipboard.readText()).catch(() => '(no clipboard)');
    check(clip === out, ['clipboard', clip]);
    report[w + 'px copy'] = out;
    await ctx.close();
  }
  check(errors.length === 0, errors);
  report['script errors'] = 0;
  await br.close();
  console.log(JSON.stringify(report));
})().catch(e => { console.error(String(e)); process.exit(1); });
