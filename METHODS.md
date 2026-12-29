# Methods and data guide

[Results](README.md) · [Offline report index](index.html) · [Optional meter setup](capture/README.md)

## Reproduce the analysis

No meter, Windows installation or profile changes are needed. From the extracted repository, use Python 3.11 or newer in an environment with NumPy and SciPy. On Windows, use `py` if that is your Python launcher.

```sh
python -m pip install -r requirements.txt
python analysis/verify.py
python analysis/fit.py
```

[verify.py](analysis/verify.py) summarizes the recorded SDR ΔE00 columns and luminance readings, reconstructs the HDR test targets, and checks the saved ΔE ITP scores against an independent calculation from XYZ. It also checks the physical reading order, bracket averages and matrix estimates. [fit.py](analysis/fit.py) rebuilds all three sets of MHC2 parameters in memory and compares every matrix coefficient and lookup-table entry with the values extracted from the test files. Neither script installs a profile or drives the display.

Expected checks include 51 paired SDR rows, 40 brightness readings, 4 × 67 HDR chart rows, 136 physical correction readings and 448 modeled values. The v3 mean ΔE ITP should be 3.516 on the base 51. Last-place numerical differences can depend on the math libraries.

## Equipment and scope

| Component | Configuration |
| --- | --- |
| Display | Sansui S34GC8QS, 3440 × 1440. EDID manufacturer XEC, hardware ID `DISPLAY\XEC1954`, week 33 of 2026 |
| Signal | Windows, GeForce RTX 3060, 200 Hz for HDR, Windows reported RGB 8 bits/channel, Night light and AI PQ off |
| Meter | X-Rite i1Display Pro (i1Display3), centered in contact with the screen, diffuser clear |
| Software | DisplayCAL 3.10.1, ArgyllCMS 3.5.0 spotread, Windows HDR Calibration, custom Direct3D 11 patch renderer |
| Correction | Generic LCD non-refresh for the main runs. Six alternative samples only during the dedicated comparison |

The hardware ID identifies the display to Windows. It cannot establish the installed panel or backlight. The experiment did not measure uniformity, viewing angles, response time, flicker, long-term brightness or every application’s HDR behavior.

## SDR

The extended verification test compared 51 RGB triplets with the installed profile at both refresh rates, without a simulation profile. [refresh.csv](sdr/refresh.csv) contains relative Lab for both runs and the profile, plus the two profile errors and the direct measured difference. [60Hz.csv](sdr/60Hz.csv) also contains ΔE76 for the first run. The [comparison](sdr/refresh.html) records luminance, contrast and white-point errors separately. Relative Lab normalizes each run to its white, which explains why the white row differs from the separate white-point check.

The profile creation self-check was mean 0.08, RMS 0.28, maximum 2.67 ΔE76. This is an internal fit statistic. The later verification used ΔE00. The gamut coverage and volume figures in the README came from the DisplayCAL completion screen. No absolute accuracy claim follows from using the same meter for calibration and verification.

## HDR data

The renderer sent linear FP16 scRGB patches to the Windows HDR desktop at 80 nominal cd/m² per unit. Colored patches covered 10% of screen area on black. The [brightness sweep](hdr/Sansui-HDR-readings.csv) used both 10% and full-screen white. `input_nits` is the requested signal, `measured_nits` is measured Y, and `exposure_end_seconds` is the elapsed time since that patch was drawn. Repeated levels within a sweep were sometimes held on screen. Broad and fine passes used different sequences.

For each scored chart, `ref_X/Y/Z` are absolute target tristimulus values. Uppercase `X,Y,Z` are meter readings, lowercase `x,y` are chromaticities. Use a case-sensitive CSV reader. `elapsed_s` is relative to the first reading of the file. The linear drive columns are in 80-times-scRGB units and can be negative for wide-gamut colors.

| IDs | Target |
| --- | --- |
| 1–21 | D65 white, ideal black and 19 grays at 5% code increments |
| 22–51 | 30 colors using Rec.709 primaries, sRGB decoding and 203 cd/m² reference white |
| 52–57, 58–63 | P3-D65 primary and secondary colors at 203 and 350 cd/m² reference white |
| 64–66 | 300, 380 and 420 cd/m² white |
| 67 | Repeat of white #1 for drift. Omitted from means |

A reference white of 203 sets the scale for the colored patches. The luminance of pure blue is much lower. The blue/magenta subset uses IDs 28, 29, 34, 35, 54, 56, 60 and 62 across both gamuts. It overlaps the other groups.

