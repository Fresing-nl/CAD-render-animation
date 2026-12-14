// Task 0678: open exported 3D pages in headless Chromium (software graphics – SwiftShader, NOT the owner's PC) and
// measure: open time (to the page's own "ready"), the level the page picks by itself, frames a second while it turns
// at each quality level, JS heap and the browser's whole memory (RSS of all its processes).
//   node tasks/0678/measure_page.js [--shot out.png] [--queries default|all] page.html ...   -> one JSON line per run
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
const W = 1600, H = 900;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function rssOf(tag) {
  let tot = 0;
  for (const pid of fs.readdirSync('/proc')) {
    if (!/^\d+$/.test(pid)) continue;
    try {
      const cmd = fs.readFileSync(`/proc/${pid}/cmdline`).toString();
      if (!(cmd.includes(tag) || (/chrom|headless_shell/.test(cmd) && !cmd.includes('node')))) continue;  // only one browser runs at a time
      const m = /VmRSS:\s+(\d+)/.exec(fs.readFileSync(`/proc/${pid}/status`, 'utf8'));
      if (m) tot += +m[1] * 1024;
    } catch (e) { /* gone */ }
  }
  return tot;
}

async function one(file, query, shot, size) {
  const ud = fs.mkdtempSync(path.join(os.tmpdir(), 'fr0678-'));
  const ctx = await chromium.launchPersistentContext(ud, { headless: true, viewport: size || { width: W, height: H },
    args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const pg = ctx.pages()[0] || await ctx.newPage();
  const errors = [];
  pg.on('pageerror', (e) => errors.push(String(e.message).slice(0, 200)));
  const out = { page: file, query, bytes: fs.statSync(file).size };
  const t0 = Date.now();
  await pg.goto('file://' + path.resolve(file) + query, { waitUntil: 'commit', timeout: 600000 });
  let s = '';
  while (Date.now() - t0 < 600000) {
    s = await pg.evaluate(() => document.documentElement.dataset.frState || '');
    if (s.startsWith('ready') || s.startsWith('error') || s === 'no-webgl') break;
    await sleep(100);
  }
  out.open_s = +((Date.now() - t0) / 1000).toFixed(2);
  out.state = s;
  const player = JSON.parse(await pg.evaluate(() => document.documentElement.dataset.frPlayer || '{}') || '{}');
  Object.assign(out, { gpu: player.gpu, warned: player.warned, level: player.level, lead: player.lead,
                       items: player.items, duration: player.duration });
  if (s.startsWith('ready')) {
    await pg.evaluate(() => window.frPage.setTurn && window.frPage.setTurn(true));
    await sleep(9000);                                       // the turn starts 8 s after the last input
    const f0 = await pg.evaluate(() => window.frPage.frames); const t1 = Date.now();
    await sleep(6000);
    const f1 = await pg.evaluate(() => window.frPage.frames);
    out.fps = +((f1 - f0) / ((Date.now() - t1) / 1000)).toFixed(1);
    out.turning = await pg.evaluate(() => window.frPage.turning);
    out.level_after = await pg.evaluate(() => window.frPage.level);
    out.draw = await pg.evaluate(() => window.frPage.drawInfo ? window.frPage.drawInfo() : null);
    const cdp = await ctx.newCDPSession(pg);
    await cdp.send('Performance.enable');
    const m = Object.fromEntries((await cdp.send('Performance.getMetrics')).metrics.map((x) => [x.name, x.value]));
    out.js_heap_mb = +(m.JSHeapUsedSize / 1e6).toFixed(1);
    out.rss_mb = Math.round(rssOf(ud) / 1e6);
    if (shot) { await pg.evaluate(() => window.frPage.setTurn(false)); await sleep(500); await pg.screenshot({ path: shot }); }
  }
  out.errors = errors;
  await ctx.close();
  return out;
}

(async () => {
  const args = process.argv.slice(2);
  let shot = '', qs = 'all', size = null;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--shot') { shot = args[i + 1]; args.splice(i, 2); i--; }
    else if (args[i] === '--queries') { qs = args[i + 1]; args.splice(i, 2); i--; }
    else if (args[i] === '--size') { const [w, h] = args[i + 1].split('x').map(Number); size = { width: w, height: h }; args.splice(i, 2); i--; }
  }
  const queries = qs === 'default' ? [''] : ['', '?soft=0&auto=0&quality=PHONE', '?soft=0&auto=0&quality=BEST'];
  for (const f of args) for (const q of queries) console.log(JSON.stringify(await one(f, q, q === '' ? shot : '', size)));
})();
