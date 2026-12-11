// Task 0646: the pick page checked headless at 1280 and 390 px – no sideways scroll, every picture loads, the Copy
// line changes with a radio and a tick, a picture opens large. Screenshots of the top into the folder given.
//   node tasks/0646/check_page.js <shots dir>
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const out = process.argv[2] || '.';
  const url = 'file://' + path.resolve(__dirname, '..', '0646_page', 'index.html');
  const browser = await chromium.launch();
  let bad = 0;
  for (const w of [1280, 390]) {
    const page = await browser.newPage({ viewport: { width: w, height: 900 } });
    const errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto(url);
    // load every lazy picture
    await page.evaluate(async () => {
      for (const i of document.querySelectorAll('img')) i.loading = 'eager';
      await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; })));
    });
    const r = await page.evaluate(() => ({
      over: document.documentElement.scrollWidth - window.innerWidth,
      broken: [...document.images].filter(i => i.src && !i.src.endsWith('/') && i.naturalWidth === 0 && !i.closest('#big')).map(i => i.getAttribute('src')),
      videos: document.querySelectorAll('video').length,
      radios: document.querySelectorAll('.q').length,
      ticks: document.querySelectorAll('.tick').length,
      line: document.getElementById('line').textContent,
      bg: getComputedStyle(document.body).backgroundColor,
    }));
    const before = r.line;
    await page.locator('.q[data-k="light"] input[value="cycles"]').check();
    await page.locator('.tick input[value="W2"]').uncheck();
    const after = await page.evaluate(() => document.getElementById('line').textContent);
    await page.locator('figure img').first().click();
    const bigShown = await page.evaluate(() => getComputedStyle(document.getElementById('big')).display === 'block');
    await page.keyboard.press('Escape');
    await page.screenshot({ path: path.join(out, `page_${w}.png`) });
    const ok = r.over <= 0 && r.broken.length === 0 && errors.length === 0 && after !== before &&
      after.includes('light cycles') && !after.includes('W2') && bigShown && before.startsWith('0646 pick:');
    if (!ok) bad++;
    console.log(JSON.stringify({ width: w, ok, overflow_px: r.over, broken: r.broken, errors, videos: r.videos,
      questions: r.radios, ticks: r.ticks, background: r.bg, line_before: before, line_after: after, big: bigShown }));
    await page.close();
  }
  await browser.close();
  process.exit(bad ? 1 : 0);
})();
