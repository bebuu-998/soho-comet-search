"""Re-measure the C2 brightness peaks. Uses only the 22 PNGs and a saved fitted curve."""
import csv
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
LIVE = ROOT / "comet-lab" / "live"
sys.path.insert(0, str(LIVE))
from search import filt, read


def require(check, message):
    if not check:
        raise ValueError(message)


def measure(filtered, centre):
    # Same 5-by-5 local-maximum rule as follow_signal.py.
    top = cv2.dilate(filtered, np.ones((5, 5), dtype=np.uint8))
    y, x = np.where((top == filtered) & (filtered >= 1.5))
    distances = np.hypot(x - centre[0], y - centre[1])
    j = np.argmin(distances)
    return int(x[j]), int(y[j]), float(distances[j]), float(filtered[y[j], x[j]])


def main():
    manifest = {r["file"]: r for r in map(json.loads, (LIVE / "c2.jsonl").read_text().splitlines())}
    curve = json.loads((LIVE / "weak-diagnostic.json").read_text())["positions"]
    with (ROOT / "outputs" / "SOHO-weak-track.csv").open(newline="") as f:
        expected = list(csv.DictReader(f))
    require(len(curve) == len(expected) == 22, "Expected a complete 22-frame sequence")
    images = []
    for name, *_ in curve:
        row = manifest["c2/" + name]
        path = LIVE / row["file"]
        require(hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"], name + " failed SHA-256")
        images.append(read(path))
    print("Verified 22 original image hashes")
    sky = np.median(np.stack(images), axis=0)
    peaks = []
    print("UTC               x    y  offset    score   local test")
    for (name, centre, *_), image, row in zip(curve, images, expected):
        stamp = datetime.strptime(name[:13], "%Y%m%d_%H%M")
        x, y, distance, score = measure(filt(image, sky, False), centre)
        ok = distance < 3.25 and score > 2.5
        print(f"{stamp:%Y-%m-%d %H:%M} {x:3} {y:4}   {distance:5.2f}    {score:5.2f}  {'pass' if ok else 'miss'}")
        require(row['utc'] == stamp.strftime("%Y%m%d %H:%M"), name + " timestamp mismatch")
        require(row['peak_check'] == str(int(ok)), name + " pass/miss mismatch")
        require(abs(float(row['peak_contrast']) - score) < .01, name + " contrast mismatch")
        require(abs(float(row['distance_to_nearest_peak_px']) - distance) < .01, name + " offset mismatch")
        if ok:
            require((x, y) == (int(row['near_peak_x_iswa']), int(row['near_peak_y_iswa'])), name + " position mismatch")
        peaks.append((stamp, x, y, ok))
    total = sum(row[3] for row in peaks)
    tail = sum(row[3] for row in peaks[-8:])
    require((total, tail) == (9, 1), "Unexpected local check totals")
    selected = peaks[7:12]
    require(all(row[3] for row in selected) and not any(row[3] for row in peaks[12:15]), "Sequence changed")
    start, end = selected[0], selected[-1]
    minutes = (end[0] - start[0]).total_seconds() / 60
    dx, dy = end[1] - start[1], end[2] - start[2]
    require((minutes, dx, dy) == (72, 21, -56), "Selected displacement changed")
    radii = [np.hypot(x - 512, y - 512) for _, x, y, _ in selected]
    require(np.all(np.diff(radii) < 0), "Radii do not decrease")
    print(f"\n{total}/22 pass, {tail}/8 pass in the final eight.")
    print(f"Selected five: {minutes:g} min, dx={dx:+d}, dy={dy:+d} pixels (y increases downward).")
    print("Radii from (512, 512), in pixels:", ", ".join(f"{r:.1f}" for r in radii))
    print("Measurements reproduced. These checks use the published fit and cannot identify an object.")


if __name__ == "__main__":
    main()
