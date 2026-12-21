from getdata import *
for n in ('ccor2','ccor1'):
 rows=json.loads(Path(n+'.json').read_text())
 download([('https://services.swpc.noaa.gov'+r['url'],r['url'].split('/')[-1]) for r in rows[::-1]],n+'img')
