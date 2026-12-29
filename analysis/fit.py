"""Rebuild the three experimental matrices and curves in memory. No ICC files required."""

import csv
import json
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator

root = Path(__file__).resolve().parents[1] / "hdr"
sys.path.insert(0, str(root.parent / "capture"))
from color_measure import bt, rec, white


def parameters(name):
    f = root / "parameters" / (name + ".json")
    d = json.loads(f.read_text())
    return np.array(d["matrix"])[:, :3] / 65536, np.array(d["curves"]) / 65536


def check(name, matrix, curves):
    expected = parameters(name)
    for arr, ref in zip((matrix, curves), expected):
        np.testing.assert_array_equal(np.rint(np.asarray(arr) * 65536), ref * 65536)
    print(name, "matrix and three 1024-entry curves match")


def pq(x):
    q = (x / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * q) / (1 + 2392 / 128 * q)) ** (2523 / 32)


def fit():
    with (root / "HDR-color-scores.csv").open() as f:
        data = list(csv.DictReader(f))
    X, Y = [
        np.array([[float(r[p + k]) for k in "XYZ"] for r in data]) for p in ("ref_", "")
    ]
    prior, _ = parameters("baseline")
    fit = np.linalg.lstsq(X[:51], Y[:51], rcond=None)[0].T
    estimate = prior @ np.linalg.inv(fit)
    # Anchor neutral axis using near-white measurements, keep the fitted chromatic axes.
    neutral = np.mean(Y[[18, 19, 20, 66]] / Y[[18, 19, 20, 66], 1:2], axis=0)
    goal = np.linalg.solve(bt, estimate @ white) / float((estimate @ neutral)[1])
    rgb = np.linalg.solve(bt, estimate @ bt)
    rgb += np.diag(goal - rgb.sum(axis=1))
    corr = bt @ rgb @ np.linalg.inv(bt)
    assert np.all((goal > 0.88) & (goal < 1.2)) and np.linalg.cond(corr) < 1.6
    # Smooth neutral tracking at low and middle levels, taper the correction near clip.
    levels = [
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        12,
        13,
        14,
        15,
        16,
        17,
        18,
        19,
        20,
        66,
        63,
    ]
    n = 1024
    curves = []
    for gain in goal:
        v = np.r_[0, Y[levels, 1], 320, 380, 420, 600, 1000, 10000]
        drive = np.r_[
            0,
            X[levels, 1] * gain,
            343 * gain,
            min(402 * gain, 418),
            428,
            600,
            1000,
            10000,
        ]
        x = pq(v * gain)
        y = pq(drive)
        x[0] = y[0] = 0
        x[-1] = y[-1] = 1
        lut = PchipInterpolator(x, y)(np.linspace(0, 1, n))
        assert (
            np.min(np.diff(lut)) > 0 and np.max(abs(lut - np.linspace(0, 1, n))) < 0.05
        )
        curves.append(lut)
    return corr, curves


def cmat(w):
    a, b, c, d, e, f = np.array(w) / 100
    return np.array([[a, -a - b, b], [c, -c - d, d], [e, f, -e - f]])


def invpq(p):
    q = p ** (32 / 2523)
    return 10000 * (np.maximum(q - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * q)) ** (
        16384 / 2610
    )


def candidate(N, T):
    # Linear BT.2020 drive adjustments per unit linear Rec.709, in percentage points.
    delta = (
        np.array([[-0.52, -0.05, 0.27], [0.33, -0.79, 0.61], [-0.13, -0.44, 0.24]])
        / 100
    )
    mat = N + bt @ delta @ np.linalg.inv(rec)
    # Blend to a highlight shoulder with slightly more blue headroom near 380 nits.
    grid = np.linspace(0, 1, 1024)
    levels = np.r_[0, 10, 35, 70, 120, 190, 260, 300, 335, 380, 420, 520, 1000, 10000]
    offsets = np.array(
        [
            [0, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
            [0, 0.1, 0],
            [0, 0.3, 0],
            [0, 0.5, 0.4],
            [0, 0.7, 0.8],
            [0, 0, 1.0],
            [0.8, -1.5, 5.0],
            [0.5, -0.3, 1.2],
            [0, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
        ]
    )
    new = np.linalg.solve(bt, mat @ white)
    a = []
    for j, g in enumerate(new):
        lum = invpq(grid)
        x = lum / g
        off = PchipInterpolator(levels, offsets[:, j])(np.clip(x, 0, 10000))
        y = pq(np.maximum(invpq(T[j]) + off, 0))
        y[0] = 0
        y[-1] = 1
        assert np.all(np.diff(y) > 0)
        a.append(y)
    return mat, np.array(a)


if __name__ == "__main__":
    check("v1", *fit())
    M, curves = parameters("v1")
    weights = [0.24, -0.32, 0.54, 1.04, 0.86, 2.64]
    check("v2", M + bt @ cmat(weights) @ np.linalg.inv(rec), curves)
    check("v3", *candidate(*parameters("v2")))
