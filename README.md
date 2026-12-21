# Five frames. 72 minutes.

I searched 285 solar images for moving objects. One track matched a [comet already reported by Worachate Boonplod](https://sungrazer.nrl.navy.mil/report/reportwb20261221003911). A second, much fainter pattern caught my eye. In five consecutive available images, a bright spot appeared a little higher and farther right each time.

**Did one object cause all five spots?** I don't know. The next three images failed the same test. A check with another camera didn't settle it either.

[Watch the 40-second video](https://github.com/bebuu-998/soho-comet-search/raw/refs/heads/main/outputs/SOHO-72-Minutes-40s.mp4) · [Download the small replay](https://github.com/bebuu-998/soho-comet-search/raw/refs/heads/main/quick-check.zip) · [Read the field notes](comet-lab/live/NOTES.md)

[![Five crops of the same patch of sky with orange arrows indicating measured brightness peaks and the 38-minute observing gap](five-spots.png)](without-arrows.png)

*Click the image to hide the arrows.* Each panel shows the same pixels at the same scale after background subtraction. The second and third frames are 38 minutes apart. Nothing was filled in during that gap.

## See for yourself

1. Download [quick-check.zip](https://github.com/bebuu-998/soho-comet-search/raw/refs/heads/main/quick-check.zip) (20 MB) and extract it. Open `outputs/SOHO-Clear-View.html` in a browser. It runs offline.
2. Press **Play**. Look at the five exposures from 00:36 through 01:48 UTC, then the next three. In the Hindi viewer, **Spot dikhao** shows the arrow and **Arrow hatao** hides it.
3. For the full sequence, download the [English viewer](https://github.com/bebuu-998/soho-comet-search/raw/refs/heads/main/outputs/SOHO-Live-21-Dec.html) and open it locally. Turn off **Path** and **Marker** first. The marker follows a fitted curve even where the image fails the brightness test. Toggle **Subtract background** to compare with the original.

The three filters in the film show the same pixel data in different ways. They count as one observation per timestamp.

## Reproduce the measurements

You can run this from the extracted small replay or the full repository. Use a fresh Python environment with Python 3.12–3.14. I tested with Python 3.14.

```sh
python -m pip install -r requirements-quick.txt
python verify.py
```

The script checks all 22 PNG hashes and recomputes the peak coordinates from the images using the published curve. It compares each result, including misses, against the [measurement table](outputs/SOHO-weak-track.csv). The expected summary is

```text
9/22 pass, 1/8 pass in the final eight.
Selected five: 72 min, dx=+21, dy=-56 pixels (y increases downward).
Radii from (512, 512), in pixels: 589.5, 578.4, 553.1, 545.6, 536.7
```

### The five exposures

Click a time for the archived image. These are zero-based positions in NASA's 1024 × 1024 display PNGs, measured from the top left. The final column uses the approximate image centre as a reference. It says nothing about distance in kilometres.

| 21 Dec 2026 UTC | x | y | Minutes since previous image | Radius in pixels |
|---|---:|---:|---:|---:|
| [00:36](comet-lab/live/c2/20261221_0036_c2.png) | 79 | 912 | — | 589.5 |
| [00:48](comet-lab/live/c2/20261221_0048_c2.png) | 84 | 901 | 12 | 578.4 |
| [01:26](comet-lab/live/c2/20261221_0126_c2.png) | 93 | 873 | 38 | 553.1 |
| [01:36](comet-lab/live/c2/20261221_0136_c2.png) | 96 | 865 | 10 | 545.6 |
| [01:48](comet-lab/live/c2/20261221_0148_c2.png) | 100 | 856 | 12 | 536.7 |

## How I picked these spots

I used the median of 22 images to estimate the background, filtered out tiny spikes and broad variations, then compared each local brightness peak with a curve fitted after inspecting the images. The curve borrows its curvature from the nearby reported track. The fit used the first 14 frames. All five highlighted exposures fall within those 14.

For each exposure I took the nearest local maximum with a filtered score of at least 1.5. A pass requires a distance below 3.25 pixels and a score above 2.5. See [filter code](comet-lab/live/search.py) and [peak selection](comet-lab/live/follow_signal.py).

The selected window scored higher than 199 local time shuffles. I had already explored multiple positions, speeds, time windows and filters. That selection makes the test optimistic. In the broader dense search, only the region of the reported comet beat the strongest shuffled result. I haven't established a new comet, an orbit or a physical speed.

## Run the full replay

The full checkout is roughly 630 MB of files, plus Git history. It includes the original downloads, including rejected frames, so you can change the selection yourself.

```sh
git clone --depth 1 https://github.com/bebuu-998/soho-comet-search.git
cd soho-comet-search
python -m pip install -r requirements.txt
python verify.py
python replay.py
cd comet-lab/live
python verify_inputs.py
```

[replay.py](replay.py) refits the curve using the archived reference track and grid result, repeats the 199 local shuffles and runs the CSV check in a temporary folder. [verify_inputs.py](comet-lab/live/verify_inputs.py) checks SHA-256 hashes for 354 original files. [The reproduction guide](REPRODUCE.md) covers the wider search, known-comet trials, camera checks and film.

| What's here | Where to look |
|---|---|
| 100 SOHO/LASCO C2 PNGs and 21 reference renderings | [NASA images](comet-lab/live/c2) · [reference images](comet-lab/live/noaa_c2) |
| 193 NOAA browse images, eight excluded for saturation | [GOES-19](comet-lab/live/ccor1img) · [SOLAR-1](comet-lab/live/ccor2img) |
| 40 NOAA Level 1a science files for follow-up | [16 GOES-19 FITS](comet-lab/live/goes-fits) · [24 SOLAR-1 FITS](comet-lab/live/ccor-fits) |
| Survey, controls and code | [Window counts](comet-lab/live/scan-summary.json) · [analysis](comet-lab/live) · [six known-comet trials](comet-lab/README.md) |
| Visual material | [Unmarked comparison](without-arrows.png) · [film source](comet-film/movie40.cjs) · [credits and source URLs](comet-film/CREDITS.md) |

## Can you check it independently?

I'd love to see a reduction that starts without my fitted curve. Choose your own background and thresholds before looking at the later exposures. If you can check another instrument, account for image orientation, cadence and parallax. [Open an issue](https://github.com/bebuu-998/soho-comet-search/issues/new) with the instrument, UTC times, pixel convention, method and any misses. A negative result is useful too.

Data courtesy of the SOHO/LASCO consortium. SOHO is a joint ESA and NASA project. Additional data from NOAA SWPC and NCEI. The source manifests preserve the download URLs, retrieval times and hashes. Some live feeds rotate.
