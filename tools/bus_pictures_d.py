"""All pictures of the page of the double-deckers and the old buses (task 0888d), two at a time: ``tools/bus_sheet.py``, or ``tools/bus_painted.py`` where the app's own paint is to be seen.

    ~/venv/bin/python tools/bus_pictures_d.py --keep /tmp/made            (all of tasks/0888_page/d; "--only dc_front,oh_worn", "--width 700 --samples 8 --out /tmp/look" for a quick look)"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DC, DI, OC, OH = "sign=300_Emmen number=7684", "traffic=left sign=21_Kade number=753", "sign=52_Station number=52", "number=41"
TALL = "l1 floor=tall " + DI

# picture: type | size and choices | a named shot of tools/bus_sheet.py, or a camera (at, aim, lens, height by width) | more ("paint" = in the app's own paint)
PAGE = {
    "dc_corner": f"double_coach|l2 {DC}|corner|", "dc_front": f"double_coach|l2 {DC}|front|", "dc_rear": f"double_coach|l2 {DC}|rear|", "dc_back": f"double_coach|l2 {DC}|back|",
    "dc_side": f"double_coach|l2 {DC}|side|", "dc_right": f"double_coach|l2 {DC}|right|", "dc_right_open": f"double_coach|l2 open=all {DC}|right|", "dc_doors": f"double_coach|l2 open=all {DC}|doors|",
    "dc_screen": f"double_coach|l2 {DC}|screen|", "dc_door": f"double_coach|l2 open=front {DC}|door|", "dc_lamp": f"double_coach|l2 {DC}|lamp|", "dc_tail": f"double_coach|l2 {DC}|tail|",
    "dc_flaps": f"double_coach|l2 open_motor=100 {DC}|motor|", "dc_nose": f"double_coach|l2 open_front=100 {DC}|nose|", "dc_dusk": f"double_coach|l2 {DC}|corner|--dusk", "dc_grey": f"double_coach|l2 {DC}|corner|--grey",
    "dc_grey_rear": f"double_coach|l2 {DC}|rear|--grey", "dc_l1": f"double_coach|l1 {DC}|side|", "dc_near": f"double_coach|l2 {DC}|corner|--level near",
    "di_corner": f"double_city|{TALL}|14.0,9.0,1.80 -2.60,.20,2.10 58 .62|", "di_front": f"double_city|{TALL}|front|", "di_rear": f"double_city|{TALL}|rear|", "di_back": f"double_city|{TALL}|back|", "di_side": f"double_city|{TALL}|side|",
    "di_right": f"double_city|{TALL}|right|", "di_side_open": f"double_city|{TALL} open=all|side|", "di_screen": f"double_city|{TALL}|screen|", "di_door": f"double_city|{TALL} open=all|4.0,4.6,1.75 1.55,1.15,1.55 30 1.00|",
    "di_lamp": f"double_city|{TALL}|lamp|", "di_stairs": f"double_city|{TALL}|stairs|--dusk", "di_stairs_day": f"double_city|{TALL}|stairs|", "di_dusk": f"double_city|{TALL}|14.0,9.0,1.80 -2.60,.20,2.10 58 .62|--dusk", "di_grey": f"double_city|{TALL}|14.0,9.0,1.80 -2.60,.20,2.10 58 .62|--grey",
    "di_grey_rear": f"double_city|{TALL}|rear|--grey", "di_l2": "double_city|l2 sign=21_Kade number=753|corner|", "di_l2_side": "double_city|l2 sign=21_Kade number=753|right|", "di_near": f"double_city|{TALL}|14.0,9.0,1.80 -2.60,.20,2.10 58 .62|--level near",
    "oc_corner": f"old_city|l1 {OC}|corner|", "oc_front": f"old_city|l1 {OC}|front|", "oc_rear": f"old_city|l1 {OC}|rear|", "oc_back": f"old_city|l1 {OC}|back|", "oc_right": f"old_city|l1 {OC}|right|", "oc_right_open": f"old_city|l1 open=all {OC}|right|",
    "oc_doors": f"old_city|l1 open=all {OC}|doors|", "oc_screen": f"old_city|l1 {OC}|screen|", "oc_door": f"old_city|l1 open=front {OC}|door|", "oc_lamp": f"old_city|l1 {OC}|lamp|", "oc_window": f"old_city|l1 {OC}|window|",
    "oc_worn": f"old_city|l1 {OC}|11.2,6.4,1.75 -1.30,.25,1.50 40 .60|paint", "oc_worn_near": f"old_city|l1 {OC}|3.4,5.2,1.30 .2,1.2,1.00 40 .66|paint", "oc_dusk": f"old_city|l1 {OC}|corner|--dusk", "oc_grey": f"old_city|l1 {OC}|corner|--grey",
    "oc_l2": f"old_city|l2 {OC}|13.6,-9.4,2.0 -4.2,-.2,1.45 40 .52|", "oc_near": f"old_city|l1 {OC}|corner|--level near",
    "oh_corner": f"old_coach|l2 {OH}|11.2,6.4,1.75 -1.30,.25,1.60 40 .60|", "oh_front": f"old_coach|l2 {OH}|front|", "oh_rear": f"old_coach|l2 {OH}|rear|", "oh_back": f"old_coach|l2 {OH}|back|", "oh_right": f"old_coach|l2 {OH}|right|",
    "oh_right_open": f"old_coach|l2 open=all open_luggage=100 {OH}|right|", "oh_doors": f"old_coach|l2 open=all open_luggage=100 {OH}|doors|", "oh_screen": f"old_coach|l2 {OH}|screen|", "oh_door": f"old_coach|l2 open=front {OH}|door|",
    "oh_lamp": f"old_coach|l2 {OH}|lamp|", "oh_ribs": f"old_coach|l2 {OH}|1.6,4.6,1.95 -1.4,1.2,1.60 40 .66|", "oh_worn": f"old_coach|l2 {OH}|11.2,6.4,1.75 -1.30,.25,1.60 40 .60|paint scheme=line c1=RAL_1014 c2=RAL_3004 c3=RAL_3003 wear=worn",
    "oh_dusk": f"old_coach|l2 {OH}|corner|--dusk", "oh_grey": f"old_coach|l2 {OH}|corner|--grey", "oh_l1": f"old_coach|l1 {OH}|right|", "oh_near": f"old_coach|l2 {OH}|corner|--level near"}


def one(name, want):
    kind, size, cam, more = PAGE[name].split("|")
    out, t0 = os.path.join(want["out"], name + ".jpg"), time.time()
    if more.startswith("paint"):
        paint = ["--paint", more[6:]] if more[6:] else []
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "bus_painted.py"), f"{kind}|{size}|{cam}", out, "--width", want["width"], "--samples", want["samples"], *paint], capture_output=True, text=True, timeout=900)
        return f"{name} {time.time() - t0:.0f} s" if r.returncode == 0 else f"{name}: {(r.stderr or r.stdout)[-400:]}"
    with tempfile.TemporaryDirectory() as t:
        how = ["--shots", cam] if cam.isalpha() else ["--shots", "", "--cam", cam]
        keep = ["--keep", want["keep"]] if want["keep"] else []
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "bus_sheet.py"), kind, "--size", size, *how, *more.split(), "--out", t, "--width", want["width"], "--samples", want["samples"], *keep], capture_output=True, text=True, timeout=900)
        got = [f for f in os.listdir(t) if f.endswith(".jpg")]
        if len(got) != 1:
            return f"{name}: {(r.stderr or r.stdout)[-400:]}"
        with open(os.path.join(t, got[0]), "rb") as f, open(out, "wb") as g:
            g.write(f.read())
    return f"{name} {time.time() - t0:.0f} s"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    want = {"width": "1100", "samples": "48", "keep": "", "out": os.path.join(ROOT, "tasks", "0888_page", "d", "img"), "only": ""}
    for k in want:
        if "--" + k in argv:
            i = argv.index("--" + k)
            want[k] = argv[i + 1]
            del argv[i:i + 2]
    os.makedirs(want["out"], exist_ok=True)
    names = [n for n in PAGE if not want["only"] or n in want["only"].split(",") or n.split("_")[0] in want["only"].split(",")]
    with ThreadPoolExecutor(2) as pool:
        for said in pool.map(lambda n: one(n, want), names):
            print(said, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
