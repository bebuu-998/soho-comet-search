"""Second pass on native SOLAR-1 L1a science data. Always display native FITS with upper-left origin after flipping axis 2."""
import warnings,json
warnings.filterwarnings('ignore',message="Invalid 'BLANK' keyword.*")
from astropy.io import fits
from deep import *
def getfits(fs,rect):
    x,y,w,h=rect
    arr=[];times=[]
    for p in fs:
        with fits.open(p) as hdul:
            a=hdul[1].data[::-1][y:y+h,x:x+w].copy()
            assert a.shape==(h,w)
            times.append(dt.datetime.fromisoformat(hdul[1].header['DATE-AVG']))
            a[~np.isfinite(a)]=0
            arr.append(a*1e12)
    return np.stack(arr),np.array([(t-times[0]).total_seconds()/60 for t in times])
def prep(a,sky):
    y=np.maximum(0,sky)
    ok=(a>0)&(sky>0)&(sky<5000.)
    x=np.where(ok,(a-sky)/np.sqrt(y+.1),0)
    x=np.clip(x,-2.,3.)
    sharp=tr.blur(x,1.2)-tr.blur(x,5.8)
    sig=np.sqrt(np.maximum(cv2.boxFilter(np.minimum(sharp**2,.38**2),-1,(35,35)),0))
    out=sharp/np.maximum(sig,.006)
    out[~cv2.erode(ok.astype('uint8'),np.ones((7,7),np.uint8)).astype(bool)]=0
    return out
def norm(c,n):
    sky=np.median(c[:n],0)
    return np.array([prep(a,sky) for a in c])
def main():
    fs=sorted(Path('ccor-fits').glob('*.fits'))
    assert len(fs)==24
    rect=(400,1010,650,720)
    arr,t=getfits(fs,rect)
    np.savez('fitscrop.npz',arr=arr,t=t)
    results=[]
    for idx in (0,4,8):
        tn=t[idx:idx+16]-t[idx]
        n=11
        z=norm(arr[idx:idx+16],n)
        args=((0,650),(0,720),np.arange(-.08,.28,.026),np.arange(-.54,-.14,.026))
        pick=refine(z[:n],tn[:n],dense(z[:n],tn[:n],*args))
        check(z[n:],tn[n:],pick)
        perm=np.array([4,9,1,6,0,8,2,10,5,3,7])
        zp=z[perm]
        mock=refine(zp,tn[:n],dense(zp,tn[:n],*args))
        check(z[n:],tn[n:],mock)
        results.append(dict(offset=rect[:2],times=tn.tolist(),start=idx,frames=[p.name for p in fs[idx:idx+16]],main=pick,shuffled=mock))
        for a in pick[:4]:
            print(fs[idx].name[18:27],np.round(np.add(rect[:2],a['start']),2),a['v'],round(a['score'],2),a['good'],round(a['confirmation'],2),flush=True)
    Path('fitstracks.json').write_text(json.dumps(results,indent=1))
if __name__=='__main__':main()
