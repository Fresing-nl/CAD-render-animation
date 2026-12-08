// Task 0572: the pick page in headless Chromium (see page_check.py). node page_check.js <index.html> <ref.json> [shots dir]
const { chromium } = require('playwright');
const fs = require('fs');
const [page, refFile, shots] = process.argv.slice(2);
const ref = JSON.parse(fs.readFileSync(refFile, 'utf8'));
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
    const worst = +(await pg.$eval('#selfcheck', e => e.dataset.worst));
    check(worst < 1e-9, ['strip numbers', worst]);
    for (const name of Object.keys(ref)) for (const p of Object.keys(ref[name])) {
      const js = await pg.evaluate(([n, q]) => values(n, q), [name, +p]), py = ref[name][p];
      check(Object.keys(js).length === Object.keys(py).length && Object.keys(py).every(k => Math.abs(js[k] - py[k]) < 1e-12),
            [name, p, js, py]);
    }
    report[w + 'px: page = prototype'] = 'Set up for work, Rig up, Up wait down at 21 positions each';
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w + 1, ['wider than the window', w, sw]);
    if (shots) await pg.screenshot({ path: shots + '/p572_' + w + '.png', fullPage: true });
    await pg.close();
  }
  const pg = await br.newPage({ viewport: { width: 1280, height: 900 } });
  pg.on('pageerror', e => errors.push('buttons: ' + e));
  await pg.goto(url);
  await pg.selectOption('#addsel', 'Rig up');
  await pg.click('#b_add');
  report['Add “Rig up” into “Set up for work”'] = await pg.innerText('#msg');
  check(report['Add “Rig up” into “Set up for work”'].includes('already runs'), report);
  await pg.click('#b_seq');
  const bars = await pg.evaluate(() => LIB['Set up for work'].rows.map(r => [r.start, r.end]));
  check(JSON.stringify(bars) === JSON.stringify([[0, 40], [40, 73.3], [73.3, 100]]), bars);
  report['One after another, own pace'] = bars;
  report['seconds at its own pace'] = await pg.evaluate(() => LIB['Set up for work'].seconds);
  await pg.click('#b_stops');
  report['stops'] = await pg.evaluate(() => LIB['Set up for work'].stops.map(s => s.name + ' ' + s.at));
  await pg.evaluate(() => setPos('Set up for work', 60));
  const st = await pg.evaluate(() => [pos['Boom up'], movedBy('Boom up')]);
  check(Math.abs(st[0] - 100 * 20 / 33.3) < 1e-6 && st[1] === 'moved by Set up for work', st);
  report['children follow'] = 'Boom up at ' + st[0].toFixed(1) + ' %, “' + st[1] + '”';
  const box = await pg.locator('.barx').first().boundingBox(), strip = await pg.locator('#strip_ed').boundingBox();
  await pg.mouse.move(box.x + box.width - 3, box.y + box.height / 2);
  await pg.mouse.down();
  await pg.mouse.move(box.x + box.width - 3 - strip.width * 0.10, box.y + box.height / 2, { steps: 5 });
  await pg.mouse.up();
  const end = await pg.evaluate(() => LIB['Set up for work'].rows[0].end);
  check(Math.abs(end - 30) <= 1, ['drag', end]);
  report['mouse drag of the first bar\'s end by −10 %'] = end;
  if (shots) { await pg.evaluate(() => { setPos('Set up for work', 62); sel = 0; drawStrip(); }); await pg.locator('.mock').screenshot({ path: shots + '/p572_mock.png' }); }
  await pg.selectOption('#edsel', 'Up, wait, down');
  await pg.evaluate(() => { LIB['Up, wait, down'].rows[1].start = 30; LIB['Up, wait, down'].rows[1].end = 70; drawStrip(); });
  report['overlap warning'] = await pg.innerText('#warn');
  check(report['overlap warning'].includes('both move Boom luff') && report['overlap warning'].includes('jumps at 30'), report);
  await pg.selectOption('#edsel', 'Set up for work');
  await pg.click('#b_back');
  const back = await pg.evaluate(() => [values('Set up for work – back', 20), values('Set up for work', 80)]);
  check(Object.keys(back[1]).every(k => Math.abs(back[0][k] - back[1][k]) < 1e-9), back);
  report['Make the way back: back at 20 % = forward at 80 %'] = true;
  report['message after Make the way back'] = await pg.innerText('#msg');
  await br.close();
  check(errors.length === 0, errors);
  report['script errors'] = 0;
  console.log(JSON.stringify(report, null, 1));
})().catch(e => { console.error(String(e)); process.exit(1); });
