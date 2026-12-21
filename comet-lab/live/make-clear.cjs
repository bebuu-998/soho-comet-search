const { chromium }=require('playwright-core'), fs=require('fs'),path=require('path'),url=require('url'),assert=require('assert');
const basedir=path.resolve('../../outputs')
const big=fs.readFileSync(path.join(basedir,'SOHO-Live-21-Dec.html'),'utf8');
const d=JSON.parse(big.split('const d=')[1].split(',$=id=>')[0])
const sub=d.weak.slice(7,15).map(a=>({...a,full:a.full||d.frames[a.idx].full}))
assert(sub[0].time==='00:36'&&sub[7].time==='02:24')
for(let a of sub){
 assert(Buffer.from(a.full.split(',')[1],'base64').equals(fs.readFileSync('c2/'+a.file)))
}
const html=fs.readFileSync('clear.template','utf8').replace('__DATA__',JSON.stringify(sub));
const output=path.join(basedir,'SOHO-Clear-View.html');
fs.writeFileSync(output,html)
fs.mkdirSync('stills',{recursive:true});
(async()=>{
const browser=await chromium.launch({executablePath:"C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",headless:true});
try{
const page=await browser.newPage({viewport:{width:1400,height:1000}});
const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.error(e)});
await page.goto(url.pathToFileURL(output).href);
await page.evaluate(()=>window.ready);
const timeline=await page.evaluate(()=>seq);
for(let [j,[num,ms]] of timeline.entries()){
 let src=await page.evaluate(n=>{draw(n);return c.toDataURL()},num);
 fs.writeFileSync('stills/'+j+'.png',Buffer.from(src.split(',')[1],'base64'))
}
fs.copyFileSync('stills/0.png',path.join(basedir,'SOHO-Five-Photos.png'));
fs.writeFileSync('stills/timeline.json',JSON.stringify(timeline));
await page.click('#poster');await page.click('#next');await page.click('#show');
assert.equal(await page.innerText('#show'),'Arrow hatao');
await page.click('#prev');assert.equal(await page.isDisabled('#show'),true);
await page.click('#poster');await page.click('#play');await page.click('#play');
assert.equal(await page.innerText('#play'),'▶ Play');
await page.setViewportSize({width:390,height:844});
assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),390);
assert.equal(errors.length,0);
console.log('ok',timeline,sub.map(e=>[e.time,e.nearby]))
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
