// Verify the extracted Local Edition with all non-local network requests blocked.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const base=new URL('http://127.0.0.1:18765/');
const results=[];
async function main(){
 const browser=await chromium.launch({headless:true,args:['--enable-webgl','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 try{
  for(const donor of ['ladaf-2021-17','s-20-29','s-20-28']){
   const context=await browser.newContext({viewport:{width:900,height:650},deviceScaleFactor:1});
   const entry={donor,errors:[],blockedExternal:[],missingLocal:[]};
   results.push(entry);
   await context.route('**/*',route=>{
    const url=new URL(route.request().url());
    if(url.origin===base.origin||['blob:','data:'].includes(url.protocol))return route.continue();
    entry.blockedExternal.push(url.origin+url.pathname);
    return route.abort();
   });
   const page=await context.newPage();
   page.on('pageerror',e=>entry.errors.push(e.message));
   page.on('response',r=>{if(r.status()>=400&&entry.missingLocal.length<40)entry.missingLocal.push({status:r.status(),url:r.url()});});
   try{
    const url=new URL(base);url.searchParams.set('donor',donor);
    const r=await page.goto(url.href,{waitUntil:'domcontentloaded',timeout:45000});
    assert.ok(r?.ok(),'Local HTML did not open');
    await page.waitForFunction(()=>document.body.dataset.scanLoaded==='true',null,{timeout:90000,polling:250});
    entry.volume=await page.evaluate(()=>({
      donor:document.body.dataset.donor,dimensions:document.body.dataset.volumeDimensions,
      bytes:document.body.dataset.volumeBytes,canvasWidth:document.getElementById('volumeCanvas')?.width,
      canvasHeight:document.getElementById('volumeCanvas')?.height
    }));
    assert.equal(entry.volume.donor,donor);
    assert.ok(Number(entry.volume.bytes)>0&&entry.volume.canvasWidth>0&&entry.volume.canvasHeight>0);
    assert.ok(entry.volume.dimensions.split('x').every(n=>Number(n)>0));
    if(donor==='ladaf-2021-17'){
      await page.evaluate(()=>document.getElementById('echoTab').click());
      await page.waitForFunction(()=>document.querySelectorAll('.reference-card').length>0&&!document.getElementById('echoPanel').hidden,null,{timeout:45000,polling:250});
      entry.referenceCards=await page.locator('.reference-card').count();
    }
    entry.passed=true;
   }catch(error){
    entry.passed=false;entry.failure=String(error);
    entry.loading=await page.locator('#loading').innerText({timeout:2000}).catch(()=>null);
    process.exitCode=1;
   }finally{
    console.log(JSON.stringify(entry));
    await context.close();
   }
  }
 }finally{await browser.close();}
}
main().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>fs.writeFileSync('local-browser-report.json',JSON.stringify(results,null,2)+'\n'));
