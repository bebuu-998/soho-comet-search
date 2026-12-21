import requests,re,sys,json,time,socket,io,hashlib,datetime
from pathlib import Path
from PIL import Image
import urllib3.util.connection
urllib3.util.connection.allowed_gai_family=lambda:socket.AF_INET
root='https://iswa.ccmc.gsfc.nasa.gov/iswa_data_tree/observation/solar/soho/lasco-c2/2026/12/'
def download(pairs,name):
 s=requests.Session(); dest=Path(name);dest.mkdir(exist_ok=True)
 for i,(url,filename) in enumerate(pairs):
  p=dest/filename
  if p.exists():continue
  try:
   r=s.get(url,timeout=(10,28))
   if r.status_code in (403,429): print('Stopped',r.status_code);break
   r.raise_for_status()
   im=Image.open(io.BytesIO(r.content));im.load()
   p.write_bytes(r.content)
   record=dict(url=url,file=p.as_posix(),size=im.size,sha256=hashlib.sha256(r.content).hexdigest(),received=datetime.datetime.now(datetime.timezone.utc).isoformat())
   with Path(name+'.jsonl').open('a') as fp:fp.write(json.dumps(record)+'\n')
   if i%8==0:print(i,p,im.size,im.mode,len(r.content),flush=True)
   time.sleep(.42)
  except Exception as e:print('Error',url,str(e),flush=True)
if __name__=='__main__':
 if sys.argv[1]=='iswa':
  files=sorted(set(re.findall(r'href="(202612\d\d_\d{4}_c2.png)"',Path('list2.html').read_text())),reverse=True)
  download([(root+f,f) for f in files[:int(sys.argv[2])]],'c2')
