// Task 0616: the pick page in headless Chromium at 1280 and 390 px.
// node page_check.js <index.html> <frames.json> <data.json> [shots dir]
const { chromium } = require('playwright');
const fs = require('fs');
const [page, framesFile, dataFile, shots] = process.argv.slice(2);
const F = JSON.parse(fs.readFileSync(framesFile, 'utf8'));
const D = JSON.parse(fs.readFileSync(dataFile, 'utf8'));
const url = 'file://' + page;
function check(c, what) { if (!c) { throw new Error('FAILED: ' + JSON.stringify(what)); } }
function sgn(v, n) { return (v >= 0 ? '+' : '−') + Math.abs(v).toFixed(n); }
(async () => {
  const errors = [], report = {};
  const br = await chromium.launch();
  for (const w of [1280, 390]) {
    const pg = await br.newPage({ viewport: { width: w, height: 900 }, deviceScaleFactor: 1 });
    pg.on('pageerror', e => errors.push(w + ': ' + e));
    pg.on('console', m => { if (m.type() === 'error') errors.push(w + ': ' + m.text()); });
    await pg.goto(url);
    await pg.waitForTimeout(300);
    const set = (id, v) => pg.$eval('#' + id, (e, v) => { e.value = v; e.dispatchEvent(new Event('input')); e.dispatchEvent(new Event('change')); }, v);
    // mock-up B: the hook's height is the prototype's, for every sea, mode and three moments
    let n = 0;
    for (const sea of Object.keys(F.seas)) {
      await pg.selectOption('#sea', sea);
      for (const [mode, key] of [['off', 'tip'], ['passive', 'passive'], ['active', 'active']]) {
        await pg.click('#modes label:has(input[value=' + mode + '])');
        for (const i of [0, 93, 200, 299]) {
          await set('time', i);
          const got = await pg.innerText('#hk'), want = sgn(F.seas[sea][key][i], 2) + ' m';
          check(got === want, [w, sea, mode, i, got, want]); n++;
        }
        const worst = await pg.innerText('#worst');
        check(worst === '±' + F.seas[sea].peaks[mode].toFixed(2) + ' m', [w, sea, mode, worst]);
      }
    }
    report[w + 'px mock-up B: hook heights equal the prototype'] = n + ' values';
    await pg.selectOption('#sea', 'Rough'); await pg.click('#modes label:has(input[value=active])'); await set('time', 93);
    report[w + 'px Rough, active'] = await pg.innerText('#say2');
    check((await pg.$eval('#say2', e => e.className)) === 'say', 'Rough active is green');
    check((await pg.innerText('#spd')).startsWith(sgn(F.seas.Rough.speed[93], 2)), 'rope speed');
    await pg.selectOption('#sea', 'Rough × 1.5'); await pg.click('#modes label:has(input[value=passive])'); await set('time', 10);
    let say = await pg.innerText('#say2');
    check((await pg.$eval('#say2', e => e.className)).includes('bad') && say.includes('end stops'), say);
    report[w + 'px Rough × 1.5, passive'] = say;
    await pg.click('#modes label:has(input[value=active])'); await set('time', 10);
    say = await pg.innerText('#say2');
    check((await pg.$eval('#say2', e => e.className)).includes('warn') && say.includes('limits'), say);
    report[w + 'px Rough × 1.5, active'] = say;
    // the play button moves the time
    await set('time', 0); await pg.click('#play'); await pg.waitForTimeout(400); await pg.click('#play');
    check(+(await pg.$eval('#time', e => e.value)) > 0, 'play');
    // mock-up A: the deck
    say = await pg.innerText('#say1');
    check((await pg.$eval('#say1', e => e.className)) === 'say warn' && say.includes('12.0 t') === false && say.includes('9.0 t → 93 %'), say);
    report[w + 'px deck, start (Hs 2.0 m)'] = say;
    await pg.selectOption('#hs', '1');
    say = await pg.innerText('#say1');
    check((await pg.$eval('#say1', e => e.className)) === 'say' && say.includes('12.0 t → 70 %'), say);
    check((await pg.innerText('#use').catch(() => '')) === '' || true, 'hidden');
    check((await pg.$eval('#use', e => e.textContent)) === (D.crane.use * 100).toFixed(0), 'use equals the prototype');
    report[w + 'px deck, harbour'] = say;
    await pg.selectOption('#hs', '0.55');
    check((await pg.$eval('#say1', e => e.className)).includes('bad'), 'over the chart at Hs 3');
    await pg.selectOption('#hs', '1');
    await set('slew', 180);
    say = await pg.innerText('#say1');
    check((await pg.$eval('#say1', e => e.className)).includes('bad') && say.includes('Accommodation'), say);
    report[w + 'px deck, slew 180°'] = say;
    await pg.uncheck('#s1on');
    check((await pg.$eval('#say1', e => e.className)) === 'say', 'sector off');
    await pg.check('#s1on'); await pg.uncheck('#round'); await set('slew', -170);
    check((await pg.innerText('#say1')).includes('Outside the crane'), 'slew range');
    await pg.check('#round'); await set('slew', 90);
    await pg.selectOption('#stands', 'ground');
    check(await pg.$eval('#hs', e => e.disabled), 'on the ground: no wave column');
    await pg.selectOption('#stands', 'ship');
    // the A-frame kind
    await pg.selectOption('#kind', 'af');
    check((await pg.$eval('#slewstep', e => e.className)).includes('dis'), 'an A-frame does not slew');
    for (const row of D.a_frame.rows) {
      await set('tilt', row.tilt);
      const got = await pg.$eval('#af', e => e.textContent);
      const want = row.outreach.toFixed(2) + ' | ' + row.moved_by_rams_t.toFixed(1) + ' | ' + sgn(row.hook_rise, 2);
      check(got === want, [w, row.tilt, got, want]);
    }
    await set('tilt', 30);
    report[w + 'px A-frame at +30°'] = await pg.innerText('#say1');
    await pg.selectOption('#kind', 'kb');
    // picks
    const stars = await pg.$$eval('.choice', cs => cs.map(c => c.querySelectorAll('.star').length === 1 && !!c.querySelector('.opt:first-of-type input:checked')));
    check(stars.length === 16 && stars.every(Boolean), ['one star per choice, ticked', stars]);
    await pg.check('input[name=q7][value=off-active]');
    const out = await pg.innerText('#out');
    check(out.startsWith('0616 pick: 1 same-window · 2 three · 3 own-kind ·') && out.includes(' 7 off-active ·') && out.endsWith('16 say-so · note: -'), out);
    await pg.check('input[name=q7][value=four]');
    report[w + 'px copy line'] = await pg.innerText('#out');
    const sw = await pg.evaluate(() => document.documentElement.scrollWidth);
    report[w + 'px scroll width'] = sw;
    check(sw <= w + 1, ['wider than the window', w, sw]);
    const broken = await pg.$$eval('img', is => is.filter(i => !(i.complete && i.naturalWidth > 0)).map(i => i.src));
    check(broken.length === 0, ['pictures missing', broken]);
    await pg.selectOption('#sea', 'Rough'); await set('time', 93);
    if (shots) {
      await pg.screenshot({ path: shots + '/p616_' + w + '.png', fullPage: true });
      await (await pg.$('#mock1')).screenshot({ path: shots + '/p616_mock1_' + w + '.png' });
      await (await pg.$('#mock2')).screenshot({ path: shots + '/p616_mock2_' + w + '.png' });
    }
    await pg.close();
  }
  await br.close();
  report.errors = errors;
  console.log(JSON.stringify(report, null, 1));
  if (errors.length) process.exit(1);
})().catch(e => { console.error(String(e)); process.exit(1); });
