/* Same contrast transform as the film. Labels point at measured pixels, with no interpolation. */
const {createCanvas,GlobalFonts,loadImage}=require('@napi-rs/canvas');
const fs=require('fs');
const d=require('./comet-film/media/tracks.json');
const media='comet-film/media/';
GlobalFonts.registerFromPath(media+'inter500.ttf','InterMedium');
const w=1440,h=738;
function paint(fields,marked) {
  const c=createCanvas(w,h),g=c.getContext('2d');
  g.fillStyle='#0b0a0b';g.fillRect(0,0,w,h);
  g.textAlign='center';
  function label(s,x,y,sz,ink='#fffdfb'){
    g.font=sz+'px InterMedium';g.fillStyle=ink;g.fillText(s,x,y)
  }
  label('SOHO / LASCO C2     ·     21 December 2026     ·     UTC',w/2,59,30);
  const amber='#ff9256';
  for(let i=0;i<5;i++){
    const x=39+i*270+(i>=2?27:0),y=154;
    label(d[i].time,x+127.5,126,36);
    g.imageSmoothingEnabled=false;
    g.drawImage(fields[i],64,197,51,90,x,y,255,450);
    if(!marked)continue;
    const u=x+(d[i].peak[0]+.5-64)*5,v=y+(d[i].peak[1]+.5-837)*5;
    const side=i<2?1:-1;
    for(const [stroke,thickness] of [['#0b0a0b',10],[amber,5]]){
      g.beginPath();g.strokeStyle=stroke;g.lineWidth=thickness;g.lineCap='round';g.lineJoin='round';
      g.moveTo(u+side*94,v);g.lineTo(u+side*20,v);
      g.moveTo(u+side*33,v-12);g.lineTo(u+side*20,v);g.lineTo(u+side*33,v+12);
      g.stroke()
    }
  }
  g.fillStyle=amber;g.fillRect(592,109,3,525);
  label('38-minute gap',594,685,31,amber);
  fs.writeFileSync(marked?'five-spots.png':'without-arrows.png',c.toBuffer('image/png'))
}
(async()=>{
  const fields=[];
  for(let j=0;j<5;j++){
    const f=await loadImage(media+'field'+j+'.png'),c=createCanvas(f.width,f.height),g=c.getContext('2d');
    g.drawImage(f,0,0);
    const p=g.getImageData(0,0,f.width,f.height);
    for(let k=0;k<p.data.length;k+=4)
      p.data[k]=p.data[k+1]=p.data[k+2]=Math.max(0,(p.data[k]-78)*255/139);
    g.putImageData(p,0,0);fields.push(c);
  }
  paint(fields,false);paint(fields,true)
})().catch(e=>{console.error(e);process.exitCode=1});
