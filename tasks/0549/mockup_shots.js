// Task 0549: pictures of the mock-up (2560 px wide = 1280 CSS px at scale 2).  node tasks/0549/mockup_shots.js
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1280, height: 1100 }, deviceScaleFactor: 2 });
  const url = 'file://' + path.resolve(__dirname, '../0549_page/mockup.html');
  const out = n => path.resolve(__dirname, '../0549_page/img', n);
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto(url);
  const app = await p.$('#app');
  await p.click('#fres'); await app.screenshot({ path: out('m1_menu_dark.png') });
  await p.click('#menu div[data-a="set"]'); await app.screenshot({ path: out('m2_look_tab_dark.png') });
  await p.click('.mrow[data-i="1"]'); await app.screenshot({ path: out('m3_look_tab_light.png') });
  await p.click('#new'); await app.screenshot({ path: out('m4_new_from_light.png') });
  await p.$eval('input[data-k="panels"]', e => { e.value = '#727272'; e.dispatchEvent(new Event('input')); });
  await p.$eval('input[data-k="buttons"]', e => { e.value = '#8a8a8a'; e.dispatchEvent(new Event('input')); });
  await app.screenshot({ path: out('m5_own_mode_red_check.png') });
  await p.click('.mrow[data-i="3"]'); await app.screenshot({ path: out('m6_company_mode.png') });
  console.log('errors:', errs.length ? errs : 'none');
  await b.close();
})();
