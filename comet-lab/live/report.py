"""Build a local, standalone evidence viewer and table from the survey outputs."""
from pathlib import Path
import json,io,base64,csv,hashlib
import numpy as np
from PIL import Image
def uri(b):return 'data:image/png;base64,'+base64.b64encode(b).decode()
def image(a):
 buf=io.BytesIO();Image.fromarray(a).save(buf,format='PNG')
 return uri(buf.getvalue())
def read(p):return json.loads(Path(p).read_text())
def main():
 d=Path('../../outputs');d.mkdir(exist_ok=True)
 meta={p['file']:p for p in map(json.loads,Path('c2.jsonl').read_text().splitlines())}
 a=np.load('sheets.npz')
 comp=read('check-c2.json')
 fits=read('check-ccor2.json')
 align=read('alignment.json')
 dr=read('drift.json')
 frames=[]
 for i,(fn,pt,z) in enumerate(zip(a['names'],a['path'],a['z'])):
    b=Path('c2',fn).read_bytes();s=meta['c2/'+fn]
    assert hashlib.sha256(b).hexdigest()==s['sha256']
    dat=dict(time=fn[9:11]+':'+fn[11:13],url=s['url'],point=pt.round(2).tolist(),full=uri(b),
        strength=round(comp['primary']['light'][i],2),resid=image(np.clip(z*33+76,0,255).astype(np.uint8)))
    frames.append(dat)
    if i in [1,2,3]:
        dat.update(match=align['mapped'][i-1],dist=align['distance'][i-1],ref=align['reported'][i-1])
 with (d/'SOHO-21-Dec-track.csv').open('w',newline='') as fp:
    w=csv.writer(fp);w.writerow(['date_utc','minute','curve_x_iswa','curve_y_iswa','light_clipped','measured_x_iswa','measured_y_iswa','registered_x','registered_y','report_x','report_y','separation_px','url'])
    for i,r in enumerate(frames):
        w.writerow(['2026-12-21',r['time'],*r['point'],r['strength'],*(align['observed'][i-1] if i in [1,2,3] else ['','']),*r.get('match',['','']),*r.get('ref',['','']),r.get('dist',''),r['url']])
 media={n:uri(Path(n+'.png').read_bytes()) for n in ('stack-c2','stack-ccor2','slow','edge','ccor1img')}
 from search import read as load_frame,filt
 weak=read('local-control.json')['frames']
 cube=np.stack([load_frame(Path('c2',r['file'])) for r in weak]);sky=np.median(cube,0)
 src={r['time']:r['full'] for r in frames}
 with (d/'SOHO-weak-track.csv').open('w',newline='') as fp:
    w=csv.writer(fp)
    w.writerow(['utc','fitted_x_iswa','fitted_y_iswa','estimated_x_registered','estimated_y_registered','near_peak_x_iswa','near_peak_y_iswa','peak_check','peak_contrast','distance_to_nearest_peak_px','original'])
    for i,(r,im) in enumerate(zip(weak,cube)):
        fn=r['file'];s=meta['c2/'+fn]
        t=fn[9:11]+':'+fn[11:13];r['time']=t
        r['idx']=next((j for j,e in enumerate(frames) if e['time']==t),-1)
        r['point']=r['curve'];r['url']=s['url']
        if r['idx']==-1:r['full']=uri(Path('c2',fn).read_bytes())
        r['resid']=image(np.clip(filt(im,sky,False)[640:1010,:300]*33+76,0,255).astype(np.uint8))
        w.writerow([fn[:8]+' '+t,*np.round(r['curve'],3),*np.round(r['corrected'],3),*(r['peak'] if r['nearby'] else ['','']),int(r['nearby']),round(r['contrast'],3),round(r['distance'],3),s['url']])
 media['weak']=uri(Path('weak-stack.png').read_bytes())
 data=dict(frames=frames,weak=weak,media=media,summary=read('scan-summary.json'),drift=dr,align=align)
 html=Path('live.html').read_text(encoding='utf8').replace('__DATA__',json.dumps(data,separators=(',',':')))
 (d/'SOHO-Live-21-Dec.html').write_text(html,encoding='utf8')
if __name__=='__main__':main()
