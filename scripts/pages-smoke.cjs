// Live GitHub Pages browser smoke check. Run via the Pages smoke workflow.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');

const site = new URL(process.env.HEART_PAGES_URL || 'https://o-zhu.github.io/human-heart-scan-explorer/');
const out = path.resolve(process.env.HEART_SMOKE_OUTPUT || 'pages-smoke');
fs.mkdirSync(out, {recursive:true});
const report = {url:site.href, checkedAt:new Date().toISOString(), donors:[]};
const donors = ['ladaf-2021-17','s-20-29','s-20-28'];

async function main() {
  const response = await fetch(new URL('mirror-status.json', site), {cache:'no-store'});
  assert.equal(response.status, 200, 'Pages mirror inventory must be available');
  const inventory = await response.json();
  assert.ok(inventory.includedAndOmittedGroups.some(g => g.group === 'three donor display volumes' && g.status === 'included'), 'Required display assets absent from deployed inventory');
  report.inventory = inventory.includedAndOmittedGroups;
  const browser = await chromium.launch({headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  let failed = false;
  try {
    for (const donor of donors) {
      const context = await browser.newContext({viewport:{width:1280,height:900}});
      const page = await context.newPage();
      const item = {donor,errors:[],failedRequests:[]};
      report.donors.push(item);
      page.on('pageerror',e => item.errors.push(e.message));
      page.on('console',m => {
        if(m.type() === 'error' && item.errors.length < 30) item.errors.push(m.text().slice(0,500));
      });
      page.on('response',r => {
        if(r.status() >= 400 && item.failedRequests.length < 50) item.failedRequests.push({url:r.url(),status:r.status()});
      });
      try {
        const url = new URL(site);
        url.searchParams.set('donor',donor);
        const doc = await page.goto(url.href,{waitUntil:'domcontentloaded',timeout:45000});
        assert.ok(doc && doc.ok(), 'Main page failed: '+doc?.status());
        await page.waitForFunction(() => document.body.dataset.scanLoaded === 'true', null, {timeout:90000});
        item.volume = await page.evaluate(() => ({
          donor:document.body.dataset.donor,
          dimensions:document.body.dataset.volumeDimensions,
          bytes:document.body.dataset.volumeBytes,
          specimen:document.getElementById('specimenLabel')?.textContent,
          status:document.getElementById('status')?.textContent,
          canvas:{width:document.getElementById('volumeCanvas')?.width,height:document.getElementById('volumeCanvas')?.height}
        }));
        assert.equal(item.volume.donor, donor);
        assert.match(item.volume.dimensions, /^\d+x\d+x\d+$/);
        assert.ok(Number(item.volume.bytes)>0, 'No measured scan bytes were loaded');
        assert.ok(item.volume.canvas.width>0 && item.volume.canvas.height>0, 'No usable render canvas');
        await page.screenshot({path:path.join(out,donor+'.png'),timeout:20000});
        if(donor === donors[0]) {
          await page.locator('#echoTab').click({timeout:15000});
          await page.locator('.reference-card').first().waitFor({state:'visible',timeout:30000});
          item.referenceCards=await page.locator('.reference-card').count();
          assert.ok(item.referenceCards>0,'Reference Views gallery is empty');
          await page.screenshot({path:path.join(out,'reference-gallery.png'),timeout:20000});
        }
        item.passed=true;
      } catch(error) {
        failed=true;
        item.passed=false;
        item.failure=String(error);
        item.loading=await page.locator('#loading').innerText({timeout:2000}).catch(()=>null);
        await page.screenshot({path:path.join(out,donor+'-failure.png'),timeout:10000}).catch(()=>{});
      } finally {
        console.log(JSON.stringify(item));
        await context.close();
      }
    }
  } finally { await browser.close(); }
  if(failed) process.exitCode=1;
}

main().catch(error => { report.failure=String(error); console.error(error); process.exitCode=1; }).finally(()=>{
  fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2)+'\n');
});
