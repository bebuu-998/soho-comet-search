# Reproducing the search

Start with [the short check](README.md#reproduce-the-measurements). The commands below assume the full repository, a fresh virtual environment and the repository root as the working directory for each block. Use a disposable clone when rebuilding outputs. Some research scripts write into their own folders.

## What each run knows

| Run | Inputs available to it | Question |
|---|---|---|
| `python verify.py` | 22 C2 PNGs and the published curve | Can I find the same local peaks and misses? |
| `python replay.py` | Those images, a saved reference track, camera registration and a dense-search result | Does the fitted curve reproduce the selected sequence and local shuffle check? |
| `python rescan.py` | 12 original C2 images and timestamps | What does the position-blind search recover near the reported comet? |
| `python rescan.py --all` | All usable browse images, timestamps, camera masks and the saturation exclusion | What tracks does the wider detector return? |

The faint sequence was selected during follow-up. The position-blind scan does not independently recover it as a discovery. The first 14 frames influenced the curve. The last eight were excluded from fitting that curve, but had been seen during other searches. All 22 contribute to the background estimate.

## Survey

```sh
python -m pip install -r requirements.txt
python rescan.py --list
python rescan.py
python rescan.py --all --out survey-rerun
```

The last command is optional and CPU intensive. It writes fresh files and refuses to replace previous outputs. I checked the scheduled filenames against all 55 retained windows. The schedule includes the windows directly before and after the eight saturated GOES-19 frames, plus the last NOAA exposures added at the survey cutoff. The published [summary](comet-lab/live/scan-summary.json) counts candidate tracks across overlapping windows. One source can appear multiple times.

The detector estimates a median background from the first nine exposures, proposes constant-velocity paths, ranks them and checks the next three images. Compare the path, observed coordinates, fitted scatter and later checks. Small changes in processing can change rankings.

**A reproducibility detail.** In [the archived 00:48 C2 window](comet-lab/live/c2-runs/20261221_0048.json), the previously reported comet scores 10.13668. I got 10.15522 with the current camera mask. Its first predicted y coordinate rounds to 970. The original practice mask excludes that pixel when computing the score, while the current C2 mask retains it. Restoring the practice mask for ranking reproduced the old score. The current rerun matched the stored positions, fitted velocity, support, scatter and follow-up checks. This score belongs to the reported comet, separate from the five faint peaks.

## Refit the faint sequence

```sh
python replay.py
```

The script uses temporary files. It calls [weak.py](comet-lab/live/weak.py) and [follow_signal.py](comet-lab/live/follow_signal.py) using the archived reference fit in `sheets.npz` and a grid candidate from the 23:12 window. It compares a locally tuned score to 199 shuffled orderings and rechecks the CSV from the new fit. Offsets and filters were chosen after exploration. Repeating the same analysis reproduces the measurement without resolving observational uncertainty.

## Camera checks and data provenance

Run from a disposable copy if you want to rebuild the intermediate files. The commands below start with the stored survey windows. The dense search skips pre-existing JSON results. For a fresh dense scan, run [deep.py](comet-lab/live/deep.py) in a separate copy of the live folder with an empty `faint` directory. Preserve the parent `tracker.py`.

```sh
cd comet-lab/live
python verify_inputs.py
python register.py
python checks.py
python fitssearch.py
python companion.py
python cross.py
python weak.py
python follow_signal.py
python report.py
```

- Registration compares 21 camera renderings against the C2 PNGs, excluding the target region. [alignment.json](comet-lab/live/alignment.json) contains the transform and reference errors.
- The FITS search uses 24 SOLAR-1 images. The companion scan writes the reference track and stacks used for the C2 follow-up. The GOES-19 cross-check uses 16 earlier exposures and an approximate coordinate transformation that neglects parallax. It cannot establish or rule out a second object.
- Each JSONL entry records its source and SHA-256. The [C2 manifest](comet-lab/live/c2.jsonl), [GOES-19 manifest](comet-lab/live/goes-fits.jsonl) and [SOLAR-1 manifest](comet-lab/live/ccor-fits.jsonl) identify the archived files. The bundled `list2.html` is an offline filename index reconstructed from the C2 manifest. Some live NOAA URLs expire.
- See [field notes](comet-lab/live/NOTES.md) for the selection history and [source list](comet-film/CREDITS.md) for credits.

## Known-comet tests

```sh
cd comet-lab
python audit.py
python -m unittest -v test_lab
```

The audit rebuilds the batches from six Sungrazer archives and runs the tracker without the answer sheets or later test images in its working folder. I reproduced the six saved output files. The primary detector passed three of the six cases. Tuning after seeing the answers improved one case. See the [practice protocol](comet-lab/protocol.md) and [full results](comet-lab/README.md).

## Rebuild the 40-second video

The archived source frames, residual images, Inter fonts and image index are included. Use Node.js 22 with npm and Python with the dependencies above. From the repository root run

```sh
python -m pip install imageio-ffmpeg
cd comet-film
npm ci --prefix renderlib
node prepare.cjs
node --expose-gc movie40.cjs render 1 ../outputs/SOHO-72-Minutes-40s.mp4
python check40.py
```

To rebuild the README comparison, install the same canvas package at the repository root with `npm install --no-save @napi-rs/canvas@0.1.80` and run `node figure.cjs`. To repack the short replay, run `python package_quick.py`. The separate browser test scripts for the earlier HTML previews use Playwright Core and local Chrome. They are optional.

The film compresses time. Filters change how an exposure is displayed. The final map places five coordinates on the last image as a visual reference. The white ring in the C2 camera display indicates the solar disk behind the occulting mask. The measured shift in the images cannot be converted into a physical distance without further information.
