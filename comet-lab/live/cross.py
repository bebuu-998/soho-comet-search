"""Search a foreground area on GOES and compare the nominal CCOR-2 motion.
Approximate sky-plane WCS transfer, no orbital parallax correction.
"""
from fitssearch import *
from companion import align
def header(p):
 with fits.open(p) as h:
    k=h[1].header
    R=np.array([[k['PC1_1'],k['PC1_2']],[k['PC2_1'],k['PC2_2']]])*k['CDELT1']
    c=np.array([k['CRPIX1']-1,k['CRPIX2']-1])-np.linalg.solve(R,[k['CRVAL1'],k['CRVAL2']])
    return np.array([c[0],1919-c[1]]),np.diag([1.,-1.])@R@np.diag([1.,-1.])
def find_peaks(z,point):
 # full and split stacks evaluated on the same offsets
 ct=align(z,point,np.arange(len(z)),80)
 v=ct.sum(0);half=np.minimum(ct[::2].sum(0),ct[1::2].sum(0))
 yy,xx=np.ogrid[-80:81,-80:81]
 info=[]
 for i,(x,y,r) in enumerate([(0,0,15),(2,-40,17)]):
    mask=((xx-x)**2+(yy-y)**2<=r*r)
    a,b=np.unravel_index(np.where(mask,half,-1e6).argmax(),v.shape)
    info.append(dict(peak=[int(b-80),int(a-80)],total=float(v[a,b]),split_score=float(half[a,b]),at_nominal=float(v[80+y,80+x]),light=ct[:,a,b].tolist()))
 print([(a['peak'],round(a['total'],1),round(a['split_score'],1),round(a['at_nominal'],1)) for a in info])
 return info,ct
def main():
 fs=sorted(Path('goes-fits').glob('*.fits'))
 assert len(fs)==16
 solar=sorted(Path('ccor-fits').glob('*.fits'))
 c1,R1=header(fs[-1]);c2,R2=header(solar[-1])
 ref=np.array([[811,1300],[812,1295],[813,1288],[813,1282],[814,1277]])
 rect=(500,1040,520,520)
 a,t=getfits(fs,rect)
 coeff=np.polyfit(t[8:13],ref,1)
 measured=t[:,None]*coeff[0]+coeff[1]
 pred=c1+(measured-c2)@R2.T@np.linalg.inv(R1).T
 print('mapped',pred[[0,-1]],'centre',c1,c2)
 z=norm(a,16)
 Q=pred-rect[:2]
 peaks,ct=find_peaks(z,Q)
 v=ct.sum(0);half=np.minimum(ct[::2].sum(0),ct[1::2].sum(0))
 xx,yy=np.meshgrid(np.arange(-80,81),np.arange(-80,81))
 mask=(xx-2)**2+(yy+40)**2<=17**2
 rng=np.random.default_rng(33);n=199;null=[]
 for k in range(n):
    sc=align(z,Q,rng.permutation(16),80)
    null.append(float(np.max(np.minimum(sc[::2].sum(0),sc[1::2].sum(0))[mask])))
 print('near alt control',sum(b>=peaks[1]['split_score'] for b in null),np.percentile(null,[50,95,99]))
 report=dict(expected=pred.tolist(),window_peaks=peaks,weak_window_null=null)
 Path('cross.json').write_text(json.dumps(report,indent=1))
 canv=np.hstack([np.sum(m,0)/np.sqrt(len(m)) for m in (ct,ct[::2],ct[1::2])])
 cv2.imwrite('cross.png',cv2.resize(np.clip(canv*31+85,0,255).astype(np.uint8),(930,310)))
if __name__=='__main__':main()
