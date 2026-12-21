"""Replay the original 12-exposure windows without reading the archived answers."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIVE = ROOT / 'comet-lab' / 'live'
sys.path.insert(0, str(LIVE))
from search import run

CAMERAS = {"c2": "c2-runs", "ccor1img": "ccor1img-scans", "ccor2img": "ccor2img-scans"}


def windows(camera):
    paths = sorted((LIVE / camera).glob("*.png" if camera == "c2" else "*.jpg"))
    # The last NOAA image arrived after the main scan. Retain the original
    # windows plus the final window ending at 10:30, as in last.py.
    n = len(paths) if camera == "c2" else len(paths) - 1
    starts = set(range(n - 12, -1, -5)) | {0, len(paths) - 12}
    if camera == 'ccor1img':
        # Include both complete 12-exposure windows bordering the saturation gap.
        saturated = [i for i, p in enumerate(paths) if '20261221_0215' <= p.name[:13] <= '20261221_0400']
        starts.update([min(saturated) - 12, max(saturated) + 1])
    for start in sorted(starts):
        files = paths[start:start + 12]
        if camera == 'ccor1img' and any('20261221_0215' <= p.name[:13] <= '20261221_0400' for p in files):
            continue
        yield files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true', help='Run all 55 usable windows')
    parser.add_argument('--list', action='store_true', help='Print the window schedule without running the detector')
    parser.add_argument('--out', type=Path, default=ROOT / 'rerun')
    args = parser.parse_args()
    count = tracks = 0
    for camera, directory in CAMERAS.items():
        for files in windows(camera):
            stamp = files[0].stem[:13]
            if not (args.all or args.list or (camera == 'c2' and stamp == '20261221_0048')):
                continue
            count += 1
            if args.list:
                print(camera, stamp, files[-1].stem[:13])
                continue
            path = args.out / directory / (stamp + '.json')
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                raise FileExistsError(f'{path} exists. Supply a fresh --out directory.')
            result = run(files)
            with path.open('x', encoding='utf8') as f:
                json.dump(result, f, indent=1)
            tracks += len(result['tracks'])
            print(camera, stamp, 'tracks', len(result['tracks']), 'saved to', path, flush=True)
    print(count, 'windows', '' if args.list else f'and {tracks} candidate tracks, including repeats')


if __name__ == '__main__':
    main()
