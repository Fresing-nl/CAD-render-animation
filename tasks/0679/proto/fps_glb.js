// Task 0679: a glTF file in a WebGL engine (three.js inside the app's bundled model-viewer 4.4.0), in headless Chromium
// with SwiftShader = SOFTWARE graphics on the 4-core web machine (not a graphics card): load time, frames a second while
// it turns, draw calls and triangles a picture.
//   node fps_glb.js <file.glb> [shot.png]      → one JSON line
const { chromium } = require('playwright');
const fs = require('fs'), os = require('os'), path = require('path');
const REPO = path.resolve(__dirname, '..', '..', '..');
const MV = path.join(REPO, 'fresing_render', 'web', 'model-viewer-umd.min.js');

(async () => {
  const glb = path.resolve(process.argv[2]);
  const shot = process.argv[3];
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'fr0679-'));
  fs.copyFileSync(glb, path.join(dir, 'model.glb'));
  fs.copyFileSync(MV, path.join(dir, 'mv.js'));
  fs.writeFileSync(path.join(dir, 'index.html'), `<!doctype html><html><body style="margin:0">
<script src="mv.js"></script>
<model-viewer id="v" src="model.glb" camera-controls auto-rotate rotation-per-second="30deg" interaction-prompt="none"
 style="width:1280px;height:720px" shadow-intensity="0"></model-viewer>
<script>
const v = document.getElementById('v'); const t0 = performance.now();
v.addEventListener('load', () => { window.frLoad = (performance.now() - t0) / 1000; });
v.addEventListener('error', (e) => { window.frErr = String(e.detail && e.detail.type); });
</script></body></html>`);
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist',
    '--allow-file-access-from-files'] });
  const pg = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const t0 = Date.now();
  await pg.goto('file://' + path.join(dir, 'index.html'));
  await pg.waitForFunction(() => window.frLoad || window.frErr, null, { timeout: 600000 });
  const load = await pg.evaluate(() => window.frLoad || window.frErr);
  const wall = (Date.now() - t0) / 1000;
  const fps = await pg.evaluate(() => new Promise((res) => {
    let n = 0; const t = performance.now();
    function f() { n++; if (performance.now() - t < 8000) requestAnimationFrame(f); else res(n / ((performance.now() - t) / 1000)); }
    requestAnimationFrame(f);
  }));
  // draw calls and triangles of one picture: three's renderer is inside model-viewer; read it through its symbols
  const info = await pg.evaluate(() => {
    const v = document.getElementById('v');
    for (const s of Object.getOwnPropertySymbols(v)) {
      const r = v[s] && v[s].threeRenderer;
      if (r && r.info) return { calls: r.info.render.calls, triangles: r.info.render.triangles };
    }
    return null;
  });
  if (shot) await pg.screenshot({ path: shot });
  await browser.close();
  console.log(JSON.stringify({ file: path.basename(path.dirname(glb)) + '/' + path.basename(glb),
    MB: +(fs.statSync(glb).size / 1e6).toFixed(1), load_s: load, wall_s: +wall.toFixed(1), fps: +fps.toFixed(1), render: info }));
})();
