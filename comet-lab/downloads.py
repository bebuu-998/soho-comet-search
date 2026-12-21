import requests,re,zipfile,pathlib,time,sys
path=pathlib.Path('raw');path.mkdir(exist_ok=True)
urls=re.findall(r'href="(https://sungrazer.nrl.navy.mil/[^"]+\.zip)"',open('guide.html',encoding='utf-8').read())
for url in sorted(urls,reverse=True):
 p=path/url.split('/')[-1]
 try:
  if not p.exists():
   r=requests.get(url,timeout=50)
   r.raise_for_status()
   p.write_bytes(r.content)
  z=zipfile.ZipFile(p)
  print(p,p.stat().st_size,len(z.filelist),z.namelist()[:3],z.namelist()[-2:],flush=True)
 except Exception as e: print(str(e),flush=True)
 time.sleep(1)
