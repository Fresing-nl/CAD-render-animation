// Task 0597: the pick page's check - no sideways scroll, no script errors, every picture and clip loads, the Copy
// line follows the ticks. Run: node tasks/0597/check_page.js [path to index.html]
const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const file = path.resolve(process.argv[2] || path.join(__dirname, '..', '0597_page', 'index.html'));
  const browser = await chromium.launch();
  let bad = 0;
  for (const [w, h] of [[390, 844], [1280, 900]]) {
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    const errors = [];
    page.on('pageerror', e => errors.push('script: ' + e.message));
    page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
    page.on('requestfailed', r => { if (!/\.mp4$/.test(r.url())) errors.push('failed: ' + r.url()); });  // a clip's load is cut off once its head is read; clips are judged by readyState below
    await page.goto('file://' + file);
    // lazy pictures: scroll through the page so every one is asked for
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    for (let y = 0; y < height; y += h) { await page.evaluate(v => window.scrollTo(0, v), y); await page.waitForTimeout(60); }
    await page.waitForTimeout(500);
    const r = await page.evaluate(async () => {
      const imgs = [...document.querySelectorAll('figure img')];
      await Promise.all(imgs.map(i => i.complete ? 0 : new Promise(f => { i.onload = i.onerror = f; })));
      const vids = [...document.querySelectorAll('video')];
      await Promise.all(vids.map(v => v.readyState >= 1 ? 0 : new Promise(f => {
        v.onloadedmetadata = v.onerror = f; setTimeout(f, 4000); v.load(); })));
      const wide = [...document.querySelectorAll('main *')].filter(e => {
        if (e.closest('.tbl')) return false;
        const b = e.getBoundingClientRect(); return b.right > innerWidth + 1; }).slice(0, 5).map(e => e.tagName + '.' + e.className);
      return {
        sideways: document.documentElement.scrollWidth - innerWidth,
        broken: imgs.filter(i => !i.naturalWidth).map(i => i.getAttribute('src')),
        brokenFull: imgs.filter(i => i.dataset.full).map(i => i.dataset.full),
        videos: vids.length, brokenVideos: vids.filter(v => v.readyState < 1).map(v => v.getAttribute('src')),
        pictures: imgs.length, wide, line: document.getElementById('line').textContent,
        ticks: document.querySelectorAll('.tick input').length, questions: document.querySelectorAll('.q').length,
        stars: [...document.querySelectorAll('.q')].filter(q => q.querySelectorAll('.star').length !== 1).map(q => q.dataset.k),
        search: (document.querySelector('meta[name="claude:search"]') || {}).content || '',
      };
    });
    // the large versions exist too
    const fs = require('fs');
    const missing = r.brokenFull.filter(f => !fs.existsSync(path.join(path.dirname(file), f)));
    // the Copy line follows a tick and a choice
    const box = page.locator('.tick input').first();
    const before = r.line;
    if (await box.count()) { await box.click(); }
    const after = await page.evaluate(() => document.getElementById('line').textContent);
    if (await box.count()) { await box.click(); }
    // a picture opens large and closes with Esc
    let opens = true;
    const first = page.locator('figure img').first();
    if (await first.count()) {
      await first.scrollIntoViewIfNeeded(); await first.click();
      opens = await page.evaluate(() => getComputedStyle(document.getElementById('big')).display === 'block');
      await page.keyboard.press('Escape');
      opens = opens && await page.evaluate(() => getComputedStyle(document.getElementById('big')).display === 'none');
    }
    const problems = [];
    if (r.sideways > 0) problems.push('sideways scroll ' + r.sideways + ' px ' + r.wide.join(' '));
    if (r.broken.length) problems.push('pictures not loaded: ' + r.broken.join(', '));
    if (missing.length) problems.push('large pictures missing: ' + missing.join(', '));
    if (r.brokenVideos.length) problems.push('clips not loaded: ' + r.brokenVideos.join(', '));
    if (errors.length) problems.push(errors.join(' | '));
    if (before === after && r.ticks) problems.push('the Copy line did not change with a tick');
    if (!opens) problems.push('a picture did not open large / close');
    if (r.questions > 8) problems.push(r.questions + ' choices (at most 8)');
    if (r.stars.length) problems.push('choices without exactly one star: ' + r.stars.join(', '));
    if (!r.search) problems.push('no claude:search line');
    console.log(w + ' px: ' + r.pictures + ' pictures, ' + r.videos + ' clips, ' + r.ticks + ' ticks, ' + r.questions +
      ' choices - ' + (problems.length ? 'PROBLEMS: ' + problems.join('; ') : 'OK'));
    console.log('   line: ' + r.line.slice(0, 200));
    bad += problems.length;
    await page.close();
  }
  await browser.close();
  process.exit(bad ? 1 : 0);
})();
