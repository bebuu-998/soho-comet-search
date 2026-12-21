"""Retrospective noise diagnostic. This is conditional on a time range chosen after seeing the images."""
from search import *
from scipy.ndimage import maximum_filter
def run():
 r=json.loads(Path('weak-diagnostic.json').read_text())['positions']
 f=[Path('c2')/a[0] for a in r]
 raw=np.stack([read(a) for a in f])
 sky=np.median(raw,0)
 z=np.stack([filt(im,sky,False) for im in raw])
 positions=np.array([p[1] for p in r])
 m=np.array(json.load(open('alignment.json'))['transform'])
 out=[]
 for i,(im,pt) in enumerate(zip(z,positions)):
    y,x=np.where((cv2.dilate(im,np.ones((5,5),np.uint8))==im)&(im>=1.5))
    p=np.stack([x,y],axis=1)
    d=np.linalg.norm(p-pt,axis=1)
    j=np.argmin(d); near=p[j];amp=im[near[1],near[0]]
    out.append(dict(file=f[i].name,curve=pt.tolist(),corrected=(pt@m[:,:2].T+m[:,2]).tolist(),peak=near.tolist(),distance=float(d[j]),contrast=float(amp),nearby=bool(d[j]<3.25 and amp>2.5)))
 print('near peaks',[(a['file'][9:13],a['peak'],round(a['distance'],2),round(a['contrast'],1)) for a in out if a['nearby']],flush=True)
 # Scan a neighbourhood with a small grid of alternative endpoint offsets. Score the 
 # brightest track in every scramble just as in the true chronological window.
 n=13
 data=np.clip(z[1:14,:,:,] if z.ndim==3 else z[1:14],-3,4.75)
 refs=positions[1:14]
 t=np.array([timestamp(p) for p in f[1:14]])
 t=(t-t.mean())/np.ptp(t)*2
 off=np.array([[a,b] for a in range(-4,5,2) for b in range(-4,5,2)])
 # avoid discontinuities at field edges. Grid of offsets from (-60,-100) through (+130,+49)
 offset=np.rint(refs[None,:,:]+t[None,:,None]*off[:,None,:]).astype(int)
 masks=np.zeros((150,190),bool);y,x=np.ogrid[-100:50,-60:130]
 masks=(x*x+y*y>=10**2)
 # Primary and the alternative are separated by about 66 px in y so the primary is outside this grid.
 data=np.pad(data,((0,0),(0,35),(8,0)))
 def field(order):
    best=np.full((150,190),-100.,np.float32)
    for ids in offset:
        s=np.zeros_like(best)
        for j,(u,v) in zip(order,ids):s+=data[j,v-100:v+50,u-52:u+138]
        np.maximum(best,s,out=best)
    return best
 rng=np.random.default_rng(1415)
 h=field(np.arange(n))
 score=float(h[98:103,58:63].max())
 sample=[float(field(rng.permutation(n)).max()) for q in range(199)]
 unique=float(h[masks].max())
 print('C2 local profile',score,'best elsewhere',unique,'matched control',int(np.sum(np.array(sample)>=score)),np.percentile(sample,[50,95,99]),flush=True)
 Path('local-control.json').write_text(json.dumps(dict(frames=out,selected_score=score,elsewhere_max=unique,controls=sample,ge=int(np.sum(np.array(sample)>=score))),indent=1))
if __name__=='__main__':run()
