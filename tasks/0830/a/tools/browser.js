// The persona's web browser for a saved 3D page / video (task 0663, as 0485's browser.js).
//   node browser.js <file.html|url> --out <folder> [--phone] "wait 8" "shot page" "drag 600 400 800 400" "click 100 200" "wheel 600 400 down 3" "key Space" "type text"
// Each call opens the page fresh (like double-clicking the file), does the steps and closes it.
const { chromium } = require('playwright');
const path = require('path');
(async () => {
  const args = process.argv.slice(2);
  let target = args.shift(), out = '/tmp', phone = false; const steps = [];
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--out') out = args[++i]; else if (args[i] === '--phone') phone = true; else steps.push(args[i]);
  }
  const url = /^[a-z]+:\/\//.test(target) ? target : 'file://' + path.resolve(target);
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await browser.newPage(phone ? { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } : { viewport: { width: 1366, height: 768 } });
  const errs = []; page.on('pageerror', e => errs.push(String(e)));
  await page.goto(url, { timeout: 120000 });
  for (const s of steps) {
    const a = s.match(/"[^"]*"|\S+/g).map(x => x.replace(/^"|"$/g, ''));
    const v = a[0];
    if (v === 'wait') await page.waitForTimeout(parseFloat(a[1]) * 1000);
    else if (v === 'click') await page.mouse.click(+a[1], +a[2]);
    else if (v === 'move') await page.mouse.move(+a[1], +a[2], { steps: 3 });
    else if (v === 'drag') { await page.mouse.move(+a[1], +a[2]); await page.mouse.down(); await page.mouse.move(+a[3], +a[4], { steps: 12 }); await page.mouse.up(); }
    else if (v === 'wheel') { await page.mouse.move(+a[1], +a[2]); for (let k = 0; k < (+a[4] || 1); k++) await page.mouse.wheel(0, a[3] === 'up' ? -120 : 120); }
    else if (v === 'key') await page.keyboard.press(a[1]);
    else if (v === 'type') await page.keyboard.type(a[1]);
    else if (v === 'shot') { const p = path.join(out, a[1] + '.png'); await page.screenshot({ path: p }); console.log(p); }
    else console.log('unknown step', v);
  }
  if (errs.length) console.log('page errors:', errs.join(' | ').slice(0, 400));
  await browser.close();
})().catch(e => { console.log('browser error:', String(e).slice(0, 300)); process.exit(1); });
