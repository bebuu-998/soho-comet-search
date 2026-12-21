from pathlib import Path
import hashlib,json
def entries():
    for p in sorted(Path('.').glob('*.jsonl')):
        for line in p.read_text().splitlines():
            record=json.loads(line)
            f=Path(record['file'])
            if hashlib.sha256(f.read_bytes()).hexdigest()!=record['sha256']: raise ValueError(f)
            yield f
if __name__=='__main__':
    files=list(entries())
    print('Verified',len(set(files)),'originals')
    assert len(set(files))==354