The [BT.2124 calculation](capture/itp.py) converts absolute XYZ to BT.2020 RGB, LMS and PQ ICtCp, halves the Ct difference and multiplies the Euclidean distance by 720. ΔE ITP includes luminance. The extra `dE_ITP_matched_Y` column rescales measured XYZ to the target Y when available. The supplementary HDR ΔE00 scores use a fixed 203 cd/m² D65 reference for both samples. Avoid direct comparisons between SDR profile errors, HDR ΔE00 and HDR ΔE ITP.

The v3 black reading was about 0.121 cd/m² against ideal zero, scoring 48.78 ΔE ITP. Black stays in both the 51- and 66-patch means. The 20-patch white and gray group excludes it.

### Profile development

- [Windows baseline](hdr/HDR-color-scores.csv) used the profile made with Windows HDR Calibration. No factory-default measurement is implied.
- [v1](hdr/HDR-v1-scores.csv) used a least-squares fit on the base patches, near-white neutral anchoring and monotone cubic interpolation for the three curves.
- [v2](hdr/HDR-v2-scores.csv) retained the curves and changed the matrix with a neutral-preserving adjustment to target blue and magenta.
- [v3](hdr/HDR-v3-scores.csv) adjusted the matrix and upper curves. The paired retest of six mixed colors averaged 2.03 ΔE ITP under v2 and 1.20 under v3. These mixtures were outside the 66-target summary.

[Parameter files](hdr/parameters) contain signed fixed-point integers. Divide by 65,536 to decode the 3 × 4 matrix and each channel's curve. The baseline has two entries per curve and v1–v3 have 1,024. The scripts retain chosen tuning constants. They reproduce these adjustments for this data set and do not optimize a new monitor.

[Baseline/v1](hdr/HDR-comparison.csv), [through v2](hdr/HDR-v2-comparison.csv) and [v2/v3](hdr/HDR-v3-comparison.csv) comparisons include extra checks. [Experiment logs](hdr/experiments) include individual gain tests, brief profile checks, simulated candidate inputs measured with an earlier profile active, and paired repeats. Treat preview rows as exploratory. Use the four scored charts for final comparisons. The gain tests read back changed RGB values, but lowering red and green two steps produced at most 0.23 ΔE ITP shift in the three-level check, comparable to variation after restoring the settings.

## Correction comparison

The later v3 session used 17 blocks, each with eight readings. A generic reading bracketed each side of six sample corrections. Their order rotated, with reversed order for repeated targets. The two generic XYZ values were averaged for each block. For changes relative to generic, time interpolation between the brackets accounted for drift. Repeat blocks were averaged for the published chart. Generic white moved from about 207 to 204 cd/m² over the session. This separate session explains why the generic score can differ slightly from the full v3 run.

- [meter.csv](hdr/corrections/meter.csv) contains all 136 physical readings. [meter.json](hdr/corrections/meter.json) holds Argyll's seven rounded sensor matrices for this individual meter.
- [Spectral-comparison.csv](hdr/corrections/Spectral-comparison.csv) separates 119 `Live` rows (17 blocks × 7 settings) from 448 `Estimated` rows (64 targets × 7 settings).
- The estimates apply each sample matrix to the inferred sensor response from the earlier v3 XYZ and generic matrix. Negative XYZ components were clamped to zero. Two P3 reds (#52 and #58) had zero recorded Z and were excluded. This 64-patch estimate differs from the measured 66-patch chart.
- The [report](hdr/corrections/Spectral-comparison.html) identifies the two family samples and links to four community samples. Those labels describe the example spectra. No sample has been confirmed for this Sansui.

The same generic correction was used to tune and score the main profiles. A profile can partly compensate for a meter mismatch. A lower score with a particular correction cannot independently validate it. Factory xy coordinates could help compare primaries, but a display-specific CCSS requires spectral data. Reference spectrometer measurements of this panel in the tested mode would be particularly useful.

### Technical references

[Microsoft on Windows HDR rendering](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range) · [Microsoft MHC2](https://learn.microsoft.com/en-us/windows/win32/wcs/display-calibration-mhc) · [ITU-R BT.2124](https://www.itu.int/rec/R-REC-BT.2124/en) · [ArgyllCMS correction guide](https://www.argyllcms.com/doc/ccxxmake.html) · [DisplayCAL corrections database](https://colorimetercorrections.displaycal.net/)
