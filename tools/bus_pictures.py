"""All pictures of a page of buses in one go (task 0888c): ``tools/bus_sheet.py`` for each line of ``PAGES``, two at a time.

    ~/venv/bin/python tools/bus_pictures.py c --keep /tmp/made              (all of the page tasks/0888_page/c; "--only r_lamp,a_joint", "--width 700 --samples 8" for a quick look)"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# picture: type | size and choices | a named shot, or a camera (at, aim, lens, height by width) | more
PAGES = {"c": {
    "r_corner": "regional|l3|corner|", "r_rear": "regional|l3|-17.9,6.6,1.85 -6.9,.2,1.45 42 .60|", "r_front": "regional|l3|front|", "r_back": "regional|l3|back|",
    "r_side": "regional|l3|-3.95,30,1.6 -3.95,0,1.55 73 .34|", "r_right": "regional|l3|-3.95,-30,1.6 -3.95,0,1.55 73 .34|", "r_right_open": "regional|l3 open=all|-3.95,-30,1.6 -3.95,0,1.55 73 .34|",
    "r_doors": "regional|l3 open=all|doors|", "r_door": "regional|l3|door|", "r_screen": "regional|l3|6.6,2.7,1.95 2.10,.35,1.75 40 .72|", "r_lamp": "regional|l3|4.6,2.2,.98 2.32,.93,.60 58 .66|",
    "r_step": "regional|l3|-2.2,-6.0,1.75 -5.1,-1.2,1.50 36 .66|", "r_tail": "regional|l3|-13.1,3.0,1.35 -10.05,.92,1.00 46 .66|", "r_slats": "regional|l3|-10.6,-4.4,1.45 -8.95,-1.25,.95 44 .66|",
    "r_above": "regional|l3|above|", "h_corner": "regional|l2 floor=high|corner|", "h_right": "regional|l2 floor=high|-3.45,-30,1.6 -3.45,0,1.60 78 .36|", "h_rear": "regional|l2 floor=high|rear|", "h_flaps": "regional|l2 floor=high|1.6,6.2,1.7 -2.9,1.2,1.15 40 .66|",
    "r_motor": "regional|l3 open_motor=100 number=4711|-14.2,2.5,1.75 -10.0,.05,1.30 46 .70|", "r_nose": "regional|l3 open_front=100|5.2,1.7,1.45 2.4,.10,1.00 48 .70|", "h_open": "regional|l2 floor=high open_motor=70 open_luggage=100|-14.6,-7.6,2.0 -5.6,-.4,1.45 42 .60|",
    "r_cameras": "regional|l3 mirror=cameras|corner|", "r_each": "regional|l3 mirror=one_each mirror_shell=body|10.6,-7.2,1.85 -1.1,-.15,1.55 42 .60|", "r_choices": "regional|l3 sign=318_Station_Noord sign_colour=white number=4711 bumper=dark rim=cover|corner|",
    "r_dusk": "regional|l3|corner|--dusk", "r_dusk_doors": "regional|l3|doors|--dusk", "r_l1_corner": "regional|l1|corner|", "r_l1_side": "regional|l1|-2.75,30,1.6 -2.75,0,1.55 84 .38|",
    "r_grey": "regional|l3|corner|--grey", "r_stripes": "regional|l3|corner|--stripes", "r_grey_rear": "regional|l3|-17.9,6.6,1.85 -6.9,.2,1.45 42 .60|--grey", "r_stripes_rear": "regional|l3|-17.9,6.6,1.85 -6.9,.2,1.45 42 .60|--stripes",
    "r_near": "regional|l3|corner|--level near", "r_near_grey": "regional|l3|corner|--grey --level near",
    "a_corner": "articulated|l2|13.6,-9.4,2.0 -4.2,-.2,1.45 40 .52|--bend 14", "a_rear": "articulated|l2|-23.4,8.2,2.0 -8.6,.2,1.45 42 .52|--bend -14", "a_side": "articulated|l2|-6.6,38,1.6 -6.6,0,1.55 62 .25|",
    "a_right_open": "articulated|l2 open=all|-6.6,-38,1.6 -6.6,0,1.55 62 .25|", "a_curve": "articulated|l2|-1.5,-14.5,10.5 -6.4,-1.2,.9 36 .62|--bend 45", "a_joint": "articulated|l2|-4.4,-6.0,1.75 -7.65,-1.1,1.55 38 .72|", "a_in": "articulated|l2|-6.2,-6.4,1.75 -7.7,-1.0,1.50 40 .72|--bend 40",
    "a_out": "articulated|l2|-5.4,6.4,1.75 -7.7,.9,1.50 40 .72|--bend 40", "a_tip": "articulated|l2|-7.65,-11.5,1.5 -7.65,0,1.55 56 .50|--tip 3", "a_inside_bent": "articulated|l2|-5.9,0,1.95 -8.6,-.1,.85 20 .72|--bend 20 --dusk", "a_inside": "articulated|l2|-5.9,0,1.95 -8.6,0,.85 20 .72|--dusk",
    "a_table": "articulated|l2|-6.6,-2.6,3.4 -7.72,0,.4 34 .72|--bend 30 --without ROOF,CEILING,LIGHT,BELLOWS,SIDE,WINDOW,POST,DOOR", "a_below": "articulated|l2|-7.1,-2.3,.10 -7.75,0,.33 26 .60|--bend 25", "a_grey": "articulated|l2|-6.2,-6.4,1.75 -7.7,-1.0,1.50 40 .72|--bend 40 --grey",
    "a_near": "articulated|l2|-6.2,-6.4,1.75 -7.7,-1.0,1.50 40 .72|--bend 40 --level near", "a_dusk": "articulated|l2|13.6,-9.4,2.0 -4.2,-.2,1.45 40 .52|--bend 14 --dusk", "a_l1": "articulated|l1|-6.3,-38,1.6 -6.3,0,1.55 62 .25|",
    "a_l3": "articulated|l3 permit=own|17.5,-13.5,3.4 -8.2,.6,1.2 46 .44|--bend 26,-20"}}


def one(page, name, want):
    kind, size, cam, more = PAGES[page][name].split("|")
    out = os.path.join(ROOT, "tasks", "0888_page", page, "img") if want["out"] is None else want["out"]
    with tempfile.TemporaryDirectory() as t:
        how = ["--shots", cam] if cam.replace("_", "").isalpha() else ["--shots", "", "--cam", cam]
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "bus_sheet.py"), kind, "--size", size, *how, *more.split(), "--out", t, "--width", want["width"], "--samples", want["samples"], *(["--keep", want["keep"]] if want["keep"] else [])],
                           capture_output=True, text=True, timeout=900)
        got = [f for f in os.listdir(t) if f.endswith(".jpg")]
        if len(got) != 1:
            return f"{name}: {(r.stderr or r.stdout)[-400:]}"
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(t, got[0]), "rb") as f, open(os.path.join(out, name + ".jpg"), "wb") as g:
            g.write(f.read())
    return f"{name} ready"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    want = {"width": "1100", "samples": "48", "keep": "", "out": None, "only": ""}
    for k in want:
        if "--" + k in argv:
            i = argv.index("--" + k)
            want[k] = argv[i + 1]
            del argv[i:i + 2]
    page = argv[0]
    names = [n for n in PAGES[page] if not want["only"] or n in want["only"].split(",")]
    with ThreadPoolExecutor(2) as pool:
        for said in pool.map(lambda n: one(page, n, want), names):
            print(said, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
