from pathlib import Path
import cv2, numpy as np, json, subprocess, imageio_ffmpeg as ff, itertools, zipfile
folder=Path('../outputs')
video=folder/'SOHO-72-Minutes-40s.mp4'
log=subprocess.run([ff.get_ffmpeg_exe(),'-hide_banner','-i',str(video)],capture_output=True,encoding='utf-8').stderr
print(log)
assert '00:00:40.00' in log and 'Audio:' not in log and 'Video: h264' in log and 'yuv420p' in log
movie=cv2.VideoCapture(str(video))
assert movie.get(cv2.CAP_PROP_FPS)==30
shots=[0,93,143,226,244,279,297,374,453,493,517,550,568,665,767,821,863,899,916,948,975,1052,1102,1188]
joints=[67,115,184,220,224,264,343,412,482,572,713,794,884,904,924,944,964,984,1066,1105,1139]
frames={s+j for s in joints for j in range(-4,5)}
thumbs={}
track=json.loads(Path('media/tracks.json').read_text())
assert [r['nearby'] for r in track]==[True]*5+[False]*3
loss=[]
prev=None
matches=[]; filters=[]; rings=[]
coords=np.array([v['peak'] for v in track[:5]])
dists=np.linalg.norm(coords-512,axis=1)
assert (np.diff(coords[:,0])>0).all() and (np.diff(coords[:,1])<0).all()
assert (np.diff(dists)<0).all() and np.array_equal(coords[-1]-coords[0],np.array([21,-56]))
print('Image radii',dists.round(1))
def move(x,y,t):
 p=max(0,min(1,(t-x)/(y-x)))
 return p*p*p*(10+p*(-15+6*p))
def arrive(x,y,t):
 p=max(0,min(1,(t-x)/(y-x)))
 return (1-np.exp(-4.5*p))/(1-np.exp(-4.5))
nb=0
while True:
 ok,f=movie.read()
 if not ok:break
 assert f.shape==(1350,1080,3)
 gray=cv2.resize(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(270,338),interpolation=cv2.INTER_AREA)
 assert gray.std()>6,nb
 if prev is not None: loss.append(cv2.absdiff(gray,prev).mean())
 prev=gray
 if nb in shots or nb in frames:thumbs[nb]=cv2.resize(f,(432,540),interpolation=cv2.INTER_AREA)
 if 482<=nb<572:
  i=(nb-482)//18
  s=7.48*1.079
  mx,my=track[i]['peak']
  x,y=round(540+(mx+.5-91)*s),round(682+(my+.5-887)*s)
  patch=f[y-5:y+6,x-76:x-31]
  matches.append(int(((patch[:,:,2]>210)&(patch[:,:,1]<180)&(patch[:,:,0]<130)).sum()))
  assert matches[-1]>125,(nb,matches[-1])
 if 884<=nb<984:
  t=nb-884
  mx,my=coords[t//20]
  for j in range(3):
   a=arrive(-10+j*4,18+j*4,t)
   x=round(62+j*325+(mx+.5-70)*306/40)
   y=round(355+140*(1-a)-14*move(-12,107,t)+(my+.5-841)*306/40)
   x+=46 if mx<90 else -46
   patch=f[y-4:y+5,x-10:x+11,:]
   if j!=2:
    n=((patch[:,:,2]>205)&(patch[:,:,1]<185)&(patch[:,:,0]<145)).sum()
   else:
    n=((patch[:,:,2]>195)&(patch[:,:,1]>175)&(patch[:,:,0]>142)).sum()
   assert n>=50,(nb,j,n)
   filters.append(int(n))
 if 1030<=nb<1200:
  t=nb-984
  p=move(82,161,t)
  scale=11.65*(1.604/11.65)**p*1.038**(t/216)*.897**move(121,235,t)
  r=19-13.3*p
  for mx,my in coords:
   x=540-421*p+(mx+.5-90)*scale
   y=1350-643*(120/643)**p+(my+.5-884.5)*scale
   ang=np.arange(50)*np.pi/25
   px=np.int32(x+r*np.cos(ang))
   py=np.int32(y+r*np.sin(ang))
   n=np.sum((f[py,px,2]>177)&(f[py,px,1]>154)&(f[py,px,0]>120))
   assert n>20,(nb,n,x,y)
   rings.append(int(n))
 nb+=1
assert nb==1200
print('Validated filter pointers',len(filters),'projected positions',len(rings))
print('Decoded frames',nb,'checked pointer frames',len(matches),'mean change',round(np.mean(loss),3),'longest near-still',max(len(list(g)) if a else 0 for a,g in itertools.groupby(np.array(loss)<.02)))
print('Large cuts',[(int(t)+1,round(float(loss[t]),1)) for t in np.argsort(loss)[-12:]])
def sheet(groups,width,h,filename):
 a=np.full((len(groups)*(h+4)+4,len(groups[0])*(width+4)+4,3),32,dtype=np.uint8)
 for i,row in enumerate(groups):
  for j,t in enumerate(row):
   y,x=i*(h+4)+4,j*(width+4)+4
   a[y:y+h,x:x+width]=cv2.resize(thumbs[t],(width,h),interpolation=cv2.INTER_AREA)
 cv2.imwrite(filename,a,[cv2.IMWRITE_JPEG_QUALITY,96])
sheet([shots[j:j+6] for j in range(0,len(shots),6)],216,270,'out/screening40.jpg')
sheet([shots[j:j+3] for j in range(0,len(shots),3)],432,540,'out/Story40.jpg')
sheet([list(range(j-4,j+5)) for j in joints],100,125,'out/joins40.jpg')
with zipfile.ZipFile(folder/'SOHO-72-Minutes-Notes.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
 for p in ('READ-ME40.md','BRIEF40.md','BEATS40.md','CREDITS.md','out/Story40.jpg','media/tracks.json','media/index.json','../comet-lab/live/NOTES.md','../outputs/SOHO-weak-track.csv'):
  z.write(p,Path(p).name)
 for i,r in enumerate(track):
  z.write(Path('../comet-lab/live/c2')/r['file'],'C2/'+r['file'])
  z.write(Path('media')/('field'+str(i)+'.png'),'Residuals/'+r['file'])
print('Files ready')
