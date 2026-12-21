const {chromium}=require('playwright-core');
const {pathToFileURL}=require('url'),path=require('path'),assert=require('node:assert');
(async()=>{
const browser=await chromium.launch({executablePath:"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",headless:true});
try{
const page=await browser.newPage({viewport:{width:1366,height:768},acceptDownloads:true});
const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.error(e)});
await page.goto(pathToFileURL(path.resolve('../outputs/Comet-Lab.html')).href);
await page.waitForFunction(()=>images[idx].naturalWidth===1024);
await page.screenshot({path:'lab.png'});
console.log('desktop',await page.locator('#full').boundingBox(),await page.innerText('#err'));
assert.equal(await page.innerText('#err'),'0.55 px');
for(let code of 'ABCDEF'){
 await page.click('[data-code="'+code+'"]');
 await page.waitForFunction(()=>images.every(i=>i.complete&&i.naturalWidth===1024));
 console.log(code,await page.innerText('#title'),await page.innerText('#status'),await page.innerText('#err'));
 await page.click('#next');await page.click('#prev');
 await page.click('#first');await page.click('#jump');
}
await page.click('#more');assert.equal(await page.locator('#log tr').count(),12);
await page.click('#play');await page.waitForFunction(()=>idx>=1&&idx<=4);await page.click('#play');
await page.click('#jump');
await page.selectOption('#version','retest');
assert.equal(await page.innerText('#total'),'4 / 6 passed');
await page.click('[data-code=E]');
assert.equal(await page.innerText('#status'),'Recovered');
assert.equal(await page.innerText('#err'),'1.20 px');
await page.selectOption('#version','blind');
assert.equal(await page.innerText('#status'),'Missed');
await page.click('[data-code=F]');
for(let id of ['showPred','showKey','trail','contrast']){await page.click('#'+id);await page.click('#'+id)}
let [dl]=await Promise.all([page.waitForEvent('download'),page.click('#save')]);console.log('CSV',dl.suggestedFilename());
let tab=require('fs').readFileSync(await dl.path(),'utf8');assert.equal(tab.trim().split('\n').length,67);
await page.setViewportSize({width:390,height:844});
await page.selectOption('#mobile','A');await page.waitForFunction(()=>images[idx].naturalWidth===1024);
console.log('mobile width',await page.evaluate(()=>document.documentElement.scrollWidth));
assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390);
await page.screenshot({path:'mobile.png'});
assert.equal(errors.length,0);
}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
