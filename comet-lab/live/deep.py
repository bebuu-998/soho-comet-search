"""Targeted faint-track scan. A grid of trial velocities, no bright point seeds.
Estimate a track for each fit window without the four subsequent exposures.
Confirm only on those later frames, retain multiple hypotheses and a time-scrambled control.
"""
from search import *
def dense(z,t,xx,yy,vx,vy):
    # clip impulsive events before combining subsampled images on a velocity grid
    y,x=yy,xx
    ts=t-t[len(t)//2]
    fields=[np.pad(cv2.resize(np.clip(a,-3.2,4.6),(a.shape[1]//2,a.shape[0]//2),interpolation=cv2.INTER_AREA),100) for a in z]
    # co-moving intensity at each possible reference pixel
    w,h=x[1]-x[0],y[1]-y[0]
    results=[]
    power=np.zeros((h//2,w//2),np.float32)
    best=np.full_like(power,-np.inf)
    X=np.zeros_like(power);Y=np.zeros_like(power)
    for u in vx:
        ix=np.rint(u*ts*.5).astype(int)+100+x[0]//2
        for v in vy:
            iy=np.rint(v*ts*.5).astype(int)+100+y[0]//2
            power.fill(0)
            for a,i,j in zip(fields,ix,iy):power+=a[j:j+h//2,i:i+w//2]
            mask=power>best
            X[mask]=u;Y[mask]=v;np.maximum(power,best,out=best)
    ry,rx=np.where(best==cv2.dilate(best,np.ones((9,9),np.uint8)))
    pick=np.argsort(-best[ry,rx])[:100]
    x0=rx[pick];y0=ry[pick]
    for i,j in zip(x0,y0):
        vel=np.array([X[j,i],Y[j,i]],float)
        p=np.array([x[0]+2*i+.5,y[0]+2*j+.5])-vel*t[len(t)//2]
        results.append((float(best[j,i]),p,vel))
    return results
def measure(z,t,p,v):
    locs=p+t[:,None]*v
    raw=np.array([cv2.getRectSubPix(a,(1,1),tuple(q))[0,0] if min(q)>=3 and q[0]<a.shape[1]-4 and q[1]<a.shape[0]-4 else 0 for a,q in zip(z,locs)])
    return raw
def refine(z,t,lst):
    # Re-evaluate candidate paths at native resolution. Adjust alignment with training data only.
    from scipy.optimize import minimize
    s=t[-1]
    records=[]
    for val,p,v in lst[:36]:
        def F(par):
            f=measure(z,t,p+par[:2],v+par[2:]/s)
            return -np.clip(f,-3.,5).sum()
        res=minimize(F,np.zeros(4),method='Powell',bounds=[(-2.1,2.1)]*2+[(-4.,4.)]*2,
                       options={'xtol':.16,'ftol':.001,'maxiter':4})
        a=p+res.x[:2];b=v+res.x[2:]/s
        values=measure(z,t,a,b)
        records.append(dict(coarse=round(val,3),score=round(float(-res.fun),3),start=a.round(3).tolist(),v=b.round(5).tolist(),light=values.round(3).tolist()))
    return sorted(records,key=lambda r:-r['score'])
def check(z,t,entries):
    for a in entries:
        b=measure(z,t,np.array(a['start']),np.array(a['v']))
        a['future']=b.round(3).tolist()
        a['confirmation']=round(float(np.clip(b,-3,5).sum()),3)
        a['good']=int((b>1.7).sum())
def scanC2():
    out=Path('faint');out.mkdir(exist_ok=True)
    fs=sorted(Path('c2').glob('*png'))
    for idx in sorted(set([0]+list(range(len(fs)-15,-1,-5))),reverse=True):
        window=fs[idx:idx+15];f=out/(window[0].name[:13]+'.json')
        if f.exists():continue
        t=np.array([timestamp(p) for p in window]);t-=t[0]
        n=11
        cube=np.stack([read(p) for p in window[:n]])
        sky=np.median(cube,axis=0)
        z=np.stack([filt(a,sky,False) for a in cube])
        args=((0,442),(402,1024),np.arange(-.02,.79,.04),np.arange(-1.23,-.38,.04))
        lst=dense(z,t[:n],*args)
        cand=refine(z,t[:n],lst)
        later=[filt(read(p),sky,False) for p in window[n:]]
        check(later,t[n:],cand)
        # Matched time-shuffle control with identical sky, processing and trial velocities.
        perm=np.array([4,9,1,6,0,8,2,10,5,3,7])
        mix=z[perm]
        mock=refine(mix,t[:n],dense(mix,t[:n],*args))
        check(later,t[n:],mock)
        result=dict(start=idx,frames=[p.name for p in window],minutes=t.tolist(),fit=n,grid=[len(q) for q in args[-2:]],main=cand,shuffled=mock)
        f.write_text(json.dumps(result,indent=1))
        print(f.stem,[(r['start'],r['score'],r['confirmation'],r['good']) for r in cand if r==cand[0] or r['good']>=3],flush=True)
if __name__=='__main__':scanC2()
