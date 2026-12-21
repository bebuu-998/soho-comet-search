const {chromium}=require('playwright-core');
const {pathToFileURL}=require('url'),path=require('path'),assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({executablePath:"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",headless:true});
try{
const page=await browser.newPage({viewport:{width:1366,height:820}});
const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.error(e)});
await page.goto(pathToFileURL(path.resolve('../../outputs/SOHO-Live-21-Dec.html')).href);
await page.waitForFunction(()=>assets.size>0&&[...assets.values()].every(i=>i.naturalWidth>0));
await page.screenshot({path:'screen.png'});
assert.equal(await page.locator('.strip .lit').count(),9)
await page.click('#next');assert.equal(await page.innerText('#gap'),'38 min');
for(let id of ['trail','filter','marker']){await page.click('#'+id);await page.click('#'+id)}
await page.click('#play');await page.waitForFunction(()=>idx>=1&&idx<=5);await page.click('#play');
await page.click('#known');assert.equal(await page.innerText('#test'),'1.56 px');
assert.equal(await page.locator('.strip .lit').count(),3)
await page.evaluate(async()=>{for (let r of [...d.weak,...d.frames]){await load(r.full||d.frames[r.idx].full).decode();await load(r.resid).decode()}});
await page.setViewportSize({width:390,height:844});
await page.screenshot({path:'phone.png'});
console.log('mobile width',await page.evaluate(()=>document.documentElement.scrollWidth));assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390);
assert.equal(errors.length,0);console.log('39 frame references OK')
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
