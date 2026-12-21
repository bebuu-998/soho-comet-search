from search import *
from deep import measure
def test():
 f=sorted(Path('c2').glob('*.png'))
 d=np.load('sheets.npz')
 ids=[p.name for p in f]
 t0=ids.index(d['names'][0])
 t1=ids.index(d['names'][-1])
 t=np.array([timestamp(p)-timestamp(f[t0]) for p in f])
 par=np.polyfit(t[t0:t1+1],d['path'],2)
 intended=t[:,None]**2*par[0]+t[:,None]*par[1]+par[2]
 offset=json.load(open('check-c2.json'))['alternates'][0]
 archive={}
 for nm,idx in [('earlier',np.arange(t0-7,t0)),('later',np.arange(t1+1,t1+8))]:
  ims=np.stack([read(f[j]) for j in idx])
  sky=np.median(ims,0)
  z=np.stack([filt(im,sky,False) for im in ims])
  path=intended[idx]+np.array([offset['dx'],offset['dy']])
  strength=[float(cv2.getRectSubPix(a,(1,1),tuple(p))[0,0]) for p,a in zip(path,z)]
  print(nm,path.round(1),np.round(strength,2))
  archive[nm]=dict(files=[ids[j] for j in idx],predicted=path.tolist(),response=strength)
 Path('external-window.json').write_text(json.dumps(archive,indent=1))
if __name__=='__main__': test()
