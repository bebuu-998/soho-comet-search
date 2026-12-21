from getdata import *
from xml.etree import ElementTree as ET
base='https://archive.data.noaa.gov/satellite-spaceweather/'
dst=Path('goes-fits');dst.mkdir(exist_ok=True)
day=ET.parse('goes20.xml')
s=requests.Session()
for element in day.findall('.//{*}Contents')[-16:][::-1]:
 key=element.find('{*}Key').text
 f=dst/Path(key).name
 if f.exists():continue
 try:
  a=s.get(base+key,timeout=(10,45));a.raise_for_status()
  if len(a.content)!=int(element.find('{*}Size').text) or not a.content.startswith(b'SIMPLE'):raise ValueError('Invalid download')
  f.write_bytes(a.content)
  with Path('goes-fits.jsonl').open('a') as h:h.write(json.dumps(dict(url=a.url,file=f.as_posix(),size=len(a.content),sha256=hashlib.sha256(a.content).hexdigest(),received=datetime.datetime.now(datetime.timezone.utc).isoformat()))+'\n')
  print(f,len(a.content),flush=True)
 except Exception as e:print(e,flush=True);break
 time.sleep(.4)

