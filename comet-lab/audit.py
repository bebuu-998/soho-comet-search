"""Reconstruct from originals. Replay detection in an isolated folder with no answer files or holdout bytes."""
from pathlib import Path
import json,sys, tempfile,shutil,subprocess,os,hashlib
from prepare import stage,SETS
from tracker import digest
from score import verify_lock,read,check,as_csv
def main(codes):
    verify_lock()
    for code in codes:stage(code)
    with tempfile.TemporaryDirectory(prefix='SOHO-forecast-') as td:
        tmp=Path(td)
        shutil.copyfile('tracker.py',tmp/'tracker.py')
        for code in codes:
            d=Path('batches',code)
            target=tmp/d
            shutil.copytree(d/'fit',target/'fit')
            shutil.copyfile(d/'plan.json',target/'plan.json')
        print('Isolated replay. Only fit images, timestamps and checksums are staged.',flush=True)
        subprocess.run([sys.executable,'-u','tracker.py',*codes],cwd=tmp,check=True)
        for code in codes:
            p=Path('locked',code+'.json')
            fresh,prior=read(tmp/p),read(p)
            if not fresh['tracks']:raise ValueError('No predictions')
            if fresh['tracks'][0]['predictions']!=prior['tracks'][0]['predictions']:
                raise ValueError(f'{code} top forecast changed on this system')
            print('Matched',code,'exact file' if (tmp/p).read_bytes()==p.read_bytes() else 'top predictions only',flush=True)
    for code in codes:
        a=check(code)
        if a['rows']!=next(r for r in read('results.json') if r['code']==code)['rows']:raise ValueError('Verification changed')
        print(a['name'],'PASS' if a['passed'] else 'MISS', 'forecast errors', [round(r['error'],2) for r in a['rows'][a['n']:]],flush=True)
    print('Replay agrees with the stored trial.',flush=True)
if __name__=='__main__':main(sys.argv[1:] or list(SETS))
