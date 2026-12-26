const { chromium, devices } = require('playwright');
(async () => {
  const b = await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const ctx = await b.newContext({...devices['iPhone 13'], deviceScaleFactor: 3});
  const p = await ctx.newPage();
  const errs=[]; p.on('pageerror', e=>errs.push(String(e)));
  await p.goto('file://' + process.argv[2]);
  await p.waitForTimeout(20000); try{await p.getByText('Hide',{exact:true}).click({timeout:3000});}catch(e){console.log('no hide');} await p.waitForTimeout(6000);
  await p.screenshot({path: process.argv[3]});
  console.log('errors', errs.length, errs.slice(0,3));
  await b.close();
})();
