"""Follow-up on known practice cases. This experiment is NOT the original blind run.
Select sustained inbound paths across the entire image. No reference coordinates.
Use a smaller central mask on the wider camera and a larger PSF kernel.
"""
import numpy as np, cv2
import time, json
from pathlib import Path
from scipy.spatial import cKDTree
from tracker import MASK,blur,load_fit,digest
from PIL import Image

def camera(d):
    im=np.asarray(Image.open(d/'fit/000.gif').convert('RGB'),float)
    return 3 if im[:,:,2].mean()>im[:,:,0].mean() else 2

def filt(im,sky,cam):
    y,x=np.ogrid[:1024,:1024]
    mask=MASK if cam==2 else MASK|(((x-512)**2+(y-512)**2)>(110**2))&(((x-512)**2+(y-512)**2)<(190**2))
    if cam==3:
        # The opaque C3 support strut runs diagonally to the top right in these files.
        mask=mask & ~((x>512)&(y<536)&(np.abs(x+y-1036)<65))
    diff=im-sky
    # Limit the influence of isolated hot pixels before smoothing.
    lo=cv2.medianBlur(diff,3)
    diff=np.minimum(diff,lo+38)
    h=blur(diff,1.38)-blur(diff,5.)
    h[~mask]=0.
    noise=max(float(np.percentile(abs(h[::4,::4]),70)),.66)
    sigma=np.sqrt(np.maximum(cv2.boxFilter(np.minimum(h*h,(noise*3.)**2),-1,(49,49)),noise**2))
    return h/sigma

def measure(z,t,p,v,r=2):
    # Refine each candidate on a tiny PSF patch and assess positional scatter.
    vals=[]
    positions=[]
    for im,m in zip(z,t):
        xy=p+v*m
        x,y=np.rint(xy).astype(int)
        if min(x,y)<5 or max(x,y)>1018:
            positions.append(xy)
            vals.append(0.)
            continue
        patch=im[y-4:y+5,x-4:x+5]
        j,i=np.unravel_index(np.argmax(patch[4-r:5+r,4-r:5+r]),(2*r+1,2*r+1))
        j+=4-r;i+=4-r
        val=float(patch[j,i])
        yy,xx=np.ogrid[:9,:9]
        w=np.maximum(0,patch-max(.3*val,.9))*np.exp(-((yy-j)**2+(xx-i)**2)/4)
        if w.sum()>0:
            positions.append([x-4+(w*xx).sum()/w.sum(),y-4+(w*yy).sum()/w.sum()])
        else:positions.append(xy)
        vals.append(val)
    return np.array(positions),np.array(vals)

def sensitive(z,t,cam):
    high=np.array([cv2.dilate(im,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(3,3))) for im in z])
    seeds=[]
    for im in z:
        y,x=np.where((im==cv2.dilate(im,np.ones((5,5),np.uint8))) & (im>2.15))
        best=np.argsort(-im[y,x])[:2600]
        seeds.append(np.array([x[best],y[best]]).T.astype(float))
    proposals=[]
    tests=0
    for i in range(len(z)-1):
        for j in range(i+1,len(z)):
            dt=t[j]-t[i]
            if dt<.45*t[-1]:continue
            pair=cKDTree(seeds[i]).sparse_distance_matrix(cKDTree(seeds[j]),dt*(.34 if cam==3 else 1.55),output_type='coo_matrix')
            a=seeds[i][pair.row]
            v=(seeds[j][pair.col]-a)/dt
            speed=pair.data/dt
            solar=512-a
            # Physically motivated prior for inbound sungrazers. Misses outbound objects.
            ok=(speed>(.072 if cam==3 else .32)) & (np.sum(solar*v,axis=1)>.60*speed*np.linalg.norm(solar,axis=1))
            v=v[ok]
            p=a[ok]-v*t[i]
            good=np.all((p>3)&(p<1020)&(p+v*t[-1]>3)&(p+v*t[-1]<1020),axis=1)
            p,v=p[good],v[good]
            tests+=len(p)
            if not len(p):continue
            samples=[]
            for im,tm in zip(high,t):
                x,y=np.rint(p+v*tm).astype(np.int32).T
                samples.append(im[y,x])
            vals=np.stack(samples)
            scores=np.clip(vals,-2,4.5).mean(0)+1.4*np.mean(vals>=1.55,axis=0)+.4*np.min(np.clip(vals,-2,3),axis=0)
            k=np.argsort(-scores)[:85]
            proposals.extend([(scores[g],p[g],v[g]) for g in k])
    seen=set(); out=[]
    for _,p,v in sorted(proposals,key=lambda q:-q[0]):
        k=tuple(np.rint(np.r_[p,p+v*t[-1]]/2).astype(int))
        if k in seen:continue
        seen.add(k)
        for it in range(2):
            pos,vals=measure(z,t,p,v)
            hit=vals>=(1.4 if cam==3 else 1.9)
            if hit.sum()<max(4,int(np.ceil(.65*len(z)))):break
            p,v=np.linalg.lstsq(np.stack([np.ones_like(t),t],1)[hit],pos[hit],rcond=None)[0]
        else:
            if np.linalg.norm(v)<(.072 if cam==3 else .32):continue
            if v@(512-p)<.6*np.linalg.norm(v)*np.linalg.norm(512-p):continue
            xy=p+v*t[:,None]
            rms=float(np.sqrt(np.mean(np.sum((pos[hit]-xy[hit])**2,axis=1))))
            if rms>1.55:continue
            light=np.array([cv2.getRectSubPix(f,(1,1),tuple(pt.astype(float)))[0,0] for f,pt in zip(z,xy)])
            score=float(np.clip(light,-2,5).mean()+1.75*np.mean(light>1.45)+.38*np.min(np.clip(light,-2,3))-1.4*rms)
            out.append(dict(origin=p.tolist(),velocity=v.tolist(),fit_rms=rms,score=score,support=int(hit.sum())))
    best=[]
    for a in sorted(out,key=lambda a:-a['score']):
        if any(np.linalg.norm(np.subtract(a['origin'],b['origin']))<6 for b in best):continue
        best.append(a)
        if len(best)==10:break
    return best,tests

def go(d,out):
    c,t=load_fit(d)
    n=len(c); cam=camera(d)
    sky=np.median(c,axis=0)
    z=np.stack([filt(im,sky,cam) for im in c])
    tracks,tests=sensitive(z,t[:n],cam)
    for a in tracks:a['predictions']=(a['origin']+t[:,None]*a['velocity']).round(4).tolist()
    out.parent.mkdir(exist_ok=True,parents=True)
    out.write_text(json.dumps(dict(fit=n,minutes=t.tolist(),algorithm_sha256=digest(Path(__file__).read_bytes()),
        plan_sha256=digest((d/'plan.json').read_bytes()),stats=dict(tested=tests),tracks=tracks),indent=2))
    print(d.name,tests,[(round(a['score'],2),np.round(a['origin'],1).tolist()) for a in tracks[:4]],flush=True)
if __name__=='__main__':
    import sys
    for code in sys.argv[1:] or 'ABCDEF':
        go(Path('batches')/code,Path('sensitive',code+'.json'))
