from search import *
from scipy.spatial import cKDTree
def centroids(frame):
 im=tr.blur(frame,.96)-tr.blur(frame,4.)
 y,x=np.where((im==cv2.dilate(im,np.ones((7,7),np.uint8)))&(im>7))
 # Exclude the SW sector from control features to avoid using the target itself.
 ok=(x>12)&(x<1012)&(y>12)&(y<975)&((x-512)**2+(y-512)**2>218**2)&~((x<280)&(y>700))
 return np.stack([x[ok],y[ok]],axis=1).astype(float)
def reg():
 first=[];second=[]
 for f in sorted(Path('noaa_c2').glob('*.jpg')):
  a=read(Path('c2')/(f.name[:13]+'_c2.png'))
  b=cv2.resize(cv2.imread(str(f),0).astype(np.float32),(1024,1024))
  first.append(centroids(a));second.append(centroids(b))
 # rotation implied by sensor border. Fit rotation and offset to independent matching points.
 M=cv2.getRotationMatrix2D((511.5,511.5),6.6,1.)
 for rad in [10,5,3,2.5]:
  A=[];B=[]
  for a,b in zip(first,second):
   dist,idx=cKDTree(b).query(a@M[:,:2].T+M[:,2])
   accept=dist<rad
   A.extend(a[accept]);B.extend(b[idx[accept]])
  A=np.array(A);B=np.array(B)
  M,I=cv2.estimateAffinePartial2D(A,B,ransacReprojThreshold=min(rad,3),confidence=.999,maxIters=5000)
  e=np.linalg.norm((A@M[:,:2].T+M[:,2])-B,axis=1)[I.ravel()>0]
  print('refs',len(A),len(e),np.round(np.percentile(e,[50,90]),2),M)
 return dict(transform=M.tolist(),inliers=len(e),median=float(np.median(e)),p90=float(np.percentile(e,90)))
if __name__=='__main__':
 r=reg()
 M=np.array(r['transform'])
 case=json.loads(Path('c2-runs/20261221_0048.json').read_text())
 obs=np.array(case['tracks'][0]['observed'][1:4])
 ref=np.array([[144,987],[145,978],[146,968]])
 mapped=obs@M[:,:2].T+M[:,2];distance=np.linalg.norm(mapped-ref,axis=1)
 print('positions',mapped,distance)
 r.update(observed=obs.tolist(),reported=ref.tolist(),mapped=mapped.tolist(),distance=distance.tolist())
 Path('alignment.json').write_text(json.dumps(r,indent=2))
