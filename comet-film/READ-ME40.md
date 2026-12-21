# Five frames. 72 minutes.

The five orange arrows point to faint local brightness peaks in processed SOHO/LASCO C2 images. They were picked during a search through many possible paths. We cannot tell whether one physical object caused them. The separate white pointer identifies a previously reported comet.

## Check the images

1. Start with the eight files in the folder named C2. These are the original 1024 × 1024 display images from NASA ISWA. The time in the filename is UTC on 21 December 2026.
2. Use the same area near the lower left of each image. The faint pattern is easiest to see after subtracting the temporal background. The files in the folder named Residuals show the processed region without arrows. Their top left corresponds to pixel (0, 640) in the original image.
3. Each position below counts from the upper left of the original image, using zero for the first pixel. The five observations span 72 minutes. The second and third are 38 minutes apart.

| UTC | x | y |
| --- | --- | --- |
| 00:36 | 79 | 912 |
| 00:48 | 84 | 901 |
| 01:26 | 93 | 873 |
| 01:36 | 96 | 865 |
| 01:48 | 100 | 856 |

None of the next three exposures passed the same local check at the forecast position. The earlier GOES-19 data gave no clear independent match. A fresh observation from another instrument would be useful. Reprocessing the same exposures can test the analysis, but it cannot establish independent detection.

SOHO-weak-track.csv contains the longer 22-exposure sequence including misses. NOTES.md explains the search and its limitations. CREDITS.md lists the sources. Story40.jpg shows the video at 24 points. The remaining files document the edit and underlying image inventory.

LASCO data courtesy of the SOHO/LASCO consortium. SOHO is a joint ESA and NASA project. Additional camera data from NOAA.

## What the last ten seconds show

Each triptych reuses a single residual image. The three views apply a contrast stretch, its negative and a false-color scale. Their agreement is expected because all three start with the same pixel values. These views help inspect brightness, and provide no extra observations.

The position map uses the 01:48 UTC image as a common background for five separate measurements. Between the first and last positions the image coordinates changed by 21 pixels to the right and 56 pixels upward. Using (512, 512) as the approximate solar centre, the five radial distances are 589.5, 578.4, 553.1, 545.6 and 536.7 pixels. The radius decreases in the pictures. No orbit, physical speed or distance from the Sun can be inferred from this display alone.
