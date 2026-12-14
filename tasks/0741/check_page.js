// Task 0741: open the cell's 3D page in headless Chromium, report console errors and what it holds; pictures.
// usage: node check_page.js <page.html> <out dir> [shots]
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const [page_path, out, shots] = process.argv.slice(2);
  const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 });
  const p = await ctx.newPage();
  const errors = [];
  p.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  p.on('pageerror', e => errors.push(String(e)));
  const t0 = Date.now();
  await p.goto('file://' + path.resolve(page_path) + (shots ? '?soft=0&quality=BEST&auto=0' : ''));
  await p.waitForFunction(() => window.frPage && window.frPage.ready, null, { timeout: 180000 });
  const info = await p.evaluate(() => {
    const f = window.frPage;
    return { open_s: 0, animated: f.animated, duration: f.duration, film: f.film, motions: (f.motions || []).length,
             views: (f.views || []).length, errors: f.errors, warned: f.warned };
  });
  info.open_s = (Date.now() - t0) / 1000;
  const res = { info, errors };
  if (shots) {
    for (const s of JSON.parse(shots)) {
      await p.evaluate(s2 => {
        const f = window.frPage;
        if (s2.film !== undefined && f.setFilm) f.setFilm(!!s2.film);
        if (s2.cam) f.setCamera(s2.cam[0], s2.cam[1]);
        if (s2.view !== undefined) f.goView(s2.view);
        f.setTime(s2.t); f.paused = true;
      }, s);
      await p.waitForTimeout(s.wait || 2500);
      await p.screenshot({ path: path.join(out, s.name) });
      if (s.state) res[s.name] = await p.evaluate(() => ({ cam: window.frPage.cameraState(), film: window.frPage.filmOn() }));
    }
  }
  // the Film: on, played from 10 s for 3 s – the time moves and the Film's camera with it
  res.film = await p.evaluate(() => { const f = window.frPage; f.setTime(10); f.paused = false;
                                      if (f.setFilm) f.setFilm(true); return f.filmState ? f.filmState() : null; });
  await p.waitForTimeout(3000);
  res.film_after = await p.evaluate(() => ({ on: window.frPage.filmOn(), time: window.frPage.time,
                                             state: window.frPage.filmState ? window.frPage.filmState() : null }));
  // play a few seconds: the time must move
  const a = await p.evaluate(() => { const f = window.frPage; f.paused = false; return f.time; });
  await p.waitForTimeout(3000);
  res.played = await p.evaluate(a0 => window.frPage.time - a0, a);
  res.errors = errors;
  console.log(JSON.stringify(res, null, 1));
  await browser.close();
})();
