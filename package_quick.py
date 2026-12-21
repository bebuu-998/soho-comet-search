"""Package just the 22 images and code needed for verify.py."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json

root = Path(__file__).resolve().parent
live = root / 'comet-lab/live'
paths = ['requirements-quick.txt', 'verify.py', 'comet-lab/tracker.py',
         'outputs/SOHO-weak-track.csv', 'outputs/SOHO-Clear-View.html',
         'comet-lab/live/search.py', 'comet-lab/live/c2.jsonl',
         'comet-lab/live/weak-diagnostic.json']
for name, *_ in json.loads((live / 'weak-diagnostic.json').read_text())["positions"]:
    paths.append("comet-lab/live/c2/" + name)
with ZipFile(root / "quick-check.zip", "w", compression=ZIP_DEFLATED) as out:
    out.write(root / 'quickstart.md', 'quick-check/README.md')
    for f in paths:
        out.write(root / f, "quick-check/" + f)
