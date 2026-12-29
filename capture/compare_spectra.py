"""Collect a bracketed comparison using six independently supplied example CCSS files."""

import csv
import ctypes as ct
import datetime as dt
import hashlib
import json
import os
import re
import subprocess as sp
import sys
import time
from pathlib import Path

import measure as m
import numpy as np
from color_measure import chart, rec
from itp import itp

out = m.root / "Spectrum-comparison"
examples = {
    "Gigabyte G34WQC": "bffd6f41a1db910db463ed6bcdf3ac3a",
    "Dell S3422DWG": "03bc343d94223e2db29482bcc56669c2",
    "MSI MAG342CQRV": "45e1af39201369b98e58f58fb17a0323",
    "AOC CU34G4": "08dfdce360b86599c4531e056316b5c3",
}
local = Path(os.environ["APPDATA"]) / "ArgyllCMS"
settings = {
    "Generic": None,
    "WLED": local / "WLEDFamily_07Feb11.ccss",
    "PFS": local / "Panasonic VVX17P051J00.ccss",
    **{k: out / (k + ".ccss") for k in examples},
}


def cmd(k):
    return [str(m.spot), "-v", "-c1", "-e", "-yn", "-Yn", "-x", "-O"] + (
        ["-X", str(settings[k])] if k != "Generic" else []
    )


def observe(key):
    args = cmd(key) + ["-D4"]
    with sp.Popen(
        args,
        stdin=sp.PIPE,
        stdout=sp.PIPE,
        stderr=sp.PIPE,
        creationflags=sp.CREATE_NO_WINDOW,
    ) as proc:
        try:
            start = time.monotonic()
            while True:
                try:
                    o, dbg = proc.communicate(timeout=0.12)
                    break
                except sp.TimeoutExpired:
                    m.check(m.renderer.pump())
                    if time.monotonic() - start > 15:
                        raise
        finally:
            if proc.poll() is None:
                proc.kill()
    msg = o.decode(errors="replace")
    mm = re.search(
        r"Result is XYZ:\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+), Yxy:\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)",
        msg,
    )
    if proc.returncode != 0 or not mm or "i1Display3" not in msg:
        raise ValueError(msg[-300:])
    lines = dbg.decode(errors="ignore").splitlines()
    idx = max(i for i, s in enumerate(lines) if "Emissive matrix =" in s)
    mat = np.array(" ".join(lines[idx : idx + 3]).split("=")[1].split(), float).reshape(
        3, 3
    )
    return np.array(mm.groups(), float), mat


def run():
    if sys.argv[1:] != ["--measure"]:
        sys.exit("Confirm the HDR profile and meter, then pass --measure.")
    for key, path in settings.items():
        if path:
            data = path.read_bytes().replace(b"\r\n", b"\n")
            assert data.startswith(b"CCSS")
            if key in examples:
                assert (
                    hashlib.md5(
                        re.sub(b"(?m)^CREATED.*$", b"", data.rstrip()),
                        usedforsecurity=False,
                    ).hexdigest()
                    == examples[key]
                )
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    raw = out / ("meter-" + stamp + ".csv")
    print(raw, flush=True)
    matrices = {}
    patches = list(chart())
    m.renderer.drawrgb.argtypes = [ct.c_float] * 3 + [ct.c_int]
    ids = [1, 29, 35, 60, 62, 23, 26, 54, 56, 28, 34, 17, 62, 60, 35, 29, 1]
    try:
        m.check(m.renderer.start())
        with raw.open("x", newline="") as f:
            w = csv.writer(f)
            w.writerow(
                [
                    "block",
                    "patch_id",
                    "group",
                    "patch",
                    "ref_white",
                    "ref_X",
                    "ref_Y",
                    "ref_Z",
                    "correction",
                    "X",
                    "Y",
                    "Z",
                    "Y_check",
                    "x",
                    "y",
                    "dE_ITP",
                    "timestamp",
                ]
            )
            for n, i in enumerate(ids):
                group, label, level, t = patches[i - 1]
                m.check(m.renderer.drawrgb(*map(float, np.linalg.solve(rec, t)), 10))
                m.settle(0.8)
                order = list(settings)[1:]
                s = n % len(order)
                order = order[s:] + order[:s]
                if i in ids[:n]:
                    earlier = ids.index(i)
                    s = earlier % len(order)
                    order = list(settings)[1:]
                    order = (order[s:] + order[:s])[::-1]
                result = []
                for k in ["Generic"] + order + ["Generic"]:
                    a, mat = observe(k)
                    if k in matrices:
                        assert np.array_equal(mat, matrices[k])
                    elif k != "Generic":
                        assert not np.array_equal(mat, matrices["Generic"])
                    matrices[k] = mat
                    de = 720 * np.linalg.norm(itp(t) - itp(a[:3]))
                    if i == 1 and not 145 < a[1] < 260:
                        raise ValueError("Unexpected white")
                    result.append((k, round(float(de), 2)))
                    w.writerow(
                        [
                            n + 1,
                            i,
                            group,
                            label,
                            level,
                            *t,
                            k,
                            *a,
                            de,
                            dt.datetime.now().isoformat(timespec="milliseconds"),
                        ]
                    )
                    f.flush()
                if n == 0:
                    raw.with_suffix(".json").write_text(
                        json.dumps(
                            {k: v.tolist() for k, v in matrices.items()}, indent=2
                        )
                    )
                print(
                    f"{n + 1}/{len(ids)} {i} {label} {level}",
                    dict(result),
                    "drift",
                    round(result[-1][1] - result[0][1], 2),
                    flush=True,
                )
    finally:
        m.renderer.finish()


if __name__ == "__main__":
    run()
