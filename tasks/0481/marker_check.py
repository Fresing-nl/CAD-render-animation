"""Task 0477 (task 0481: + its two new markers, any file pattern): does a user colour get in the way of the overlays that find marker colours in the side panel's pixels?

    ~/venv/bin/python tasks/0477/marker_check.py <folder with *_panel.png>

For every picture: the spots each marker colour gives with the lesson highlight's own test (``highlight.NEAR``: the
top 5 bits of each channel) and with 0244's (each channel within 4). A finished picture of a side panel holds no
marker (the overlays paint them over; no lesson ran in the preset pictures), so every spot found is a FALSE one –
what the overlay would take for a button, a header or a step that is not there.
"""
import glob
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import colour477 as C  # noqa: E402

NEAR = 0x00F8F8F8


def spots(px, rgb, how):
    if how == "near":
        whole = px[:, :, 0].astype(np.uint32) | (px[:, :, 1].astype(np.uint32) << 8) | (px[:, :, 2].astype(np.uint32) << 16)
        code = rgb[0] | (rgb[1] << 8) | (rgb[2] << 16)
        m = (whole & NEAR) == (code & NEAR)
    else:
        m = np.all(np.abs(px[:, :, :3].astype(np.int16) - np.array(rgb)) <= 4, axis=2)
    ys, xs = np.nonzero(m)
    if len(ys) < 6:
        return 0
    cuts = np.nonzero(np.diff(ys) > 2)[0] + 1
    return sum(1 for a, b in zip([0, *cuts], [*cuts, len(ys)]) if b - a >= 6)


def main(folder, pattern="*_panel.png"):
    rows = {}
    for p in sorted(glob.glob(os.path.join(folder, pattern))):
        px = np.asarray(Image.open(p).convert("RGB"))
        name = os.path.basename(p).rsplit(".", 1)[0]
        rows[name] = {m: spots(px, rgb, "near" if m.startswith("lesson") else "tol") for m, rgb in C.MARKERS.items()}
        bad = {m: n for m, n in rows[name].items() if n}
        print(f"{name:<22} false spots: {bad or 'none'}")
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:])
