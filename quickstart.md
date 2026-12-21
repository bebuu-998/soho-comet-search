# Replay the five spots

This smaller download contains all 22 SOHO/LASCO C2 frames for the fitted window, the saved fit, the original brightness measurements and an offline viewer of eight frames. The full survey and other cameras are in [soho-comet-search](https://github.com/bebuu-998/soho-comet-search).

## Without Python

Extract the ZIP and open `outputs/SOHO-Clear-View.html` in a browser. Click **Play** to watch the processed frames. Use **Spot dikhao** to show an arrow on a selected peak and **Arrow hatao** to hide it. Compare the first five images with the next three. The timestamps are UTC on 21 December 2026. There is a 38-minute gap between the second and third images.

## With Python

Use a Python 3.12–3.14 environment. From the extracted directory, run

```sh
python -m pip install -r requirements-quick.txt
python verify.py
```

The script verifies SHA-256 digests for the 22 PNGs, computes the median background and remeasures the nearest local maximum around each published curve position. Check for 9 passes out of 22 and 1 out of the last 8. The five consecutive passes span 72 minutes, with a change of +21 pixels in x and −56 in y. The CSV records both passes and misses.

This reproduces an image measurement. Establishing whether the five peaks came from one source requires separate evidence. See [the search notes](https://github.com/bebuu-998/soho-comet-search/blob/main/comet-lab/live/NOTES.md) for the full selection history.

LASCO data courtesy of the SOHO/LASCO consortium. SOHO is a joint ESA and NASA project.
