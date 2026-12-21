"""Post-selection diagnostic for the weak C2 offset. No independent detection claim."""
from search import *
from deep import measure
from scipy.optimize import minimize
from PIL import ImageDraw,ImageFont
def main():
 fs=[f for f in sorted(Path('c2').glob('*.png')) if '20261220_2312'<=f.name[:13]<='20261221_0348']
 t=np.array([timestamp(f)-timestamp(fs[0]) for f in fs])
 cube=np.stack([read(p) for p in fs])
 sky=np.median(cube,0)
 z=np.stack([filt(im,sky,False) for im in cube])
 report=json.loads(Path('faint/20261220_2312.json').read_text())
 a=next(a for a in report['main'] if abs(a['start'][0]-61.73)<.02)
 xy=np.array(a['start'])+t[:,None]*a['v']
 m=measure(z,t,np.array(a['start']),np.array(a['v']))
 print('grid',len(t),np.round(m,1))
 path=np.load('sheets.npz')['path']
 basis=np.polyfit(t[8:],path[:len(t)-8],2)
 second=t[:,None]**2*basis[0]+t[:,None]*basis[1]+basis[2]+[4,-66]
 def assess(param):
  change=param[:2]+param[2:]*(t[:,None]-110)/110
  track=second+change
  return [cv2.getRectSubPix(f,(1,1),tuple(q))[0,0] for f,q in zip(z,track)]
 def change_track(param):
  return second+param[:2]+param[2:]*(t[:,None]-110)/110
 fit=minimize(lambda p:-sum(np.clip(assess(p)[:14],-3,4)),np.zeros(4),method='Powell',bounds=[(-3,3)]*4)
 target=change_track(fit.x)
 print('adjusted',fit.x,np.round(assess(fit.x),1))
 M=np.array(json.load(open('alignment.json'))['transform'])
 stack=tr.stack(z,target,30)
 mo=Image.new('RGB',(6*154,4*180),(10,14,22))
 dr=ImageDraw.Draw(mo)
 rows=[]
 for i,(f,sub,p,h) in enumerate(zip(fs,stack,target,assess(fit.x))):
    sx,sy=i%6*154,i//6*180
    img=Image.fromarray(np.clip(sub*35+95,0,255).astype('uint8')).resize((150,150),Image.Resampling.NEAREST).convert('RGB')
    im=ImageDraw.Draw(img)
    im.ellipse((62,62,88,88),outline='#48eddf')
    mo.paste(img,(sx,sy))
    dr.text((sx+6,sy+152),f.stem[9:13]+'  %.2f'%h,fill='white')
    q=p@M[:,:2].T+M[:,2]
    print(f.stem[:13],p.round(1),q.round(1),round(float(h),1))
    rows.append([f.name,p.tolist(),q.tolist(),float(h)])
 mo.save('weak.png')
 out=np.hstack([a.mean(0) for a in (stack[:7],stack[7:14],stack[14:],stack[:14])])
 cv2.imwrite('weak-stack.png',cv2.resize(np.clip(out*76+85,0,255).astype(np.uint8),(880,220)))
 Path('weak-diagnostic.json').write_text(json.dumps(dict(positions=rows,retrospective=True),indent=1))
if __name__=='__main__':main()
