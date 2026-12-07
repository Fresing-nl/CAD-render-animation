"""Task 0562: the pick page's pictures from shots562.py's screenshots (ImageMagick) – the whole window 2560 px (JPEG) and
100 % crops (PNG): the side panel, a selected part, the hover, a joint shown, a measurement + a clash.

    python3 tasks/0562/page_pictures.py ~/p562 tasks/0562_page/img
"""
import json
import os
import subprocess
import sys

SRC, DST = sys.argv[1], sys.argv[2]
os.makedirs(DST, exist_ok=True)
MODES = ("dark", "fresing_light", "cool_light", "soft_light", "cool_dark")


def run(*a):
    subprocess.run(["convert", *a], check=True)


def crop(src, box, out, pad=30):
    x, y, w, h = box
    run(src, "-crop", f"{w + 2 * pad}x{h + 2 * pad}+{max(0, x - pad)}+{max(0, y - pad)}", "+repage", out)


for m in MODES:
    info = os.path.join(SRC, f"info_{m}.json")
    if not os.path.exists(info):
        continue
    shots = json.load(open(info))["shots"]
    p = lambda n: os.path.join(SRC, f"{m}_{n}.png")          # noqa: E731
    run(p("window"), "-quality", "86", os.path.join(DST, f"{m}_window.jpg"))
    ui = shots["panel_step4"]["ui"]
    run(p("panel_step4"), "-crop", f"{ui[2]}x700+{ui[0]}+{ui[1]}", "+repage", os.path.join(DST, f"{m}_panel.png"))
    for n in ("selected", "hover", "joint", "measure_clash"):
        if n in shots and shots[n].get("focus"):
            crop(p(n), shots[n]["focus"], os.path.join(DST, f"{m}_{n}.png"))
# the Stress model: whole window + the selected parts
for m in MODES:
    info = os.path.join(SRC, f"info_{m}_stress.json")
    if os.path.exists(info):
        run(os.path.join(SRC, f"{m}_stress_selected.png"), "-quality", "86", os.path.join(DST, f"{m}_stress.jpg"))
print(sorted(os.listdir(DST)))
