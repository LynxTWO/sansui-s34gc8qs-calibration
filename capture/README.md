# Optional Windows capture

For the existing results, [use the offline checks](../METHODS.md) instead. No capture is needed to explore this study.

This source is specific to one active 3440 × 1440 display on Windows with HDR enabled. It draws **bright patches, including full-screen white** in the broad luminance test. Look away during the run if needed. Escape stops the renderer while it has focus. No tool here installs profiles, changes the active profile, drives monitor controls or enables HDR.

1. Use a 64-bit Windows Python environment with the [dependencies](../requirements.txt), ArgyllCMS (3.5.0 in the study) and the MSVC x64 developer tools with a Windows SDK.
2. In an x64 Developer Command Prompt in this directory, build the local renderer from source.

```bat
cl /nologo /EHsc /std:c++17 /O2 /LD patch.cpp /link user32.lib d3d11.lib dxgi.lib
```

3. Set `SPOTREAD` to the full path of your own ArgyllCMS spotread executable. For example, if spotread is on PATH, in PowerShell in this directory run `$env:SPOTREAD = (Get-Command spotread.exe).Source`. Use only the DLL you built here.
4. Check the intended profile, refresh rate and HDR mode yourself. Turn off Night light and dynamic enhancements. Place the i1Display3 flat at the center with the diffuser clear. The scripts expect the i1Display Pro at Argyll instrument index 1. Disconnect other meters if needed.
5. Choose one command at a time. Keep windows and overlays clear of the center. Check white and black for unexpected readings before interpreting the output.

| Command from this directory | Purpose |
| --- | --- |
| `python color_measure.py --check` | Preview target list and range without drawing anything |
| `python measure.py --check-meter` | Read the current screen once, with no reference patch |
| `python measure.py --measure` | 22 luminance readings, 10% and full field |
| `python measure.py --refine` | 18 readings near black and the highlight shoulder |
| `python color_measure.py --measure` | 66 HDR targets and a repeat white, with ΔE ITP |
| `python compare_spectra.py --measure` | 17 blocks, 136 readings with user-supplied files as described below |

Measurements create time-stamped CSVs in this directory or its `Spectrum-comparison` subfolder. Keep the test conditions with your files. Remove personal information before sharing. The original series used manual profile selection between runs. The public code reads the chart values from [the paired SDR export](../sdr/refresh.csv) and restores the original five-decimal precision for one-third and two-thirds codes.

## Optional spectral examples

The example corrections illustrate sensitivity to the assumed spectrum. None is recommended for the Sansui. The original setup used `WLEDFamily_07Feb11.ccss` and `Panasonic VVX17P051J00.ccss` under `%APPDATA%\ArgyllCMS`. If you have those files and want to reproduce the exact comparison, create `Spectrum-comparison` here and obtain the four matching files linked in the [correction report](../hdr/corrections/Spectral-comparison.html). Save as `Gigabyte G34WQC.ccss`, `Dell S3422DWG.ccss`, `MSI MAG342CQRV.ccss` and `AOC CU34G4.ccss`. The script checks the four database identifiers and expects the ArgyllCMS 3.5.0 debug matrix format. Keep Python assertions enabled. A different panel, profile, instrument or software version can change the results.
