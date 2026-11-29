// Study 0396 E: N sines in a vertex shader in the web machine's Chromium (software GL – a ratio, NOT a phone).
//   node tasks/0396/web/measure_web.js   -> results/web_sines.json
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage({ viewport: { width: 960, height: 540 } });
  await pg.goto('file://' + path.join(__dirname, 'sines.html'));
  const rows = await pg.evaluate('runAll()');
  await b.close();
  console.log(rows);
  const out = { rows, note: 'Chromium headless with SwiftShader (software GL on the web machine\'s processor): only the ratio ' +
    'between 16, 32 and 64 waves means anything', machine: 'web machine, 4 cores, no graphics card' };
  fs.writeFileSync(path.join(__dirname, '..', 'results', 'web_sines.json'), JSON.stringify(out, null, 1));
})();
