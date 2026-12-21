'use strict';
const {createCanvas,loadImage,GlobalFonts}=require('./renderlib/node_modules/@napi-rs/canvas');
const fs=require('fs'),{spawn,execFileSync}=require('child_process'),{once}=require('events');
const W=1080,H=1350,FPS=30,root='../comet-lab/live/';
const T={hook:0,archive:67,focus:173,measure:242,known:321,second:390,blink:460,strip:550,late:691,check:772,end:862,total:1178};
const extraGrid=22;
const P={bg:'#0b0a0b',ink:'#fffdfb',muted:'#ccc8c6',hot:'#ff814b',rule:'#635957'};
const files=require('./media/index.json'),weak=require('./media/tracks.json'),known=require('./media/known.json');
for(const w of [400,500,600,700])GlobalFonts.registerFromPath('./media/inter'+w+'.ttf','I'+w);
const clamp=x=>Math.max(0,Math.min(x,1)),span=(a,b,t)=>clamp((t-a)/(b-a)),mix=(a,b,t)=>a+(b-a)*t;
const exp=(v,k=5)=>v<=0?0:v>=1?1:(1-Math.exp(-k*v))/(1-Math.exp(-k));
const arrive=(a,b,t,k=5)=>exp(span(a,b,t),k);
const move=(a,b,t)=>{const p=span(a,b,t);return p*p*p*(10+p*(-15+6*p))};
const log=(a,b,t)=>a*Math.pow(b/a,t);
let g;
const withG=fn=>{g.save();fn();g.restore()};
const clip=(x,y,w,h,fn)=>withG(()=>{g.beginPath();g.rect(x,y,w,h);g.clip();fn()});
function box(x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
function tx(str,x,y,sz=50,col=P.ink,weight=500,max=930,anchor='center',spacing=-.042){
 g.font=sz+'px I'+weight;g.letterSpacing=sz*spacing+'px';g.fillStyle=col;g.textAlign=anchor;g.textBaseline='alphabetic';
 let width=g.measureText(str).width;
 if(width>max){let s=sz*max/width;g.font=s+'px I'+weight;g.letterSpacing=s*spacing+'px'}
 g.fillText(str,x,y)
}
const label=(str,x,y,size=32,col=P.muted,w=920,anc='center')=>tx(str,x,y,size,col,500,w,anc,-.015);
function reveal(str,t,start,x,y,size,weight=550,col=P.ink,max=910){
 let a=arrive(start,start+26,t,4.4);
 if(a<=0)return;
 clip(0,y-size*1.12,W,size*1.37,()=>tx(str,x,y+size*1.33*(1-a),size,col,weight===550?600:weight,max))
}
function line(x,y,x2,y2,col,weight){g.strokeStyle=col;g.lineWidth=weight;g.beginPath();g.moveTo(x,y);g.lineTo(x2,y2);g.stroke()}
function arrow(x,y,dir,len,p,clr=P.hot,thickness=5){
 if(p<=0)return;
 withG(()=>{
 g.translate(x,y);g.scale(dir,1);g.lineCap='round';g.lineJoin='round';let h=2.3*thickness;
 const tip=-thickness*3.45-12*(1-p);
 for(let [cc,sw] of [['rgba(0,0,0,.85)',thickness+3], [clr,thickness]]) {
  let left=tip-len*p;
  line(left,0,tip,0,cc,sw);
  if(p>.25){let hh=h*clamp((p-.25)/.75);g.lineWidth=sw;g.strokeStyle=cc;g.beginPath();g.moveTo(tip-hh,-hh);g.lineTo(tip,0);g.lineTo(tip-hh,hh);g.stroke()}
 }
 })
}
function corners(x,y,w,h,len,lw,col){
 for(const i of [0,1])for(const j of [0,1]){
 const X=x+i*w,Y=y+j*h;
 g.strokeStyle=col;g.lineWidth=lw;g.lineJoin='miter';g.beginPath();g.moveTo(X+(1-i*2)*len,Y);g.lineTo(X,Y);g.lineTo(X,Y+(1-j*2)*len);g.stroke()
 }
}
const A={tiles:[],full:{},fields:[],views:[]};
const hero=65; // 21 December, 01:36 UTC
async function setup(){
 for(let j=0;j<285;j++) A.tiles.push(await loadImage('media/thumb/'+j+'.jpg'));
 const use=new Set([hero,66,...Array.from({length:10},(_,i)=>56+i),...Array.from({length:16},(_,i)=>234+i)]);
 for(const i of use)A.full[i]=await loadImage(root+files[i].file);
 if(!files[hero].file.includes('0136'))throw Error('time anchor');
 for(let j=0;j<8;j++){
  const img=await loadImage('media/field'+j+'.png');
  const b=createCanvas(300,370),c=b.getContext('2d');c.drawImage(img,0,0);let px=c.getImageData(0,0,300,370);
  if(j<5) A.views[j]=buildViews(px);
  // Same monotone contrast curve for every pixel, including every noise feature.
  for(let k=0;k<px.data.length;k+=4)px.data[k]=px.data[k+1]=px.data[k+2]=Math.max(0,(px.data[k]-78)*255/139);
  c.putImageData(px,0,0);A.fields.push(await loadImage(b.toBuffer('image/png')))
 }
 let cells=[];
 for(let j=-9;j<=9;j++)for(let i=-7;i<=7;i++)cells.push({i,j,r:Math.hypot(i,j)});
 cells.sort((a,b)=>a.r-b.r||a.j-b.j||a.i-b.i);
 const ids=[hero,...Array.from({length:100},(_,i)=>i).filter(x=>x!==hero),...Array.from({length:185},(_,i)=>100+i)];
 A.cells=cells.map((a,i)=>({...a,id:ids[i]})).reverse();
}
function field(index,srcx,srcy,sw,sh,x,y,w,h){
 withG(()=>{g.imageSmoothingEnabled=false;g.drawImage(A.fields[index],srcx,srcy-640,sw,sh,x,y,w,h)})
}
function heroTile(id,centerX,centerY,side,cropSize=894,shift=0){
 let crop=cropSize;
 g.drawImage(A.full[id],512-17*shift-crop/2,518-23*shift-crop/2,crop,crop,centerX-side/2,centerY-side/2,side,side)
}
function poster(t){
 let u=t-T.strip;
 let lift=move(-20,160,u);
 reveal('Five frames. 72 minutes.',t,T.strip-10,540,213-10*lift,75,600);
 const w=184,h=468,y=403-18*lift;
 for(let i=0;i<5;i++){
  let st=-9+i*11;let show=arrive(st,st+26,u,4.5);
  const x=52+195*i+(i>1?12:0),sx=72,sy=838,sw=35,sh=89;
  if(show>0)clip(x,y-95,w,(h+100)*show,()=>{
   let Y=y+18*(1-show);
   label(weak[i].time,x+w/2,Y-32,35,P.ink);
   field(i,sx,sy,sw,sh,x,Y,w,h);
   const mx=x+(weak[i].peak[0]+.5-sx)*w/sw,my=Y+(weak[i].peak[1]+.5-sy)*h/sh;
   let dir=mx-x>91?1:-1;
   arrow(mx,my,dir,53,arrive(2+i*11,17+i*11,u,4),P.hot,5.4);
  })
 }
 if(u>59){
  let e=arrive(59,87,u,4.5);
  line(443,y-31,443,y-31+575*e,P.hot,3);
  clip(90,951,900,66*e,()=>tx('38-minute gap',443,997,39,P.hot,500,385))
 }
 reveal('21 Dec 2026  ·  UTC  ·  Same patch of sky',t,T.strip+15,540,1186,37,500,P.muted,900);
}
function opening(f){
 const z=arrive(-10,75,f,3.7);
 const side=log(2340,1720,z)*(1-.035*span(10,82,f));
 const id=Math.min(65,56+Math.floor(f/7));
 const cy=960-161*z;
 heroTile(id,540,cy,side);
 const y=226-20*z;
 tx('Did I find a',540,y,83,P.ink,500,900);
 tx('new comet?',540,y+113,113,P.ink,600,900);
}
function archive(f){
 const p=move(T.archive,119,f),dive=move(154,202,f);
 const halfway=span(86,180,f);
 const tile=log(log(1660,47.6,p)*log(1,.948,halfway),882,dive);
 const side=tile*(.910+.09*(1-p+dive));
 const cy=mix(799,675,p)+7*dive;
 const tilt=(-.045*Math.sin(p*Math.PI)+.026*Math.sin(dive*Math.PI));
 withG(()=>{
 g.translate(540,cy);g.rotate(tilt);
 for(const {i,j,r,id} of A.cells){
   let x=i*tile,y=j*tile;
   let m=1;
   if(r>0){
    const enter=move(77+r*1.68,102+r*1.74,f);
    const leave=move(155,193,f);
    m=(.77+.23*enter)*(.99+.01*move(132,160,f));
    const drift=(1-enter)*.34+(leave*1.02);
    x*=1+drift;y*=1+drift;
   }
   let s=r===0?side:side*m;
   if(Math.abs(x)>780+s||Math.abs(y)>880+s)continue;
   if(r===0)heroTile(hero,x,y,s,894+42*dive,dive);
   else g.drawImage(A.tiles[id],x-s/2,y-s/2,s,s)
 }
 });
 // Copy lives in the natural space above and below the contact sheet.
 if(f<96){
   let y=206-420*move(68,90,f);tx('Did I find a',540,y,83,P.ink,500,900);tx('new comet?',540,y+113,113,P.ink,600,900)
 }
 if(f>=103&&f<173){
   let e=move(152,168,f);
   reveal('I scanned 285 images',f,113,540,145-e*200,74,600);
   reveal('from NASA and NOAA',f,115,540,1233+e*175,56,500,P.ink)
 }
}
function macro(f){
 const p=move(202,241,f),scale=log(.94230769,7.48,p)*log(1,1.079,span(241,T.blink,f));
 const tx0=91,ty0=887,focusX=540+.94230769*(tx0-495)*(1-Math.pow(p,1.35)),focusY=682+.94230769*(ty0-495)*(1-Math.pow(p,1.35));
 const dx=focusX-scale*tx0,dy=focusY-scale*ty0;
 let img=A.full[hero];
 // As the archive closes, the central exposure becomes the sole frame.
 if(f>=202){
 clip(99,241,882,882,()=>{
  g.drawImage(img,dx,dy,1024*scale,1024*scale);
  const sweep=move(255,298,f);
  if(sweep>0){
    clip(99,241,882*sweep,882,()=>{
     withG(()=>{g.imageSmoothingEnabled=false;g.drawImage(A.fields[3],dx,dy+640*scale,300*scale,370*scale)})
    });
    if(sweep<1)box(99+882*sweep-1,241,3,882,P.ink)
  }
 });
 }
 if(f<243){
   let a=arrive(192,206,f,4),b=1-move(219,231,f);
   let size=scale*115.5+18*(1-a);
   if(a*b>.05)withG(()=>{g.globalAlpha=a*b;corners(focusX-size/2,focusY-size/2,size,size,Math.min(30,size*.24),4,P.ink)})
 }
 if(f<242){reveal('I zoomed in here',f,186,540,163-106*move(230,242,f),64,500)}
 else if(f<T.known){reveal('I subtracted the background',f,T.measure-5,540,161,62,500)}
 else if(f<T.second){reveal('This comet was already known',f,T.known-4,540,161,65,500)}
 else{reveal('But what’s this?',f,T.second-3,540,161,74,600)}
 if(f>=191)reveal('SOHO  /  LASCO C2     ·     01:36 UTC',f,191,540,1232,36,500,P.muted);
 if(f>=T.known){
   const pos=known[2],x=dx+(pos[0]+.5)*scale,y=dy+(pos[1]+.5)*scale;
   const a=arrive(T.known-1,T.known+19,f);
   arrow(x,y,-1,119,a,P.ink,6);
   if(a>.88)reveal('Reported',f,T.known+6,x+239,y+13,36,500,P.ink,172)
 }
 if(f>=T.second){
   const pos=weak[3].peak,x=dx+(pos[0]+.5)*scale,y=dy+(pos[1]+.5)*scale;
   arrow(x,y,1,136,arrive(T.second,T.second+16,f),P.hot,6)
 }
}
function blink(f){
 const i=Math.floor((f-T.blink)/18);
 const scale=7.48*1.079;
 const dx=540-91*scale,dy=682-887*scale;
 clip(99,241,882,882,()=>withG(()=>{g.imageSmoothingEnabled=false;g.drawImage(A.fields[i],dx,dy+640*scale,300*scale,370*scale)}));
 const [x,y]=weak[i].peak;
 // Each pointer is anchored to a measurement. There is no interpolation.
 arrow(dx+(x+.5)*scale,dy+(y+.5)*scale,1,90+46*arrive(0,18,(f-T.blink)%18,3),1,P.hot,7);
 tx('Is it moving?',540,161,74,P.ink,600);
 tx(weak[i].time+' UTC',540,1232,57,P.ink,500);
}
function later(f){
 const u=f-T.late;
 reveal('The next 3 didn’t match',u,-11,540,211,69,600);
 const w=302,h=477,sw=38,sh=60,sx=87,sy=809;
 for(let i=0;i<3;i++){
  const j=i+5;
  const a=arrive(-12+5*i,21+5*i,u,4);
  const x=69+320*i,y=396+145*(1-a)-15*move(4,100,u);
  label(weak[j].time,x+w/2,y-32,37,P.ink);
  field(j,sx,sy,sw,sh,x,y,w,h);
  const mx=x+(weak[j].curve[0]+.5-sx)*w/sw,my=y+(weak[j].curve[1]+.5-sy)*h/sh;
  const b=arrive(12+5*i,29+5*i,u);
  if(b>0){
   const size=58+60*(1-b);
   corners(mx-size/2,my-size/2,size,size,17*b,4*b,P.hot)
  }
 }
 reveal('Where I expected to see it',u,14,540,991,48,500,P.hot);
 reveal('SOHO  /  LASCO C2     ·     21 Dec 2026 UTC',u,2,540,1186,37,500,P.muted);
}
function follow(f){
 const u=f-T.check,j=Math.min(249,234+Math.floor(u*16/(T.end-T.check)));
 const slide=arrive(-4,95,u,3);
 const side=log(1720,3150,slide),cy=768+37*slide;
 g.drawImage(A.full[j],596-433,602-433,866,866,540-side/2,cy-side/2,side,side);
 reveal('I checked another camera',u,-11,540,179,75,600);
 reveal('NOAA  /  GOES-19   ·   20 Dec 2026',u,0,540,251,42,500,P.ink);
 reveal('No clear match.',u,33,540,984,58,600,P.ink);
}

function buildViews(input){
 // Global transfer functions. No spot coordinates enter this calculation.
 const list=[[],[],[]];
 const stops=[[0,4,4,8],[.18,16,19,30],[.40,120,29,13],[.58,231,72,24],[.78,255,172,72],[1,255,253,212]];
 for(let n=0;n<=255;n++){
  const l=clamp((n-71)/132),z=clamp((n-46)/169);
  let j=1;while(stops[j][0]<z)j++;
  const a=stops[j-1],b=stops[j],p=span(a[0],b[0],z);
  list[0].push([255*l,255*l,255*l]);
  list[1].push([235*(1-l),234*(1-l),230*(1-l)]);
  list[2].push([1,2,3].map(i=>mix(a[i],b[i],p)));
 }
 return list.map(lut=>{
   let b=createCanvas(input.width,input.height),c=b.getContext('2d');
   let pix=c.createImageData(input.width,input.height);
   for(let k=0;k<pix.data.length;k+=4){
     const rgb=lut[input.data[k]];
     pix.data[k]=rgb[0];pix.data[k+1]=rgb[1];pix.data[k+2]=rgb[2];pix.data[k+3]=255
   }
   c.putImageData(pix,0,0);
   return b
 })
}
function replay(t){
 const i=Math.min(4,Math.floor(t/20)),u=t-20*i;
 const names=['Contrast','Negative','False color'];
 const by=355, w=306,h=680;
 const sx=70,sy=841,sw=40,sh=sw*h/w;
 const lift=move(-12,107,t);
 reveal('I tried three filters',t,-11,540,175-10*lift,79,600);
 for(let j=0;j<3;j++){
   const x=62+j*325, k=arrive(-10+j*4,18+j*4,t,4.5);
   const y=by+140*(1-k)-14*lift;
   label(names[j],x+w/2,y-35,39,P.ink);
   withG(()=>{
     g.imageSmoothingEnabled=false;
     g.drawImage(A.views[i][j],sx,sy-640,sw,sh,x,y,w,h)
   });
   const [a,b]=weak[i].peak,X=x+(a+.5-sx)*w/sw,Y=y+(b+.5-sy)*h/sh;
   const dir=a<90?-1:1;
   arrow(X,Y,dir,53+29*arrive(-2,19,u,3),1,j===2?'#ffe9cc':'#ff7947',6);
 }
 tx(weak[i].time+' UTC',540,1207-10*lift,58,P.ink,500)
}
function circle(x,y,r,c,w){
 g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.strokeStyle=c;g.lineWidth=w;g.stroke()
}
function onFilm(str,x,y,sz,max,col=P.ink,weight=500,anchor='center'){
 if(g.globalAlpha<=.001)return;
 withG(()=>{
   g.shadowColor='rgba(16,2,0,'+(.94*g.globalAlpha).toFixed(3)+')';g.shadowBlur=12;g.shadowOffsetY=1;
   tx(str,x,y,sz,col,weight,max,anchor)
 })
}
function positions(t){
 // All 5 measured positions on a common reference exposure. Keep the coordinates
 // locked to the photograph for the full camera move, including the wide shot.
 const out=move(82,161,t);
 const push=span(0,216,t);
 const s=log(11.65,1.604,out)*log(1,1.038,push)*log(1,.897,move(121,235,t));
 const relX=mix(540,119,out),relY=1350-log(643,120,out);
 const dx=relX-90*s,dy=relY-884.5*s;
 g.drawImage(A.full[66],dx,dy,1024*s,1024*s);
 const looking=1-move(78,101,t);
 for(let i=0;i<5;i++){
   const a=arrive(i*8-6,i*8+11,t,4.6);
   if(a<=0)continue;
   const spot=weak[i],x=dx+(spot.peak[0]+.5)*s,y=dy+(spot.peak[1]+.5)*s;
   const r=mix(19,5.7,out);
   const len=mix(0,142,a)*looking;
   withG(()=>{
    g.globalAlpha=a;
    if(len>0){
     const left=x-r-8-len,end=x-r-8;
     line(left,y,end,y,'#501703',5);
     line(left,y,end,y,'#fff3d4',2.6);
     g.globalAlpha=a*looking;
     onFilm(spot.time,left-23,y+14,44,150,P.ink,600,'right');
    }
    g.globalAlpha=a;
    circle(x,y,r,'#4a0a00',mix(8,5,out));
    circle(x,y,r,'#fff6de',mix(4.5,3,out));
   })
 }
 if(t<108){
   withG(()=>{
    g.globalAlpha=1-move(87,108,t);
    onFilm('I mapped all five spots',540,156-9*push,76,920,P.ink,600);
    const a=arrive(32,57,t,3.4);
    g.globalAlpha*=a;
    onFilm('21 pixels right. 56 up.',540,242+44*(1-a),52,850,P.ink,500);
   })
 }
 if(t>116){
   const a=arrive(116,154,t,4),b=arrive(128,166,t,4);
   withG(()=>{
    g.globalAlpha=a;
    onFilm('Each spot appeared',540,149+40*(1-a),69,935,P.ink,500);
    g.globalAlpha=b;
    onFilm('closer to the Sun.',540,244+44*(1-b),91,960,P.ink,600)
   })
 }
}
function ending(f){
 const u=f-T.end;
 if(u<100)replay(u);
 else positions(u-100)
}
async function render(s,file){
 const ffmpeg=execFileSync('python',['-c','import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())'],{encoding:'utf8'}).trim();
 const args=['-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s:v',Math.round(W*s)+'x'+Math.round(H*s),'-framerate',''+FPS,'-i','pipe:0','-an','-vf','scale=out_color_matrix=bt709,format=yuv420p','-c:v','libx264','-threads','5','-preset','fast','-crf','16','-g','60','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-movflags','+faststart','-metadata','title=Five frames. 72 minutes.','-metadata','comment=SOHO/LASCO courtesy of ESA and NASA. CCOR imagery from NOAA. Five positions in filtered images. Analysis of apparent motion on the image plane.',file];
 const proc=spawn(ffmpeg,args,{stdio:['pipe','ignore','inherit']});
 const done=once(proc,'close');
 for(let f=0;f<T.total+extraGrid;f++){
  let frame=snap(f,s);
  if(!proc.stdin.write(frame.data()))await once(proc.stdin,'drain');
  if(global.gc&&f%18===0)global.gc();
  if(f%100===0) console.log(f,Math.round(process.memoryUsage().rss/1e6)+' MB');
 }
 proc.stdin.end();
 const [status]=await done;if(status!==0)throw Error('ffmpeg failed '+status);
 console.log('Encoded',file)
}
function draw(f){
 if(f>123)f=f<150+extraGrid?mix(123,150,span(123,150+extraGrid,f)):f-extraGrid;
 box(0,0,W,H,P.bg);
 if(f<T.archive)opening(f);
 else if(f<202){archive(f);if(f>=186)macro(f)}
 else if(f<T.blink)macro(f);
 else if(f<T.strip)blink(f);
 else if(f<T.late)poster(f);
 else if(f<T.check)later(f);
 else if(f<T.end)follow(f);
 else ending(f)
}
function snap(f,s=1){
 const c=createCanvas(Math.round(W*s),Math.round(H*s));g=c.getContext('2d');g.scale(s,s);
 g.imageSmoothingQuality='medium';draw(f);return c
}
async function main(){
 await setup();
 const mode=process.argv[2];
 if(mode==='stills'){
 for(const token of process.argv.slice(3)){let f=Number(token);fs.writeFileSync('out/f'+f+'.png',snap(f).toBuffer('image/png'))}
 }else if(mode==='sheet'){
 let frames=process.argv.slice(3).map(Number);let cols=5;
 const c=createCanvas(cols*248,Math.ceil(frames.length/cols)*319);const ctx=c.getContext('2d');ctx.fillStyle='#383435';ctx.fillRect(0,0,c.width,c.height);
 frames.forEach((n,k)=>{const a=snap(n,2/9);let x=(k%cols)*248+4,y=Math.floor(k/cols)*319+4;ctx.drawImage(a,x,y);ctx.font='11px I500';ctx.fillStyle='white';ctx.fillText(''+n,x,y+312)});
 fs.writeFileSync('out/sheet40.png',c.toBuffer('image/png'))
 }else if(mode==='render'){await render(Number(process.argv[3]),process.argv[4])}
}
main().catch(e=>{console.error(e);process.exitCode=1});
