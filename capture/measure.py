"""Measure HDR patches on the single Sansui. Run only with the i1Display3 centered."""

import csv
import ctypes as ct
import datetime as dt
import os
import re
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent
spot = Path(os.environ["SPOTREAD"]).resolve(strict=True)
renderer = ct.CDLL(str(root / "patch.dll"))
renderer.draw.argtypes = [ct.c_float, ct.c_int]
renderer.finish.restype = None


def check(rc):
    if rc:
        raise RuntimeError(f"Display check or rendering stopped ({rc})")


def settle(duration):
    end = time.monotonic() + duration
    while time.monotonic() < end:
        check(renderer.pump())
        time.sleep(0.025)


def read():
    cmd = [str(spot), "-v", "-c1", "-e", "-yn", "-x", "-O"]
    with subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as p:
        end = time.monotonic() + 11
        try:
            while p.poll() is None:
                settle(0.05)
                if time.monotonic() > end:
                    raise TimeoutError(
                        "Check the meter and diffuser before trying again."
                    )
            msg = p.stdout.read().decode(errors="replace")
            m = re.search(
                r"Result is XYZ:\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+), Yxy:\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)",
                msg,
            )
            if p.returncode or not m or "i1Display3" not in msg:
                raise RuntimeError("No valid i1Display3 result. " + msg[-330:])
            return [float(s) for s in m.groups()]
        finally:
            if p.poll() is None:
                p.kill()


def run():
    listing = subprocess.run(
        [str(spot), "-?"],
        check=False,
        capture_output=True,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if not re.search(rb"1 = 'hid:[^\n]*i1 DisplayPro", listing.stderr + listing.stdout):
        raise RuntimeError("i1Display3 not detected at port 1")
    if sys.argv[1:] == ["--check-meter"]:
        print("Meter response (no reference patch):", read(), flush=True)
        return
    if sys.argv[1:] not in (["--measure"], ["--refine"]):
        sys.exit("Specify --measure for bright HDR windows. Escape stops the test.")
    path = root / dt.datetime.now().strftime("HDR-%Y%m%d-%H%M%S.csv")
    tests = [
        (
            10,
            [0, 100, 200, 300, 350, 380, 400, 420, 420, 420, 450, 500, 600, 1000, 420],
        ),
        (100, [420, 420, 420, 600, 1000, 1000, 420]),
    ]
    if sys.argv[1:] == ["--refine"]:
        tests = [
            (
                10,
                [
                    0,
                    0.05,
                    0.1,
                    0.2,
                    390,
                    400,
                    410,
                    415,
                    420,
                    425,
                    430,
                    435,
                    440,
                    450,
                    430,
                    420,
                    410,
                    400,
                ],
            )
        ]
    try:
        check(renderer.start())
        with path.open("x", newline="") as f:
            out = csv.writer(f)
            out.writerow(
                [
                    "window_pct",
                    "input_nits",
                    "exposure_end_seconds",
                    "X",
                    "Y",
                    "Z",
                    "measured_nits",
                    "x_chromaticity",
                    "y_chromaticity",
                    "timestamp",
                ]
            )
            print(path, flush=True)
            last = None
            for size, levels in tests:
                for level in levels:
                    if last != (size, level):
                        check(renderer.draw(level, size))
                        last = (size, level)
                        since = time.monotonic()
                        settle(1.0 if size == 100 or level == 0 else 0.68)
                    xyz = read()
                    sec = round(time.monotonic() - since, 2)
                    out.writerow(
                        [
                            size,
                            level,
                            sec,
                            *xyz,
                            dt.datetime.now().isoformat(timespec="seconds"),
                        ]
                    )
                    f.flush()
                    print(
                        f"{size:3}% {level:4} input -> {xyz[3]:7.3f} cd/m2 at {sec}s",
                        flush=True,
                    )
                    if level == 100 and not 15 < xyz[3] < 350:
                        raise RuntimeError(
                            "Implausible reference reading, check placement."
                        )
    finally:
        renderer.finish()


if __name__ == "__main__":
    run()
