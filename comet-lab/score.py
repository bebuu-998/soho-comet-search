"""After the forecast lock: test against held-out pixels, then read the reference files."""
import re, json, csv, math, io, zipfile, datetime
from pathlib import Path
import numpy as np
from tracker import digest,centroid,load_fit,decode,features,residual
from prepare import SETS

def read(p):return json.loads(Path(p).read_text())
def verify_lock():
    for p,h in read('manifest.json').items():
        if digest(Path(p).read_bytes())!=h:raise ValueError(f'Lock mismatch for {p}')

def refs(meta):
    p=Path('raw',meta['url'].split('/')[-1])
    if digest(p.read_bytes())!=meta['archive_sha256']: raise ValueError('Archive changed')
    with zipfile.ZipFile(p) as z:
        content=z.read(next(n for n in z.namelist() if n.endswith('_positions.txt'))).decode('latin1')
    ref={}
    for day,hour,x,y in re.findall(r'^(\d{4}/\d\d/\d\d)\s+(\d\d:\d\d):\d\d\s+(\d+)\s+(\d+)',content,re.M):
        ref[day.replace('/','-')+'T'+hour]=[int(x),int(y)]
    return ref

def check(code,folder='locked'):
    data=Path('batches')/code
    lock=Path(folder)/(code+'.json')
    meta=read(data/'source.json')
    old=read(lock)
    if old['plan_sha256']!=digest((data/'plan.json').read_bytes()):raise ValueError('Plan changed')
    if old['algorithm_sha256']!=digest(Path('tracker.py' if folder=='locked' else folder+'.py').read_bytes()):raise ValueError('Source changed')
    cube,t=load_fit(data)
    n=len(cube)
    if n!=old['fit'] or old['minutes']!=list(t):raise ValueError('Schedule mismatch')
    tracks=old['tracks']
    best=tracks[0] if tracks else None
    forecast=best['predictions'] if best else [None]*len(t)
    _,sky=features(cube)
    frames=meta['frames']
    observed=[]
    for i,row in enumerate(frames):
        b=(data/row['path']).read_bytes()
        if digest(b)!=row['sha256']:raise ValueError('Image changed')
        xy=forecast[i]
        if xy is None or min(xy)<0 or max(xy)>1023:pos,peak=None,0.
        else:pos,peak=centroid(residual(decode(b),sky),xy,5)
        hit=bool(pos is not None and peak>=3 and math.dist(pos,xy)<=5)
        observed.append((pos.round(3).tolist() if pos is not None else None,round(peak,3),hit))

    key=refs(meta)
    rows=[]
    for i,(f,xy,(loc,s,ok)) in enumerate(zip(frames,forecast,observed)):
        actual=key.get(f['time'][:16])
        dist=math.dist(xy,actual) if xy is not None and actual else None
        rows.append(dict(utc=f['time'][:16].replace('T',' '),phase='fit' if i<n else 'forecast',
                         predicted=xy,reference=actual,error=dist,nearby=loc,contrast=s,hit=ok,file=f['original']))
    def meets(seq,k):
        valid=[e for e in seq if e['reference']]
        if len(valid)<k:return None
        return sum(e['error'] is not None and e['error']<=5 for e in valid)>=max(k,math.ceil(len(valid)/2))
    recovered=meets(rows[:n],3)
    future=meets(rows[n:],2)
    light=sum(r['hit'] for r in rows[n:])
    pref=dict(code=code,name='SOHO-'+str(SETS[code]),source=meta['url'],archive_count=meta['available'],
              recovered=recovered,forecast_pass=future,image_hits=light,
              passed=bool(recovered and future and light>=2),n=n,total=len(rows),rows=rows,
              tested=old['stats']['tested'],sha256=digest(lock.read_bytes()),candidates=len(tracks))
    if best:pref.update(score=best['score'],rms=best['fit_rms'],velocity=best['velocity'])
    return pref

def as_csv(sets):
    o=io.StringIO(newline='')
    w=csv.writer(o)
    w.writerow(['comet','UTC_minute','phase','predicted_x','predicted_y','key_x','key_y','distance_px','peak_x','peak_y','local_contrast','peak_check','original_file'])
    for result in sets:
        for r in result['rows']:
            w.writerow([result['name'],r['utc'],r['phase'],*(r['predicted'] or ['','']),*(r['reference'] or ['','']),
                        round(r['error'],5) if r['error'] is not None else '',*(r['nearby'] or ['','']),r['contrast'],int(r['hit']),r['file']])
    return o.getvalue()

if __name__=='__main__':
    verify_lock()
    results=[]
    for code in SETS:
        record=check(code)
        control=read('controls/'+code+'.json')
        b=control['best']
        track=record['rows']
        n=record['n']
        control_fit=sum(math.dist(a,r['reference'])<=5 for a,r in zip(b['predictions'][:n],track) if r['reference']) if b else 0
        record['shuffled_fit_hits']=int(control_fit)
        record['shuffled_tracks']=control['tracks']
        results.append(record)
        print(record['name'],record['recovered'],record['forecast_pass'],record['image_hits'],record['passed'],
              'future',[(round(r['error'],3),r['contrast'],r['nearby']) for r in track[n:]],'scrambled',control_fit)
    good=[r for a in results if a['passed'] for r in a['rows'] if r['phase']=='forecast']
    print('pass',sum(a['passed'] for a in results),'N',len(good),'median',np.median([r['error'] for r in good]),'total frames',sum(a['total'] for a in results))
    Path('results.json').write_text(json.dumps(results,indent=2))
    Path('positions.csv').write_text(as_csv(results),newline='')
