"""Position-blind image-only motion search for the LASCO training sequences.
All coordinates are zero-based pixel centres measured from upper left.
No ephemerides, comet IDs, solutions or future frames are inputs.
"""
import cv2, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from io import BytesIO
import hashlib, json, time
from pathlib import Path

cv2.setNumThreads(2)
def digest(b): return hashlib.sha256(b).hexdigest()

def decode(b):
    with Image.open(BytesIO(b)) as image:
        if image.size != (1024,1024): raise ValueError(f'Expected a 1024 square, got {image.size}')
        # Decode the GIF palette first. Palette indices themselves are not intensities.
        a=np.asarray(image.convert('RGB')).astype('float32')
    return a.max(2)*.65 + a.sum(2)*.35

def blur(x,sig): return cv2.GaussianBlur(x,(0,0),sig)
def field():
    y,x=np.mgrid[:1024,:1024]
    return ((x-512)**2+(y-512)**2>181**2) & (x>3)&(x<1020)&(y>3)&(y<1020)&~((y>=970)&(x<475))&~((y>920)&(x>880))
MASK=field()

def residual(frame,sky):
    a=frame-sky
    # Subtract broad corona structure and smooth on the size scale of the PSF.
    h=blur(a,1.05)-blur(a,4.4)
    h[~MASK]=0
    # Floor for quantized intensity levels in these display GIFs.
    sigma=max(.92,float(np.percentile(abs(h[::4,::4]),70)))
    energy=np.minimum(h**2,(sigma*4)**2)
    scale=np.sqrt(np.maximum(cv2.boxFilter(energy,-1,(49,49)),sigma**2))
    return h/scale

def features(cube):
    sky=np.median(cube,axis=0)
    return np.array([residual(a,sky) for a in cube]),sky

def points(im):
    peak=(im>=cv2.dilate(im,np.ones((5,5),np.uint8))) & (im>3.25)
    y,x=np.nonzero(peak)
    k=np.argsort(-im[y,x],kind='stable')[:800]
    return np.stack((x[k],y[k]),1).astype(float)

def motion_ok(v):
    # Reject near-stationary defects, and the bulk, nearly horizontal star drift.
    mag=np.linalg.norm(v,axis=-1)
    return (mag>=.032)&(mag<=1.9)&((np.abs(v[...,1])>.065)|(mag>.31)|(v[...,0]<0))

def proposals(z,t):
    """Two peak seeds propose a velocity. Test their whole track across ALL fit frames."""
    ps=[points(f) for f in z]
    fieldmax=[cv2.dilate(f,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))) for f in z]
    n=len(z)
    survivors=[]
    total=0
    for i in range(n-1):
        for j in range(i+1,n):
            dt=t[j]-t[i]
            if dt<(t[-1]-t[0])*.38 or not len(ps[i]) or not len(ps[j]): continue
            links=cKDTree(ps[i]).sparse_distance_matrix(cKDTree(ps[j]),dt*1.9,output_type='coo_matrix')
            start=ps[i][links.row]
            v=(ps[j][links.col]-start)/dt
            ok=motion_ok(v)
            v=v[ok]
            start=start[ok]-t[i]*v
            total+=len(start)
            if not len(start):continue
            # A single cosmic ray cannot dominate the travel score.
            scores=[]
            for f,m in zip(fieldmax,t):
                x,y=np.rint(start+v*m).astype(np.int32).T
                a=f[y.clip(0,1023),x.clip(0,1023)]
                a[(x<0)|(y<0)|(x>=1024)|(y>=1024)]=0
                scores.append(a)
            scores=np.stack(scores)
            hits=(scores>=3).sum(axis=0)
            robust=np.minimum(scores,14).sum(axis=0)+hits*3
            k=np.flatnonzero(hits>=max(4,int(np.ceil(.6*n))))
            k=k[np.argsort(-robust[k])[:100]]
            survivors.extend([(robust[a],start[a],v[a]) for a in k])
    # Combine seeds that represent the same motion.
    keep=[]
    seen=set()
    for s,p,v in sorted(survivors,key=lambda item:-item[0]):
        key=tuple(np.rint(np.r_[p,p+v*t[-1]]/3).astype(int))
        if key in seen: continue
        keep.append((p,v))
        seen.add(key)
        if len(keep)>=180:break
    return keep,dict(seeds=[len(a) for a in ps],tested=total,refined=len(keep))

def centroid(im,pt,r=3.15):
    """Locate an actual peak within a fixed aperture. Never move a forecast."""
    x,y=pt
    ix,iy=round(x),round(y)
    if min(ix,iy)<5 or max(ix,iy)>1018:return None,0.
    patch=im[iy-4:iy+5,ix-4:ix+5]
    yy,xx=np.ogrid[iy-4:iy+5,ix-4:ix+5]
    a=np.where((xx-x)**2+(yy-y)**2<=r*r,patch,-1.)
    j,k=np.unravel_index(np.argmax(a),a.shape)
    peak=float(a[j,k])
    if peak<2.65:return None,peak
    x1=ix+k-4
    y1=iy+j-4
    sub=im[y1-2:y1+3,x1-2:x1+3]
    Y,X=np.ogrid[-2:3,-2:3]
    w=np.maximum(0.,sub-max(peak*.24,1.2))
    w[(X*X+Y*Y)>5]=0
    pos=np.array([x1+(w*X).sum()/w.sum(),y1+(w*Y).sum()/w.sum()])
    return pos,peak

