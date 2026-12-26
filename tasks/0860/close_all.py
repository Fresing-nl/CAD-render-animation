"""Task 0860d, round 2: every kind close up beside today's form, from 1 m and from 3 m, and in grey. One program per kind and
picture, two at a time; pictures that are there already are kept.

    ~/venv/bin/python tasks/0860/close_all.py <folder>            makes the tiles
    ~/venv/bin/python tasks/0860/close_all.py <folder> --join     puts them together in tasks/0860/img
"""

from __future__ import annotations

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
# kind: (things, camera and target from 1 m, from 3 m)
SHOTS = {
    "workbench": ("workbench:1002", ("0.05,-1.15,1.62", "0.42,-0.05,0.98"), ("0.8,-3.0,1.7", "0,0,0.95")),
    "cabinet": ("cabinet:2", ("0.05,-1.45,1.55", "0.02,0,1.15"), ("0.9,-3.0,1.65", "0.05,0,0.95")),
    "bin": ("bin:0", ("0.3,-1.15,1.55", "0.0,0,0.72"), ("0.9,-2.8,1.65", "0,0,0.5")),
    "pallet": ("pallet:0", ("-1.0,-1.15,0.55", "-0.35,-0.3,0.22"), ("1.1,-2.8,1.6", "0,0,0.5")),
    "shelf": ("shelf:0", ("0.2,-1.25,1.4", "0.0,0,1.05"), ("0.9,-2.9,1.65", "0,0,0.9")),
    "screen": ("screen:1", ("-0.45,-1.05,1.75", "-0.62,0,1.55"), ("0.9,-3.0,1.6", "0,0,0.95")),
    "steel_rack": ("steel_rack:0", ("-3.55,-1.35,1.65", "-2.65,-0.35,1.25"), ("-3.9,-3.0,1.75", "-1.6,0,1.3")),
    "racking": ("racking:0", ("0.75,-1.95,1.80", "1.28,-1.12,1.72"), ("0.8,-4.2,1.7", "0.1,-0.8,1.5")),
    "desk": ("desk:0", ("0.35,-1.05,1.45", "0.1,0.1,0.85"), ("1.1,-2.8,1.65", "0,-0.1,0.65")),
    "drawers": ("drawers:1", ("0.45,-1.25,1.45", "0.0,-0.3,0.85"), ("1.0,-2.9,1.65", "0,0,0.6")),
    "gas_rack": ("gas_rack:0", ("0.3,-1.2,1.55", "0.15,0,1.2"), ("0.9,-2.9,1.65", "0,0,0.8")),
    "trolley": ("trolley:0", ("0.35,-1.15,1.35", "0.05,-0.1,0.75"), ("1.0,-2.9,1.65", "0,0,0.5")),
    "ibc": ("ibc:0", ("0.35,-1.4,0.95", "0.0,-0.4,0.4"), ("1.1,-3.0,1.65", "0,0,0.6")),
    "covered": ("covered:0", ("0.2,-1.75,1.5", "-0.1,-0.4,0.95"), ("1.4,-3.8,1.7", "0,0,0.85")),
    "weld_table": ("weld_table:0", ("0.2,-1.3,1.55", "-0.15,0,0.9"), ("1.0,-3.0,1.7", "0,0,0.65")),
    "trestles": ("trestles:0", ("-1.9,-1.3,1.35", "-1.05,-0.2,0.72"), ("1.4,-3.4,1.7", "0,0,0.6")),
    "pallet_truck": ("pallet_truck:0", ("1.05,-1.0,1.2", "0.25,0,0.35"), ("1.0,-2.7,1.6", "0,0,0.4")),
    "drums": ("drums:1", ("0.3,-1.4,1.55", "0.05,-0.2,0.75"), ("1.1,-3.0,1.65", "0,0,0.5")),
}
FORMS = {"1_near": (0, "--near"), "1_close": (0,), "1_grey": (0, "--grey"), "3_near": (1, "--near"), "3_close": (1,), "3_grey": (1, "--grey")}


def one(job):
    kind, form, out = job
    path = os.path.join(out, f"{kind}_{form}.png")
    if os.path.exists(path):
        return
    things, *cams = SHOTS[kind]
    k, *more = FORMS[form]
    cam, to = cams[k]
    if form.endswith("grey") and k == 1:
        return
    subprocess.run([sys.executable, "-W", "ignore", os.path.join(HERE, "close_sheet.py"), "--out", path, "--things", things, "--cam=" + cam, "--to=" + to,
                    "--lens", "28", "--threads", "2", "--samples", "24", "--res", "960", *more, *(["--sun", "250"] if "--grey" in more else [])],
                   stdout=subprocess.DEVNULL, timeout=240)


def join(out):
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "0635", "proto"))
    sys.path.insert(0, HERE)
    import things_sheet  # noqa: F401  (paths)
    import sheets as SH
    SH.TILES, SH.OUT = out, os.path.join(HERE, "img")
    names = {"workbench": "workbench", "bin": "skip", "steel_rack": "steel rack", "pallet_truck": "pallet truck", "gas_rack": "gas bottles", "ibc": "tank", "covered": "machine under a cover",
             "weld_table": "welding table", "screen": "welding screen"}
    ks = list(SHOTS)
    for tag, part in (("a", ks[:5]), ("b", ks[5:9]), ("c", ks[9:14]), ("d", ks[14:])):
        for d, words in (("1", "about 1 m"), ("3", "about 3 m")):
            rows = [[(f"{k}_{d}_{f}.png", names.get(k, k) + ", " + w) for f, w in (("near", "today"), ("close", "close-up"))] for k in part]
            SH.save(SH.grid(rows, 960, 540, heads=[f"today, from {words}", f"close-up form, from {words}"]), f"close_{d}m_{tag}.jpg", 82)
    rows = [[(f"{k}_1_grey.png", names.get(k, k)) for k in ks[i:i + 3]] for i in range(0, 18, 3)]
    SH.save(SH.grid(rows, 640, 360, heads=["", "", ""]), "close_grey.jpg", 84)


def main():
    out = os.path.abspath(sys.argv[1])
    os.makedirs(out, exist_ok=True)
    if "--join" in sys.argv:
        return join(out)
    jobs = [(k, f, out) for f in FORMS for k in SHOTS]
    with ThreadPoolExecutor(2) as p:
        list(p.map(one, jobs))


if __name__ == "__main__":
    main()
