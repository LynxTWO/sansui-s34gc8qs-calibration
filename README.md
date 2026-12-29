# Sansui S34GC8QS | SDR and HDR measurements

**One 34-inch ultrawide · 3440 × 1440 · Windows · 28 December 2026**

I wanted to know whether I could keep my 60 Hz SDR calibration at 200 Hz, what the Windows HDR Calibration app's 420-nit setting meant in practice, and why saturated blue still looked so far off on the meter.

On this unit **I kept 200 Hz**. All 51 SDR checks stayed below 1 ΔE00 against the same display profile. In HDR, a 420-nit signal produced about **387 cd/m²** in short white-patch tests. A custom Windows HDR profile brought grays much closer to target, but saturated blue remained difficult to reproduce.

[Owner setup](#settings-to-try-on-your-own-unit) · [Methods and data guide](METHODS.md) · [Download reports and data](https://github.com/LynxTWO/sansui-s34gc8qs-calibration/archive/refs/heads/main.zip) · [Compare your unit](https://github.com/LynxTWO/sansui-s34gc8qs-calibration/issues)

## Settings to try on your own unit

Record your current settings first. These values come from one sample with a user-adjustable color temperature. Different units, rooms and picture modes can need different values.

| Setting | SDR used here | HDR used here |
| --- | --- | --- |
| Windows HDR | Off | On |
| Refresh rate | Calibrated at 60 Hz, checked again at 200 Hz | 200 Hz |
| Monitor | Brightness 28, contrast 50, red 45, green 47, blue 50 | AI PQ off, RGB gain controls unavailable in the menu |
| Targets | D65, gamma 2.2, 120 cd/m² | D65, 203 cd/m² reference white for the base chart |
| Profile | DisplayCAL XYZ LUT + matrix | Separate Windows HDR Calibration profile, then three custom revisions |

1. With HDR off, select a picture mode with adjustable RGB gains. Use a meter to bring the RGB bars together, then adjust brightness again. On this unit the last manual check read 118.78 cd/m² before software calibration.
2. Calibrate and profile in DisplayCAL. For a comparable check, select the installed display profile, the extended verification chart and no simulation profile. Verify at the refresh rate you actually use.
3. Enable HDR separately. Set the Windows HDR Calibration patterns by eye on your own screen. Keep your SDR profile and record which HDR profile you selected. A value of 420 was the visual clipping estimate on this unit.
4. Verify the mode and profile again after switching. Saturation didn't serve as an RGB gain control. Changes to the reported gain values during a short HDR test produced shifts comparable to repeated readings.

## SDR at 60 and 200 Hz

| Center measurement | 60 Hz | 200 Hz |
| --- | ---: | ---: |
| Mean error against profile, ΔE00 | 0.156 | 0.227 |
| Maximum error, ΔE00 | 0.690 | 0.707 |
| White, cd/m² | 118.25 | 118.03 |
| Black, cd/m² | 0.0433 | 0.0431 |
| Contrast | 2,731∶1 | 2,740∶1 |

The **direct difference between the two runs** averaged 0.177 ΔE00 and peaked at 0.495. Each run used its own white for relative Lab values. The scores describe how well this display matched its profile. A low score can coexist with limited gamut coverage.

DisplayCAL estimated 93.9% sRGB, 84.2% Adobe RGB and 86.2% DCI-P3 **coverage**. The corresponding **volumes** were 132.9%, 91.5% and 94.1%. The extra volume includes colors outside the target gamut. These values came from the profiling summary using a generic correction.

[Paired SDR readings](sdr/refresh.csv) · [Sortable comparison](sdr/refresh.html)

## HDR brightness

| White area | Readings at 420 input | Mean output at 420 | Highest output in sweep |
| --- | ---: | ---: | ---: |
| 10% | 6 | 386.87 cd/m² | 389.83 cd/m² |
| Full screen | 4 | 387.12 cd/m² | 389.05 cd/m² |

Output flattened near the visual clipping setting. The chart runs later measured about 383 cd/m² at 420 input. These short readings include Windows, GPU and display processing. Sustained brightness and individual games could differ.

[40 brightness readings](hdr/Sansui-HDR-readings.csv) · [Signal sweep](hdr/Sansui-HDR-results.html) · [RGB control check](hdr/RGB-HDR-comparison.csv)

## What changed across the HDR profiles?

Mean **ΔE ITP** against absolute targets, lower is closer. The baseline used the Windows HDR Calibration app. The three experimental profiles used the same peak metadata. These measurements include tuning patches and use the same i1Display3 in generic LCD mode.

| Patch set | Baseline | v1 | v2 | v3 |
| --- | ---: | ---: | ---: | ---: |
| Base 51 including black | 13.17 | 5.07 | 3.96 | **3.52** |
| White and 19 grays | 6.97 | 0.62 | 0.79 | **0.60** |
| 30 Rec.709 colors | 16.11 | 6.58 | 4.57 | **3.95** |
| 12 P3-D65 colors | 16.71 | 14.64 | **14.36** | 14.50 |
| 8 blue and magenta targets | 24.93 | 21.73 | **20.22** | 20.58 |
| All 66 distinct targets | 13.67 | 6.83 | 5.92 | **5.60** |

**v3 gave the lowest overall error.** Its 203-nit white measured 202.94 cd/m² at x 0.3131, y 0.3291. Compared with v2, 46 of 66 targets improved and 20 worsened. All eight blue and magenta targets measured slightly better with v2. Some P3 magentas were closer to the baseline target before any custom adjustment. Small differences can reflect drift.

[Baseline](hdr/HDR-color-report.html) · [v1](hdr/HDR-profile-comparison.html) · [v2](hdr/HDR-v2-report.html) · [v3](hdr/HDR-v3-report.html) · [Paired v2/v3 readings](hdr/HDR-v3-comparison.csv)

## How much did the meter correction matter?

![Seven correction settings with v3 fixed. Red ranged from 1.33 to 13.35 ΔE ITP, magenta from 6.34 to 11.22 and blue from 21.57 to 22.88.](hdr/corrections/ranges.svg)

We held the display and v3 profile fixed for **136 physical readings**. Switching the assumed backlight spectrum moved red and magenta substantially. Blue stayed far from target across all seven settings. None of the six sample corrections is a confirmed match for this monitor. Selecting the one with the lowest error would bias the result.

[Physical readings](hdr/corrections/meter.csv) · [Comparison report](hdr/corrections/Spectral-comparison.html) · [Measured and modeled rows](hdr/corrections/Spectral-comparison.csv)

## Explore the reports or reproduce the results

Download the ZIP above, extract it, then open [index.html](index.html) locally. GitHub shows the source of HTML files. The reports have their own charts and filters. The [methods guide](METHODS.md) explains how to run the offline analysis and the optional Windows measurement tools.

This study covers one unit, a single screen position and one Windows HDR output path. **The panel revision and backlight spectrum remain unconfirmed.** The results cannot establish a physical panel limit or the correct meter correction. The archive includes the numerical HDR adjustments for inspection. Installable profiles, device-specific settings scripts and third-party spectral files are excluded.

### Can you help identify the panel?

If you own an S34GC8QS, please [open an issue](https://github.com/LynxTWO/sansui-s34gc8qs-calibration/issues/new) with your hardware ID, production week, picture mode, meter, correction, patch size and results. Especially useful evidence would be a verified panel part number, factory primary and white-point coordinates with the mode identified, or measured white and RGB spectra from a spectrometer. Please remove serial numbers, account names and local paths from uploads.

Independent owner measurements. No manufacturer endorsement.
