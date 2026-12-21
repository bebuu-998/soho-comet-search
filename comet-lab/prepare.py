"""Separate camera frames from the answer sheets. Never open a text member."""
import datetime as dt
import hashlib, json, re, zipfile, sys
from pathlib import Path
from urllib.request import urlopen

HOST='https://sungrazer.nrl.navy.mil/sites/sungrazer/files/images/sets/'
SETS={'A':1312,'B':1561,'C':1469,'D':1510,'E':732,'F':1264}
def sha(data):
    return hashlib.sha256(data).hexdigest()

def stage(code):
    base=Path('raw')
    base.mkdir(exist_ok=True)
    p=base/f'soho{SETS[code]}.zip'
    if not p.exists():
        with urlopen(HOST+p.name,timeout=180) as r:
            b=r.read()
        if not b.startswith(b'PK'): raise ValueError('Bad archive')
        p.write_bytes(b)
    path=Path('batches')/code
    path.mkdir(exist_ok=True,parents=True)
    rows=[]
    with zipfile.ZipFile(p) as arc:
        for fname in sorted(arc.namelist()):
            m=re.search(r'(\d{6})_(\d{4})\.(gif|jpe?g|png)$',fname,re.I)
            if not m or '/._' in fname: continue
            t=dt.datetime.strptime(m[1]+m[2],'%y%m%d%H%M')
            rows.append((t,fname))
        rows.sort()
        if len(rows)<7: raise ValueError(str(arc.namelist()[:5]))
        n=min(9,len(rows)-max(2,min(3,len(rows)-5)))
        if len(rows)>=12: n=9
        # Limit each demonstration to the first 9 fitting and 3 future exposures.
        entries=[]
        for j,(t,fname) in enumerate(rows[:n+3]):
            split='fit' if j<n else 'future'
            fn=f'{split}/{j:03}.gif'
            b=arc.read(fname)
            out=path/fn
            out.parent.mkdir(exist_ok=True)
            out.write_bytes(b)
            entries.append(dict(time=t.isoformat(),path=fn,original=fname,sha256=sha(b)))
    mins=[(t-rows[0][0]).total_seconds()/60 for t,_ in rows[:n+3]]
    if any(a>=b for a,b in zip(mins,mins[1:])): raise ValueError('Time collision')
    if len({e['sha256'] for e in entries})!=len(entries): raise ValueError('Duplicate frame')
    plan=dict(fit=n,mins=mins,hashes=[e['sha256'] for e in entries[:n]])
    (path/'plan.json').write_text(json.dumps(plan,indent=2))
    meta=dict(url=HOST+p.name,archive_sha256=sha(p.read_bytes()),frames=entries,available=len(rows))
    (path/'source.json').write_text(json.dumps(meta,indent=2))
    print(code,len(rows),n,mins,flush=True)

if __name__=='__main__':
    for code in sys.argv[1:] or SETS: stage(code)
