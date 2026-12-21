"""Append only the last published SWPC observations at the final survey cutoff."""
from getdata import download
from search import *
for s in ['ccor2','ccor1']:
 r=json.loads(Path(s+'-end.json').read_text())[-1]
 assert r['time_tag']=='2026-12-21T10:30:00Z'
 download([('https://services.swpc.noaa.gov'+r['url'],r['url'].split('/')[-1])],s+'img')
 files=sorted(Path(s+'img').glob('*.jpg'))[-12:]
 assert read(files[-1]).mean()<65
 out=Path(s+'img-scans',files[0].name[:13]+'.json')
 result=run(files)
 out.write_text(json.dumps(result,indent=1))
 print(s,files[-1],[(a['fit_rms'],a['hits'],a['support']) for a in result['tracks']],flush=True)
