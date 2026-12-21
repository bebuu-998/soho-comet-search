"""Local controls. No reads from answer sheets, future images or authoritative catalogs."""
from pathlib import Path
import sys,json
import numpy as np
from tracker import features,find,load_fit
def scramble(code):
    cube,t=load_fit(Path('batches')/code)
    n=len(cube)
    z,sky=features(cube)
    rng=np.random.default_rng(20261221+ord(code))
    perm=rng.permutation(n)
    while abs(np.corrcoef(t[:n],t[perm])[0,1])>.35:perm=rng.permutation(n)
    tracks,stats=find(z[perm],t[:n])
    info=dict(order=perm.tolist(),tracks=len(tracks),best=tracks[0] if tracks else None)
    if tracks:
        info['best']['predictions']=(tracks[0]['origin']+t[:,None]*tracks[0]['velocity']).tolist()
    print(code,info['order'],len(tracks),tracks[0]['score'] if tracks else '-',flush=True)
    return info

def synthetic():
    # Reproducible moving PSF on a noisy synthetic sky, at an arbitrary angle.
    rng=np.random.default_rng(4931)
    t=np.array([0,12,24,42,60,72,96,108,120])
    stars=rng.integers(40,960,(180,2))
    def add(frame,x,y,amp):
        i,j=round(x),round(y)
        yy,xx=np.ogrid[j-5:j+6,i-5:i+6]
        frame[j-5:j+6,i-5:i+6]+=amp*np.exp(-((yy-y)**2+(xx-x)**2)/3.3)
    frames=rng.normal(75,4,(len(t),1024,1024)).astype('float32')
    target=np.array([260.5,334.8])+np.array([.37,.43])*t[:,None]
    for m,f in zip(t,frames):
        for x,y in stars:add(f,x+.203*m,y+.025*m,33)
        f[rng.integers(0,1024,280),rng.integers(0,1024,280)]+=rng.uniform(40,190,280)
    blank=find(features(frames[:7])[0],t[:7])[0]
    result=dict(no_injection_candidates=len(blank),injections=[])
    for brightness in (30,12,4):
        copy=frames.copy()
        for f,xy in zip(copy,target):add(f,*xy,brightness)
        found=find(features(copy[:7])[0],t[:7])[0]
        err=np.linalg.norm(found[0]['origin']+t[7:,None]*found[0]['velocity']-target[7:],axis=1) if found else None
        result['injections'].append(dict(amplitude=brightness,top_error=None if err is None else err.round(3).tolist(),passed=bool(err is not None and max(err)<=5)))
    print('synthetic',result,flush=True)
    return result

if __name__=='__main__':
    Path('controls').mkdir(exist_ok=True)
    for code in sys.argv[1:] or ['synthetic',*'ABCDEF']:
        out=synthetic() if code=='synthetic' else scramble(code)
        Path('controls',code+'.json').write_text(json.dumps(out,indent=2))
