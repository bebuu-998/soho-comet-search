const fs=require('fs'), {createCanvas,loadImage}=require('./renderlib/node_modules/@napi-rs/canvas'),crypto=require('crypto');
const src='../comet-lab/live/',out='media/';
const list=k=>fs.readFileSync(src+k+'.jsonl','utf8').trim().split(/\r?\n/).map(l=>JSON.parse(l));
const cut=r=>{let f=r.file.split('/')[1].slice(0,13);return f<'20261221_0215'||f>'20261221_0400'};
const files=[list('c2'),list('ccor2img'),list('ccor1img').filter(cut)].map(a=>a.sort((u,v)=>u.file.localeCompare(v.file)));
const flat=files.flat();
if(flat.length!==285||new Set(flat.map(f=>f.sha256)).size!==285)throw Error('source count');
const d=JSON.parse(fs.readFileSync('../outputs/SOHO-Live-21-Dec.html','utf8').split('const d=')[1].split(',$=id=>')[0]);
const weak=d.weak.slice(7,15);
for(const [i,a] of weak.entries()){
 let b=Buffer.from(a.resid.split(',')[1],'base64');
 fs.writeFileSync(out+'field'+i+'.png',b);
}
fs.writeFileSync(out+'tracks.json',JSON.stringify(weak.map(({time,file,peak,nearby,curve,contrast})=>({time,file,peak,nearby,curve,contrast}))));
fs.writeFileSync(out+'index.json',JSON.stringify(flat));
const guide=JSON.parse(fs.readFileSync(src+'c2-runs/20261221_0048.json','utf8'));
fs.writeFileSync(out+'known.json',JSON.stringify(guide.tracks[0].observed));
fs.writeFileSync('CREDITS.md','# Observation credits\n\nLASCO data courtesy of the SOHO/LASCO consortium. SOHO is a joint ESA and NASA project. The C2 display files come from [NASA CCMC ISWA](https://iswa.ccmc.gsfc.nasa.gov/iswa_data_tree/observation/solar/soho/lasco-c2/2026/12/). The CCOR-1 and CCOR-2 displays come from [NOAA SWPC](https://services.swpc.noaa.gov/products/animations/). The images are time-compressed for the film. The magnified grayscale exposures use local contrast after median background subtraction. They are measurements from the original analysis, with added pointers only for explanation.\n\nThe already reported C2 comet was [reported by Worachate Boonplod](https://sungrazer.nrl.navy.mil/report/reportwb20261221003911). The fainter track remains an unverified observation. The second-camera check used GOES-19 Level 1a exposures from NOAA NCEI. No audio. Inter by Rasmus Andersson and contributors, SIL Open Font License.\n\n## Image list\n\n'+flat.concat(list('goes-fits'),list('ccor-fits')).map(a=>'- ['+a.file+']('+a.url+')').join('\n')+'\n');
(async()=>{
 console.log(files.map(a=>a.length));
 const c=createCanvas(192,192),g=c.getContext('2d');
 g.imageSmoothingQuality='high';
 for(let [i,r] of flat.entries()){
  const bytes=fs.readFileSync(src+r.file);
  if(crypto.createHash('sha256').update(bytes).digest('hex')!==r.sha256)throw Error(r.file);
  const img=await loadImage(bytes);
  const [x,y,w]=i<100?[512,518,894]:[596,602,866];
  g.drawImage(img,x-w/2,y-w/2,w,w,0,0,192,192);
  fs.writeFileSync(out+'thumb/'+i+'.jpg',c.toBuffer('image/jpeg',94));
 }
 console.log('checked and prepared',flat.length)
})().catch(e=>{console.error(e);process.exitCode=1})
