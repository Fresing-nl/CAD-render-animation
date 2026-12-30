"""A plain lower bunk (task 1017a: it shows repeats). The mattress and its frame grow with the cab's width; the slats under it keep their size and their number
changes; the cushion at the head is always the same.
"""
from __future__ import annotations

import numpy as np

from ..cab_room import Inner, repeats
from ..kit import Model, rbox
from .plain_seat import pad

SLAT, GAP = .060, .045


def make(v):
    W, D = v.wide - .01, v.deep - .01
    x, t = v.deep / 2, .095
    out = [rbox("BUNK FRAME", "dark", (.030, W, .040), (x + s * (D / 2 - .015), 0, .020), .004, 1) for s in (1, -1)]
    out += [rbox("BUNK FRAME", "dark", (D - .06, .030, .040), (x, s * (W / 2 - .015), .020), .004, 1) for s in (1, -1)]
    n, gap = repeats(W - .06, SLAT, GAP)
    for k in range(n if v.near else 0):
        out.append(rbox("BUNK SLAT", "wood", (D - .06, SLAT, .012), (x, -W / 2 + .03 + gap + SLAT / 2 + k * (SLAT + gap), .034), .003, 1))
    out.append(rbox("BUNK MATTRESS", "seat", (D - .01, W - .01, t), (x, 0, .042 + t / 2), .030, v.pick(4, 2, 0)))
    if v.near:
        out.append(pad("BUNK PILLOW", (min(.40, D - .06), .54, .11), (x, W / 2 - .36, .042 + t + .050), 0, 0, v.pick(2, 1, 0)))
    for y in np.linspace(-W / 2 + .25, W / 2 - .25, 3) if v.close else ():
        out.append(rbox("BUNK STRAP", "black", (.004, .035, .075), (x + D / 2 - .002, float(y), .070), .001, 1))
    return Model(out)


MODULE = Inner("plain_bunk", "Plain bunk", make, slot="in_bunk_low", wide=(1.70, 2.40), deep=(.48, .80), high=(.24, 9.0), weight=.5)
