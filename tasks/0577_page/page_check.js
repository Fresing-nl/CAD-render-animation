// Task 0577: the pick page in headless Chromium at 1280 and 390 px. node page_check.js <index.html> [shots dir]
const { chromium } = require('playwright');
const [page, shots] = process.argv.slice(2);
const url = 'file://' + page;
function check(c, what) { if (!c) { throw new Error('FAILED: ' + JSON.stringify(what)); } }
(async () => {
  const errors = [], report = {};
  const br = await chromium.launch();
  for (const w of [1280, 390]) {
    const ctx = await br.newContext({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
    await ctx.grantPermissions(['clipboard-read', 'clipboard-write']);
    const pg = await ctx.newPage();
    pg.on('pageerror', e => errors.push(w + ': ' + e));
    pg.on('console', m => { if (m.type() === 'error') errors.push(w + ': ' + m.text()); });
    pg.on('requestfailed', r => errors.push(w + ': failed ' + r.url()));
    await pg.goto(url);
    // every picture loads (lazy ones too: scroll each into view)
    const n = await pg.$$eval('.card img', a => a.length);
    for (let i = 0; i < n; i++) { await pg.$$eval('.card img', (a, i) => a[i].scrollIntoView(), i); }
    await pg.waitForFunction(() => [...document.querySelectorAll('.card img')].every(i => i.complete && i.naturalWidth > 0), null, { timeout: 20000 });
    report[w + 'px pictures loaded'] = n;
    const stars = await pg.$$eval('.card', cs => cs.filter(c => c.querySelector('.star')).map(c => c.dataset.id));
    const ticked = await pg.$$eval('.card input[type=checkbox]:checked', bs => bs.map(b => b.closest('.card').dataset.id));
    check(JSON.stringify(stars) === JSON.stringify(ticked), ['stars ticked', stars, ticked]);
    // the Copy line at the start: the stars
    await pg.click('#copy');
    const clip0 = await pg.evaluate(() => navigator.clipboard.readText());
    check(clip0 === '0577 picks: ' + stars.join(', ') + ' · note: -', ['start line', clip0]);
    // untick the first star, tick the last card, a card note and a page note
    const ids = await pg.$$eval('.card', cs => cs.map(c => c.dataset.id));
    const last = ids[ids.length - 1];
    await pg.uncheck(`.card[data-id="${stars[0]}"] input[type=checkbox]`);
    await pg.check(`.card[data-id="${last}"] input[type=checkbox]`);
    await pg.fill(`.card[data-id="${last}"] .cnote`, 'also as a  clip');
    await pg.fill('#note', 'render the stars first');
    await pg.click('#copy');
    const clip = await pg.evaluate(() => navigator.clipboard.readText());
    const want = '0577 picks: ' + ids.filter(i => (stars.includes(i) && i !== stars[0]) || i === last)
      .map(i => i === last ? i + ' (also as a clip)' : i).join(', ') + ' · note: render the stars first';
    check(clip === want, ['copy line', clip, want]);
    check((await pg.innerText('#line')) === clip, 'line shown = copied');
    report[w + 'px copy line'] = clip;
    report[w + 'px time line'] = await pg.innerText('#time');
    // zoom opens and Esc closes
    await pg.click(`.card[data-id="${ids[0]}"] .pic`);
    check(await pg.$eval('#zoom', z => z.classList.contains('open')), 'zoom opens');
    await pg.keyboard.press('Escape');
    check(!(await pg.$eval('#zoom', z => z.classList.contains('open'))), 'Esc closes');
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w + 1, ['wider than the window', w, sw]);
    if (shots) { await pg.screenshot({ path: shots + '/p577_' + w + '.png', fullPage: false }); }
    await ctx.close();
  }
  await br.close();
  report.errors = errors;
  console.log(JSON.stringify(report, null, 1));
  if (errors.length) process.exit(1);
})().catch(e => { console.error(String(e)); process.exit(1); });