def stack(z,xy,r=12):
    """Sample each image along a continuous track with bilinear interpolation."""
    return np.array([cv2.getRectSubPix(f,(2*r+1,2*r+1),tuple(map(float,p)))
        if min(p)>0 and max(p)<1023 else np.zeros((2*r+1,2*r+1),np.float32)
        for f,p in zip(z,xy)])

def fit_one(z,t,p,v):
    design=np.stack([np.ones_like(t),t],axis=1)
    for it in range(3):
        xy=p+v*t[:,None]
        peak=[centroid(im,m,3.2 if it==0 else 2.6) for im,m in zip(z,xy)]
        use=np.array([a is not None for a,b in peak])
        if use.sum()<max(4,int(np.ceil(len(t)*.6))):return
        found=np.array([a for a,b in peak if a is not None])
        p,v=np.linalg.lstsq(design[use],found,rcond=None)[0]
    if not motion_ok(v):return
    xy=p+v*t[:,None]
    rms=float(np.sqrt(np.mean(np.sum((xy[use]-found)**2,axis=1))))
    if rms>1.85:return
    # Clipped shift-and-stack. Measure coherent signal at the predicted centre.
    cube=stack(z,xy,5)
    clipped=np.clip(cube,-4,15)
    centre=clipped[:,5,5]
    support=int((centre>2.25).sum())
    if support<max(4,int(np.ceil(len(t)*.6))):return
    # Reward sustained light. A track through several unrelated hot pixels
    # typically has a gap, or a disjoint path, or severe brightness jumps.
    good=centre>2.25
    valid=np.array([MASK[int(round(y)),int(round(x))] if 0<x<1023 and 0<y<1023 else False for x,y in xy])
    miss=int((valid & ~good).sum())
    inside=good.nonzero()[0]
    gaps=int(inside[-1]-inside[0]+1-support)
    step=np.diff(np.log(np.maximum(1.0,centre[valid])))
    flicker=np.median(abs(step)) if len(step) else 0.
    strength=float(np.log1p(np.clip(centre[valid],0,12)).mean()*4 + 6*support/len(z)
                   -2.8*rms-2*gaps-1.5*miss-1.7*flicker)
    return dict(origin=p.tolist(),velocity=v.tolist(),score=round(strength,5),fit_rms=round(rms,4),
        support=support,stack_centre=round(float(centre.mean()),4),
        observed=[None if a is None else a.round(3).tolist() for a,b in peak],
        fit_centres=centre.round(3).tolist())

def find(z,t):
    t=np.array(t,dtype=float)
    if len(z)!=len(t) or len(t)<5 or np.any(np.diff(t)<=0) or t[0]!=0:raise ValueError('Need >=5 exposures with increasing elapsed minutes from zero')
    prop,stats=proposals(z,t)
    tracks=[]
    for p,v in prop:
        candidate=fit_one(z,t,p,v)
        if candidate:tracks.append(candidate)
    chosen=[]
    for a in sorted(tracks,key=lambda a:-a['score']):
        def path(c):return np.add(c['origin'],t[:,None]*c['velocity'])
        if any(np.median(np.linalg.norm(path(a)-path(b),axis=1))<4 for b in chosen):continue
        chosen.append(a)
    return chosen[:10],stats

def load_fit(d):
    plan=json.loads((d/'plan.json').read_text())
    t=np.array(plan['mins'],dtype=float)
    n=plan['fit']
    if len(t)<=n or np.any(np.diff(t)<=0): raise ValueError('Bad forecast times')
    raw=[(d/'fit'/f'{i:03}.gif').read_bytes() for i in range(n)]
    if [digest(b) for b in raw]!=plan['hashes'] or len(set(raw))!=n:raise ValueError('Training data missing, duplicated or changed')
    return np.stack([decode(b) for b in raw]),t

def freeze(d,out):
    tic=time.perf_counter()
    cube,t=load_fit(d)
    n=len(cube)
    z,_=features(cube)
    tracks,stats=find(z,t[:n])
    for a in tracks:
        a['predictions']=(a['origin']+t[:,None]*a['velocity']).round(4).tolist()
    record=dict(fit=n,minutes=t.tolist(),algorithm_sha256=digest(Path(__file__).read_bytes()),
        plan_sha256=digest((d/'plan.json').read_bytes()),stats=stats,tracks=tracks)
    out.parent.mkdir(exist_ok=True,parents=True)
    payload=json.dumps(record,indent=2).encode()
    with out.open('xb') as f:f.write(payload)
    print(d.name,round(time.perf_counter()-tic,2),'s',stats,'tracks',len(tracks),digest(payload),flush=True)
    for i,a in enumerate(tracks[:3]):
        print('  ',i+1,'score',a['score'],'support',a['support'],'rms',a['fit_rms'],'v',np.round(a['velocity'],3),'future',a['predictions'][n:],flush=True)

if __name__=='__main__':
    import sys
    for code in sys.argv[1:]:
        freeze(Path('batches')/code,Path('locked')/(code+'.json'))
