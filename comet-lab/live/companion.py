"""Track-aligned searches for another source sharing the reported object's motion.
Score each source by the lesser of its interleaved half-stack sums.
Use the best such score anywhere off target for each randomly permuted order.
"""
from fitssearch import *
def align(z,path,order,r):
    out=[]
    for a,point in zip(z,path[order]):
        x,y=point
        x0,y0=int(round(x)),int(round(y))
        b=np.pad(a[max(y0-r-3,0):y0+r+4,max(x0-r-3,0):x0+r+4],((max(r+3-y0,0),max(0,y0+r+4-a.shape[0])),(max(r+3-x0,0),max(0,x0+r+4-a.shape[1]))))
        out.append(cv2.getRectSubPix(b,(2*r+1,2*r+1),(r+3.+x-x0,r+3.+y-y0)))
    a=np.clip(np.stack(out),-3,4.75)
    return a
def combine(cube):
    h=cube[::2].sum(axis=0)
    k=cube[1::2].sum(axis=0)
    return np.minimum(h,k)
def experiment(name,z,path,r=100):
    rng=np.random.default_rng(1707)
    n=len(path)
    data=align(z,path,np.arange(n),r)
    score=combine(data)
    y,x=np.ogrid[-r:r+1,-r:r+1]
    valid=((x*x+y*y)>10**2)&(np.count_nonzero(data,axis=0)>=int(.86*n))
    centre=(x*x+y*y)<=4**2
    peaks=score==cv2.dilate(score,np.ones((9,9),np.uint8))
    def top(mask):
        idx=np.where(mask)
        k=np.argmax(score[idx]);b,a=idx[0][k],idx[1][k]
        light=data[:,b,a]
        return dict(dx=int(a-r),dy=int(b-r),score=float(score[b,a]),halves=[float(light[::2].sum()),float(light[1::2].sum())],light=light.round(2).tolist())
    m=valid&peaks
    alt=[]
    for i in range(6):
        cand=top(m);alt.append(cand)
        m=m&(((x-cand['dx'])**2+(y-cand['dy'])**2)>10**2)
    primary=top(centre)
    scores=[]
    for j in range(199):
        ctrl=align(z,path,rng.permutation(n),r)
        scores.append(float(np.max(combine(ctrl)[valid])))
    for rec in [primary,*alt]:
        rec['equal_or_higher']=int(np.sum(np.array(scores)>=rec['score']))
    print(name,'primary',primary,'best alternative',alt[0],np.percentile(scores,[50,95,99]),flush=True)
    report=dict(path=path.tolist(),primary=primary,alternates=alt,shuffled_max=scores)
    Path('check-'+name+'.json').write_text(json.dumps(report,indent=1))
    # display a mean clipped stack and both independent time subsets for review
    images=[]
    for b in [data,data[::2],data[1::2]]:
        val=np.sum(b,0)/np.sqrt(len(b))
        images.append(cv2.resize(np.clip(val*34+85,0,255).astype('uint8'),(340,340)))
    cv2.imwrite('stack-'+name+'.png',np.hstack(images))
    np.save('resid-'+name+'.npy',data)
if __name__=='__main__':
    dat=np.load('fitscrop.npz')
    a,t=dat['arr'],dat['t']
    # Estimate a straight line from the five prior CCOR2 report coordinates
    ref=np.array([[811,1300],[812,1295],[813,1288],[813,1282],[814,1277]])
    poly=np.polyfit(t[16:21],ref,1)
    path=t[:,None]*poly[0]+poly[1]-[400,1010]
    experiment('ccor2',norm(a,len(a))[10:],path[10:])
    fs=sorted(p for p in Path('c2').glob('*.png') if '20261221_0048'<=p.name[:13]<='20261221_0424')
    t=np.array([timestamp(p)-timestamp(fs[0]) for p in fs])
    # Smooth a reference using measured C2 fits at two overlapping windows.
    data={}
    for q in ['0048','0212']:
        b=json.loads(Path('c2-runs/20261221_'+q+'.json').read_text())
        for f,p in zip(b['frames'],b['tracks'][0]['observed']):
            if p:data[timestamp(Path(f))-timestamp(fs[0])]=p
    poly=np.polyfit(list(data.keys()),np.array(list(data.values())),2)
    path=t[:,None]**2*poly[0]+t[:,None]*poly[1]+poly[2]
    a=np.stack([read(f) for f in fs]);sky=np.median(a,axis=0)
    z=np.stack([filt(im,sky,False) for im in a])
    experiment('c2',z,path)
    np.savez('sheets.npz',z=z[:,640:1010,:300],path=path,names=[p.name for p in fs])
