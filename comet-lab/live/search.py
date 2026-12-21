"""Run full usable field search in overlapping windows, with later frames withheld per window.
Time in minutes, pixels from top-left of C2/NOAA display files. NOAA analysis cutout offset (90,90).
"""
from pathlib import Path
import json,sys,time
import datetime as dt
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import tracker as tr
from PIL import Image
def timestamp(f):
 return (dt.datetime.strptime(f.name[:13],'%Y%m%d_%H%M')-dt.datetime(2026,12,20)).total_seconds()/60
def read(f):
 if 'ccor' in f.name:
  im=cv2.imread(str(f),0)
  assert im.shape[0]>=1114
  a=im[90:1114,90:1114].astype(np.float32)
 else:
  im=Image.open(f)
  assert im.size==(1024,1024)
  a=np.asarray(im,dtype='float32') if im.mode=='P' else np.array(im.convert('RGB'),dtype='float32').sum(2)*.33
 return a
def filt(im,sky,cc):
 a=im-sky
 # Prevent single hot pixels dominating the smoothed residual.
 a=np.minimum(a,cv2.medianBlur(a,3)+(45 if not cc else 40))
 h=tr.blur(a,1.08)-tr.blur(a,4.2)
 y,x=np.ogrid[:1024,:1024]
 if cc:
  rad=(x-512)**2+(y-512)**2
  ok=(rad<460**2)&(rad>110**2)&(sky>1)
 else:
  ok=((x-512)**2+(y-517)**2>199**2)&(sky<245)&(sky>2)&~((y>977)&(x<380))
 h[~ok]=0
 sigma=np.maximum(cv2.boxFilter(np.minimum(h*h,12**2),-1,(45,45)),.60**2)**.5
 h=h/sigma
 h[:6]=h[-6:]=h[:,:6]=h[:,-6:]=0
 return h
def run(fs):
 n=9
 t=np.array([timestamp(p) for p in fs]);t-=t[0]
 cube=np.stack([read(p) for p in fs[:n]])
 cc='ccor' in fs[0].name
 y,x=np.ogrid[:1024,:1024]
 tr.MASK=((x-512)**2+(y-512)**2>110**2) if cc else (((x-512)**2+(y-517)**2>199**2)&~((y>977)&(x<380)))
 sky=np.median(cube,axis=0)
 z=np.stack([filt(im,sky,cc) for im in cube])
 tracks,stats=tr.find(z,t[:n])
 for a in tracks:
  xy=a['origin']+a['velocity']*t[:,None]
  a['path']=xy.round(3).tolist()
 future=[filt(read(p),sky,cc) for p in fs[n:]]
 for a in tracks:
  peaks=[tr.centroid(g,q,3.6) for g,q in zip(future,a['path'][n:])]
  a['checks']=[(None if q is None else q.round(3).tolist(),round(amp,3)) for q,amp in peaks]
  a['hits']=sum(q is not None and amp>=3 and np.linalg.norm(q-pt)<3.7 for (q,amp),pt in zip(peaks,a['path'][n:]))
  a['hits']=int(a['hits'])
 return dict(frames=[p.name for p in fs],times=t.tolist(),stats=stats,tracks=tracks)
def scan(name):
 dest=Path(name+('-runs' if name=='c2' else '-scans'));dest.mkdir(exist_ok=True)
 fs=sorted(Path(name).glob('*.*'))
 print('Start',name,len(fs),fs[-1],flush=True)
 starts=sorted(set(list(range(len(fs)-12,-1,-5))+[0]),reverse=True)
 for start in starts:
  batch=fs[start:start+12]
  p=dest/(batch[0].stem[:13]+'.json')
  if p.exists() and 'NaN' not in p.read_text():continue
  r=run(batch)
  p.write_text(json.dumps(r,indent=1))
  print(p.stem,len(r['tracks']),[(np.round(a['origin']).astype(int).tolist(),np.round(a['velocity'],3).tolist(),round(a['score'],2),a['hits']) for j,a in enumerate(r['tracks']) if a['hits']>=2 or j==0],flush=True)
if __name__=='__main__':
 for name in sys.argv[1:]:scan(name)
