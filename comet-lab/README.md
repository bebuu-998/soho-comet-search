# Comet Lab

Open **Comet-Lab.html** in Chrome or Edge. The standalone viewer works offline. Press Play to start a sequence. The cyan circle shows the fitted track or its forecast. The amber cross marks the training guide's reference. Toggle the markers to see the source image. The right-hand detail follows the reference position after scoring. Select **Tuned follow-up** to compare the revised algorithm on the same material.

## Replay the experiment

Extract this folder to a writable location. On the original Windows machine, double-click **Replay.cmd**. It recreates the batches from the practice archives, runs the blind detector in a fresh directory, compares its predictions, checks the results and opens the viewer. It never submits reports. The two stages use local files. Internet access is needed only for missing dependencies or to restore missing source ZIPs.

On another system, use Python 3.14 and install the packages in requirements.txt in a virtual environment. The test machine already had these packages.

~~~shell
python -m pip install -r requirements.txt
python audit.py
python -m unittest -v test_lab
python build.py
~~~

Use `python audit.py F` for SOHO-1264 alone. For all six, use the command above before rebuilding the viewer. Run `python controls.py` to repeat controls and `python score.py` for the original table. Run `python sensitive.py` then `python followup.py` to repeat the post-key experiment. The stored primary output files refuse overwrite. Use audit.py for a scratch replay. CPU instructions or library versions may affect exact floating-point reproduction.

## What happened

Six official Sungrazer practice archives include 136 images and answer sheets. The first 66 images across six selected time windows went into this demonstration. We fitted 49 exposures in total and held out 17, with 2 or 3 held out per case. The windows were the first up to 12 chronological frames per archive. Filenames give minute precision. The answers include seconds. Matching uses date and minute. Positions start at top left and distances are Euclidean, measured in pixels.

| Set | Known object | Camera | Fit + reserved | First-ranked blind forecast errors in pixels | Full test | Tuned rerun |
|---|---|---|---|---|---|---|
| A | SOHO-1312 | C2 | 9 + 3 | 0.41, 1.20, 0.58 | Pass | Pass |
| B | SOHO-1561 | C2 | 5 + 2 | 265.16, 243.96 | Miss | Miss |
| C | SOHO-1469 | C2 | 8 + 3 | 0.40, 3.18, 3.13 | Pass | Pass |
| D | SOHO-1510 | C3 | 9 + 3 | 43.59, 44.50, 45.49 | Miss | Miss |
| E | SOHO-732 | C3 | 9 + 3 | 854.61, 913.01, 934.14 | Miss | Pass |
| F | SOHO-1264 | C3 | 9 + 3 | 0.55, 0.18, 0.52 | Pass | Pass |

The primary test used full 1024-square display GIFs from the [Sungrazer Project guide](https://sungrazer.nrl.navy.mil/soho_guide). These are processed training images with quantization, masks and labels. The guide positions have limited precision. Subpixel agreement with a rounded reference is a distance calculation. Absolute sky position accuracy remains uncalibrated.

The detector reads only sequential image files, relative times and integrity hashes. It removes the median sky from fitting frames, filters the residual, proposes velocities from pairs of peaks, aligns image patches along fitted straight paths and combines their clipped light. It rejects common stellar motion and ranks candidates for stable brightness and positional consistency. This approach needs visible seed peaks. It can miss an object invisible in all individual exposures. The central mask is conservative for C3. Motion can curve or change speed. The presentation ZIPs contain known targets and cannot be used to estimate discovery rates.

## How to verify the claims

* The draft detector in firstpass.py returned many background stars. Candidate lists from A, B and C informed the revised motion filter and ranking. Their keys and future images were still withheld. The firstpass folder preserves the draft outputs. D, E and F went through the revised primary detector without further changes. Only F passed among these three. The reviewed protocol applies to the top candidate per archive.
* protocol.md, tracker.py and the six JSON files in locked were hashed in manifest.json before opening the position sheets. This is a local audit trail. It has no third-party timestamp. The original manifest SHA-256 is `bdb021e1c48e5cb10a84bff9c6e569424d25c24cf8960fcf16f5c8dc1b922c64`. The second run in replay.log reproduced all six files byte for byte in a folder containing only the detector, fit images and plans.
* A successful case needs both a matching fit and forecast under the five-pixel protocol, plus peaks within five pixels on at least two future images. The peak checks use the strongest local response and a contrast threshold of 3. It is a heuristic. A plausible signal in D passed that check while missing the intended comet. Foreground objects, other solar-system bodies and image defects can all mislead a search.
* positions.csv and results.json contain all primary comparisons. The separate folder sensitive and followup.csv preserve an exploratory rerun after seeing the keys. It applies a different central mask, a C3 support-arm mask, an inbound motion prior and revised sensitivity. B recovered a track near the early positions but missed the future by 16.49 and 19.03 pixels. D still followed the wrong signal. E improved. These adjustments need validation on independent data.
* One shuffled-time control per set still returned candidate tracks. None recovered the reference. A separate synthetic noise-and-stars control also returned spurious candidates. Of three synthetic injections the strongest passed and the weaker two failed. The files in controls record these results. This is too small a sample to estimate a reliable false-alarm rate.

## Data credits

Original practice data and approximate positions are in the six untouched ZIPs in raw. Source URLs are in results.json. LASCO data courtesy of the SOHO/LASCO consortium. SOHO is a project of international cooperation between ESA and NASA. Comet names refer to known objects in the Sungrazer training sets. No new discovery or official confirmation is claimed.
