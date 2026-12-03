"""Crops of the real-app shots (task 0481): each shot's side panel (UI) and left panel (TOOLS) at 100 %, from the
window picture and the regions' places in ``info_<tag>.json`` (Blender counts y from the bottom).

    ~/venv/bin/python tasks/0481/crops481.py <shots folder> <tag> [<out folder>]
"""
import json
import os
import sys

from PIL import Image


def main(src, tag, out=None):
    out = out or src
    info = json.load(open(os.path.join(src, f"info_{tag}.json")))
    for name, s in info["shots"].items():
        p = os.path.join(src, f"{name}_{tag}_window.png")
        if not os.path.exists(p):
            continue
        im = Image.open(p).convert("RGB")
        H = im.height
        for key in ("ui", "tools"):
            g = s.get(key)
            if not g:
                continue
            x, y, w, h = g
            im.crop((x, H - y - h, x + w, H - y)).save(os.path.join(out, f"{name}_{tag}_{key}.png"))


if __name__ == "__main__":
    main(*sys.argv[1:])
