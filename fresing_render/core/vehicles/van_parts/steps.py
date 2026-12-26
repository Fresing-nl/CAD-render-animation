"""Steps along a van's side (task 0903c), as long as the side between the wheels: a black board, steel tubes with treads, an aluminium tread plate."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench
from ..kit import bar, join, rbox, tube
from ..slots import Part, box
from ..van_kit import through


def _ends(v):
    (a0, a1), _ = box(v)
    return a0 + .03, a1 - .03


def _hung(v, b, a0, a1, low, out=.02):
    """Brackets under the sill."""
    n = max(2, round((a1 - a0) / .75) + 1)
    for x in np.linspace(a0 + .22, a1 - .22, n):
        b.add(bar("SIDE STEP BRACKET", "black", [(x, -.24, .010), (x, -.12, low), (x, out, low)] if v.near else [(x, -.24, low), (x, out, low)], [(-.022, -.004), (.022, -.004), (.022, .004), (-.022, .004)], np.array([1.0, 0, 0])))


def board(v):
    """A flat board with a rubber top."""
    b = Bench(v)
    a0, a1 = _ends(v)
    sec = [(-.090, -.020), (.120, -.024), (.138, -.012), (.142, .002), (.130, .012), (-.090, .012)]
    b.add(bar("SIDE STEP", "bumper_black", [(x, 0, -.030) for x in (a0, a1)], sec, np.array([0, 1.0, 0]), angle=30))
    for s, x in ((1, a1), (-1, a0)):
        b.add(rbox("SIDE STEP END", "black", (.030, .236, .040), (x, .026, -.036), .010, 2 if v.near else 1))
    if v.near:
        b.add(join([rbox("SIDE STEP TREAD", "black", (a1 - a0 - .10, .008, .005), ((a0 + a1) / 2, y, -.0165), .002, 1) for y in np.linspace(-.02, .118, 8)]))
    _hung(v, b, a0, a1, -.054, .08)
    return b.done()


def tubes(v):
    """A steel tube 60 mm thick, turned in at its ends, with a tread under each door."""
    b = Bench(v)
    a0, a1 = _ends(v)
    r, y, z = .028, .085, -.027
    P = through([(a0 + .03, -.13, z), (a0 + .05, -.02, z), (a0 + .13, y - .004, z), (a0 + .24, y, z)], .02 if v.near else .2)
    Q = P[::-1] * [-1, 1, 1] + [a0 + a1, 0, 0]
    b.add(tube("SIDE BAR", "stainless", np.concatenate([P, Q]), r, 20 if v.close else 12 if v.near else 6))
    spots = [a1 - .62] + ([a0 + .55] if a1 - a0 > 1.9 else [])
    for x in spots:
        b.add(rbox("SIDE BAR TREAD", "black", (.46, .072, .012), (x, y, z + r + .001), .005, 2 if v.near else 1))
        if v.near:
            b.add(join([rbox("SIDE BAR STUD", "stainless", (.012, .012, .004), (x + dx, y + dy, z + r + .008), .0015, 1) for dx in np.linspace(-.19, .19, 9) for dy in (-.018, .018)]))
    n = max(2, round((a1 - a0) / .9))
    for x in np.linspace(a0 + .35, a1 - .35, n):
        b.add(tube("SIDE BAR BRACKET", "black", [(x, -.22, .015), (x, -.10, z), (x, y - .01, z)], .014, 8 if v.near else 5))
    return b.done()


def plate(v):
    """Folded aluminium, its top pressed in five bars to hold on to."""
    b = Bench(v)
    a0, a1 = _ends(v)
    sec = [(-.100, -.006), (.136, -.006), (.136, -.052), (.142, -.052), (.143, -.004), (.138, .000), (-.100, .000)]
    b.add(bar("SIDE STEP", "alu", [(x, 0, -.016) for x in (a0, a1)], sec, np.array([0, 1.0, 0]), angle=30))
    if v.near:                                                                    # the raised pattern: pairs of short bars, crossing
        L, k, step = [], 0, .050 if v.close else .10
        for x in np.arange(a0 + .04, a1 - .03, step):
            for y in np.linspace(-.02, .120, 5 if v.close else 3):
                c, s = (.707, .707) if (k % 2) else (.707, -.707)
                L.append(rbox("SIDE STEP TREAD", "alu", (.026, .005, .0032), (0, 0, 0), .001, 0).moved([[c, -s, 0], [s, c, 0], [0, 0, 1]], (x, y, -.0148)))
                k += 1
        b.add(join(L))
    for x in (a0, a1):
        b.add(rbox("SIDE STEP END", "alu", (.004, .240, .040), (x, .021, -.036), .001, 1))
    _hung(v, b, a0, a1, -.030, .10)
    return b.done()


KIT = dict(slot="steps", fits=("van",), asks=("outline",), beside=lambda v: .12)
MODULES = (
    Part("step_board", "Black board", board, **KIT, weight=2, mass=.018),
    Part("step_tubes", "Steel tubes with treads", tubes, **KIT, weight=2, mass=.022),
    Part("step_alu", "Aluminium tread plate", plate, **KIT, weight=1.5, mass=.016),
)
