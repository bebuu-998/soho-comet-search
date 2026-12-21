from search import *
from PIL import ImageDraw,ImageFont
def sheet(d,stamp,k,stem,w=76):
 r=json.loads(Path(d,stamp+'.json').read_text())
 folder=Path(d.split('-')[0])
 a=r['tracks'][k]
 print(stem,a['score'],a['origin'],a['velocity'])
 sky=np.median(np.stack([read(folder/f) for f in r['frames'][:9]]),0)
 crops=[];tags=[]
 for i,(f,(x,y)) in enumerate(zip(r['frames'],a['path'])):
  im=read(folder/f)
  diff=filt(im,sky,'ccor' in d)
  x0,y0=a['path'][5]
  raw=cv2.getRectSubPix(im,(w,w),(x0,y0))
  det=cv2.getRectSubPix(diff,(w,w),(x0,y0))
  crops.append((raw,det,x-x0+w//2,y-y0+w//2))
  tags.append(f[9:13])
 out=Image.new('RGB',(6*180,2*2*195),(10,15,20))
 lo,hi=np.percentile(np.array([v[0] for v in crops]),[2,99.8])
 for j,(raw,det,x,y) in enumerate(crops):
  for ii,obj in enumerate([raw,det]):
   u,v=(lo,hi) if ii==0 else (-2.5,5)
   im=Image.fromarray(np.clip((obj-u)/(v-u)*255,0,255).astype(np.uint8)).convert('RGB').resize((174,174),Image.Resampling.NEAREST)
   dr=ImageDraw.Draw(im)
   cx,cy=int(x*174/w),int(y*174/w)
   dr.ellipse((cx-12,cy-12,cx+12,cy+12),outline='#14ecd7' if j<9 else '#ffbb40',width=1)
   X=j%6*180;Y=j//6*195+ii*390
   out.paste(im,(X,Y));ImageDraw.Draw(out).text((X+6,Y+174),tags[j],fill='white')
 out.save(stem+'.png')
if __name__=='__main__':
 sheet('c2-runs','20261221_0048',0,'known',154)
 sheet('c2-runs','20261221_0412',0,'slow',65)
 d='ccor2img-scans';stamp='20261220_2245';r=json.load(open(d+'/'+stamp+'.json'))
 k=next(j for j,a in enumerate(r['tracks']) if a['hits']>=2 and a['fit_rms']<1.25)
 sheet(d,stamp,k,'edge',116)
