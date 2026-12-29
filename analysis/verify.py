"""Recalculate the main results from the published data, without opening a display."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "capture"))
from color_measure import chart, rec
from itp import itp


def read(name):
    with (ROOT / name).open(encoding="utf8", newline="") as f:
        return list(csv.DictReader(f))


def xyz(row, prefix=""):
    return np.array([float(row[prefix + k]) for k in "XYZ"])


def delta(ref, measurement):
    return 720 * np.linalg.norm(itp(ref) - itp(measurement))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    sdr = read("sdr/refresh.csv")
    check([int(r["Patch"]) for r in sdr] == list(range(1, 52)), "SDR IDs")
    for column in ("60 Hz vs profile", "200 Hz vs profile", "60 vs 200 Hz measured"):
        values = [float(r[column + " (DE00)"]) for r in sdr]
        print(f"{column} / mean {mean(values):.4f}, max {max(values):.4f} DE00")

    levels = read("hdr/Sansui-HDR-readings.csv")
    check(len(levels) == 40, "HDR luminance count")
    for window in ("10", "100"):
        subset = [r for r in levels if r["window_pct"] == window]
        at420 = [float(r["Y"]) for r in subset if float(r["input_nits"]) == 420]
        peak = max(float(r["Y"]) for r in subset)
        print(
            f"{window}% / 420 input mean {mean(at420):.2f} ({len(at420)} readings), peak {peak:.2f}"
        )

    targets = list(chart())
    focus = [27, 28, 33, 34, 53, 55, 59, 61]  # zero-based
    print(
        "HDR mean DE ITP / base 51, all 66, white+grays, Rec.709 colors, P3, blue+magenta"
    )
    for version in ("color", "v1", "v2", "v3"):
        rows = read(f"hdr/HDR-{version}-scores.csv")
        check(len(rows) == len(targets) == 67, version)
        scores = []
        for i, (row, (group, label, level, target)) in enumerate(zip(rows, targets), 1):
            check(
                int(row["id"]) == i and row["group"] == group and row["patch"] == label,
                row,
            )
            np.testing.assert_allclose(target, xyz(row, "ref_"), atol=1e-6)
            drive = [float(row["linear_" + k]) for k in "RGB"]
            np.testing.assert_allclose(target, rec @ drive, atol=1e-6)
            score = delta(xyz(row, "ref_"), xyz(row))
            check(abs(score - float(row["dE_ITP"])) < 0.001, (version, i, score))
            scores.append(score)
        e = np.array(scores)
        print(
            "baseline" if version == "color" else version,
            *(
                f"{group.mean():.3f}"
                for group in [
                    e[:51],
                    e[:66],
                    e[[0, *range(2, 21)]],
                    e[21:51],
                    e[51:63],
                    e[focus],
                ]
            ),
        )

    meter = read("hdr/corrections/meter.csv")
    tab = read("hdr/corrections/Spectral-comparison.csv")
    matrices = json.loads((ROOT / "hdr/corrections/meter.json").read_text())
    lookup = {(r["block"], r["id"], r["correction"]): r for r in tab}
    check(
        len(meter) == 136 and len(tab) == len(lookup) == (17 + 64) * 7,
        "correction counts",
    )
    for n in range(17):
        block = meter[n * 8 : n * 8 + 8]
        patch = block[0]["patch_id"]
        check({r["patch_id"] for r in block} == {patch}, n)
        check({r["correction"] for r in block} == set(matrices), n)
        check(block[0]["correction"] == block[-1]["correction"] == "Generic", n)
        for j, r in enumerate(block):
            check(int(r["block"]) == n + 1, n)
            np.testing.assert_allclose(
                xyz(r, "ref_"), targets[int(patch) - 1][3], atol=1e-6
            )
            check(
                abs(delta(xyz(r, "ref_"), xyz(r)) - float(r["dE_ITP"])) < 0.001, (n, j)
            )
            if j < 7:
                expected = xyz(r) if j else (xyz(r) + xyz(block[-1])) / 2
                line = lookup[str(n + 1), patch, r["correction"]]
                check(line["source"] == "Live", line)
                np.testing.assert_allclose(xyz(line), expected)
    for r in tab:
        if r["source"] == "Estimated":
            i = int(r["id"])
            check(i not in (52, 58) and r["block"] == "0", i)
            signal = np.linalg.solve(matrices["Generic"], xyz(rows[i - 1]))
            predicted = np.maximum(matrices[r["correction"]] @ signal, 0)
            np.testing.assert_allclose(xyz(r), predicted, atol=1e-6)
        check(abs(delta(xyz(r, "ref_"), xyz(r)) - float(r["dE_ITP"])) < 0.001, r)

    print("Live DE ITP, averaging repeat blocks / red, blue, magenta")
    for key in matrices:
        print(
            key,
            *(
                f"{mean(float(r['dE_ITP']) for r in tab if r['source'] == 'Live' and r['id'] == pid and r['correction'] == key):.3f}"
                for pid in ("23", "29", "35")
            ),
        )
    print("Verified four chart runs, 136 physical readings and 448 modeled values.")


if __name__ == "__main__":
    verify()
