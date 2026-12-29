"""Measure absolute HDR targets with Windows scRGB in a center 10% window."""

import csv
import ctypes as ct
import datetime as dt
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parent

white = np.array([0.3127 / 0.329, 1, 0.3583 / 0.329])


def matrix(xy):
    p = np.array([[x, y, 1 - x - y] for x, y in xy]).T
    return p @ np.diag(np.linalg.solve(p, white))


rec = matrix([(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)])
p3 = matrix([(0.68, 0.32), (0.265, 0.69), (0.15, 0.06)])
bt = matrix([(0.708, 0.292), (0.170, 0.797), (0.131, 0.046)])


def chart():
    names = {
        "100": "Red",
        "010": "Green",
        "001": "Blue",
        "011": "Cyan",
        "101": "Magenta",
        "110": "Yellow",
    }
    with (root.parent / "sdr" / "refresh.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            # Recover the five decimal places in verify_extended.ti1 for one and two thirds.
            precise = {33.3333: 33.33333, 66.6667: 66.66667}
            codes = [float(row[k + " (%)"]) for k in ("Red", "Green", "Blue")]
            rgb = np.array([precise.get(v, v) for v in codes]) / 100
            v = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
            group = "Neutral" if np.ptp(rgb) == 0 else "Rec.709"
            label = " ".join(f"{x:g}" for x in rgb * 100)
            if group == "Neutral":
                label = (
                    f"Gray {100 * rgb[0]:g}%"
                    if 0 < rgb[0] < 1
                    else ("White" if rgb[0] else "Black")
                )
            elif np.isin(rgb, [0, 1]).all():
                label = names["".join(str(int(n)) for n in rgb)]
            yield group, label, 203, rec @ v * 203
    for level in (203, 350):
        for k, label in names.items():
            yield "P3-D65", label, level, p3 @ np.array(list(k), float) * level
    for level in (300, 380, 420):
        yield "Highlight", "White", level, white * level
    yield "Repeat", "White", 203, white * 203


def run():
    tests = list(chart())
    assert len(tests) == 67 and all(
        np.allclose(t[3], white * 203) for t in [tests[0], tests[-1]]
    )
    drives = np.array([np.linalg.solve(rec, t[3]) for t in tests])
    assert drives.min() > -250 and drives.max() < 1000 and np.isfinite(drives).all()
    if sys.argv[1:] == ["--check"]:
        print(len(tests), drives.min(), drives.max(), [t[1] for t in tests])
        return
    if sys.argv[1:] != ["--measure"]:
        sys.exit("Use --measure with the i1Display3 centered. Esc to stop.")
    import measure as m
    from itp import itp

    path = m.root / dt.datetime.now().strftime("color-%Y%m%d-%H%M%S.csv")
    m.renderer.drawrgb.argtypes = [ct.c_float] * 3 + [ct.c_int]
    try:
        m.check(m.renderer.start())
        with path.open("x", newline="") as f:
            print(path, flush=True)
            out = csv.writer(f)
            out.writerow(
                [
                    "id",
                    "group",
                    "patch",
                    "white_nits",
                    "linear_R",
                    "linear_G",
                    "linear_B",
                    "ref_X",
                    "ref_Y",
                    "ref_Z",
                    "X",
                    "Y",
                    "Z",
                    "nits",
                    "x",
                    "y",
                    "timestamp",
                    "dE_ITP",
                ]
            )
            for i, ((group, label, level, xyz), drive) in enumerate(
                zip(tests, drives), 1
            ):
                m.check(m.renderer.drawrgb(*map(float, drive), 10))
                m.settle(1 if i < 3 else 0.68)
                result = m.read()
                out.writerow(
                    [
                        i,
                        group,
                        label,
                        level,
                        *drive,
                        *xyz,
                        *result,
                        dt.datetime.now().isoformat(timespec="seconds"),
                        720 * np.linalg.norm(itp(xyz) - itp(result[:3])),
                    ]
                )
                f.flush()
                print(
                    f"{i} {group} {label} {xyz[1]:.2f} -> {result[1]:.3f} xy {result[4:]}",
                    flush=True,
                )
                if i == 1 and not 110 < result[1] < 310:
                    raise ValueError("Check reference white")
                if i == 2 and result[1] > 3:
                    raise ValueError("Check black")
    finally:
        m.renderer.finish()


if __name__ == "__main__":
    run()
