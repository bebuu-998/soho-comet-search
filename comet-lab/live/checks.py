from search import *
from scipy.spatial import cKDTree

def star_drift():
 fs=sorted(p for p in Path('c2').glob('*.png') if p.name[:13]>='20261221_0412')
 t=np.array([timestamp(p)-timestamp(fs[0]) for p in fs])
 cube=np.stack([read(f) for f in fs]);sky=np.median(cube,0)
 z=np.stack([filt(im,sky,False) for im in cube])
 coords=[]
 for im in z:
    a=tr.points(im)
    coords.append(a[(a[:,0]>130)&(a[:,1]<895)&(im[a[:,1].astype(int),a[:,0].astype(int)]>4.4)])
 # Estimate common stellar drift without using the slow object.
 matches=[]
 for i,a in enumerate(coords):
    for j,b in enumerate(coords[i+1:],i+1):
        delay=t[j]-t[i]
        if delay<95:continue
        tree=cKDTree(b)
        uids=cKDTree(a).sparse_distance_matrix(tree,delay*.36,output_type='coo_matrix')
        v=(b[uids.col]-a[uids.row])/delay
        matches.extend(v)
 vel=np.stack(matches)
 hist,x,y=np.histogram2d(*vel.T,range=[(-.36,.36)]*2,bins=72)
 i,j=np.unravel_index(np.argmax(hist),hist.shape)
 mode=np.array([x[i]+.005,y[j]+.005])
 keep=vel[np.linalg.norm(vel-mode,axis=1)<.018]
 star=np.median(keep,axis=0)
 print('Star velocity',star,'pairs',len(keep))
 a=json.load(open('c2-runs/20261221_0412.json'))['tracks'][0]
 # Follow beyond the initial window, in the putative star's own reference frame.
 p0=np.array(a['observed'][6])
 guess=p0+(t-t[6])[:,None]*star
 measured=[]
 for i,(f,xy) in enumerate(zip(z,guess)):
    loc,amp=tr.centroid(f,xy,3.5)
    if i>=4 and loc is not None and amp>=3:measured.append((t[i],loc.tolist(),amp))
 print('follow',len(measured),measured[0],measured[-1])
 fit=np.polyfit([p[0] for p in measured],[p[1] for p in measured],1)
 print('slow velocity',fit[0])
 path=fit[1]+t[:,None]*fit[0]
 out=dict(star=star.tolist(),pairs=len(keep),slow=fit[0].tolist(),position=path.tolist(),follow=measured)
 Path('drift.json').write_text(json.dumps(out,indent=1))
def report():
 out={}
 for name in ('c2','ccor2img','ccor1img'):
  d=Path(name+('-runs' if name=='c2' else '-scans'))
  used=set();n=0;passing=[];excluded=[];num=0;tracks=[]
  for f in sorted(d.glob('*.json')):
   r=json.load(open(f))
   if name=='ccor1img' and any('20261221_0215'<=s[:13]<='20261221_0400' for s in r['frames']):
    excluded.append(f.name);continue
   used.update(r['frames']);n+=1;num+=r['stats']['tested']
   for j,a in enumerate(r['tracks']):
    assert np.isfinite(a['score'])
    tracks.append(a)
    if a['hits']>=2 and a['fit_rms']<=1.25 and a['support']>=7:
        passing.append([f.name,j])
  out[name]=dict(first=min(used),last=max(used),exposures=len(used),windows=n,tracks=len(tracks),proposals=num,screen=passing,excluded_windows=excluded)
 print(out)
 Path('scan-summary.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':report();star_drift()
