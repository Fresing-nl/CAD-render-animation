// Task 0536: the mock-up's pictures (2560 px wide + 100 % crops). Run from the repo root: node tasks/0536/shots.js
// Uses the pre-installed Playwright + Chromium; writes tasks/0536_page/img/ (crops with ImageMagick).
const { chromium } = require('playwright');
const path = require('path');
const { execFileSync } = require('child_process');
const ROOT = path.resolve(__dirname, '..');
const PAGE = 'file://' + path.join(ROOT, '0536_page', 'mockup.html');
const OUT = path.join(ROOT, '0536_page', 'img');
const SHOTS = [['01_menu', 'menu'], ['02_imperial', 'imperial'], ['03_settings', 'settings'], ['04_custom', 'custom']];
const CROPS = [['01_menu', 'crop_menu', [440, 40, 1320, 640]], ['02_imperial', 'crop_imperial_panel', [1700, 56, 860, 1000]],
  ['04_custom', 'crop_custom_settings', [40, 124, 1640, 1100]]];
(async () => {
  const b = await chromium.launch();
  const pg = await b.newPage({ viewport: { width: 1280, height: 850 }, deviceScaleFactor: 2 });
  for (const [name, state] of SHOTS) {
    await pg.goto(`${PAGE}?state=${state}`);
    await pg.waitForTimeout(200);
    await pg.screenshot({ path: path.join(OUT, name + '.png') });
  }
  await b.close();
  for (const [src, name, [x, y, w, h]] of CROPS)
    execFileSync('convert', [path.join(OUT, src + '.png'), '-crop', `${w}x${h}+${x}+${y}`, '+repage', path.join(OUT, name + '.png')]);
  console.log('written');
})();
