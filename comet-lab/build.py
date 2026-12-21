"""Single-file local viewer. All source GIF bytes embedded unchanged, no server required."""
import base64, json,sys
from pathlib import Path
from score import verify_lock,read
from tracker import digest
def uri(path):
    return 'data:image/gif;base64,'+base64.b64encode(path.read_bytes()).decode()

def build(out):
    verify_lock()
    results=read('results.json')
    for a in results:
        d=Path('batches',a['code'])
        src=read(d/'source.json')
        a['camera']='C2' if a['code'] in 'ABC' else 'C3'
        if digest(Path('locked',a['code']+'.json').read_bytes())!=a['sha256']:raise ValueError('Run changed')
        for row,f in zip(a['rows'],src['frames']):
            if digest((d/f['path']).read_bytes())!=f['sha256']:raise ValueError('Data changed')
            row['image']=uri(d/f['path'])
    html=Path('viewer.html').read_text(encoding='utf8')
    html=html.replace('__FOLLOWUP__',json.dumps(read('followup.json'),separators=(',',':')))
    html=html.replace('__BATCHES__',json.dumps(results,separators=(',',':')))
    out.write_text(html,encoding='utf8')
    print(out, out.stat().st_size)
if __name__=='__main__':
    build(Path(sys.argv[1] if len(sys.argv)>1 else 'Comet-Lab.html'))
