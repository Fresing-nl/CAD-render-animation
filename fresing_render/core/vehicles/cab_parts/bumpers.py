"""Bumpers for any cab whose slot goes round its corners (task 0883c): two colours, steel in three, painted with a splitter. The lamps, the lower grille and the fog lamps keep their openings."""
from __future__ import annotations

import numpy as np

from ..slots import Part
from ..truck_frame import Field, Mount, Option
from ._shaped import Face, cross, rect, rounded

ASKS = ("outline", "bow", "lean", "holes", "slot_wide", "slot_high")
EDGE = [(-.030, -.006), (.004, -.006), (.010, .000), (.004, .006), (-.030, .006)]


def _split(f):
    """Up to where the lower half goes: under the lamps."""
    (_a, (b0, b1)) = f.box
    lamps = [min(q[1] for q in o) for (i, o) in f.v.holes if i == "headlamps"]
    return float(np.clip(min(lamps, default=0) - .028, b0 + .10, b1 - .12))


def _plate(f, low=None, top=None, out=.012):
    up = f.free(0, .125, low, top)
    if up is None:
        up = f.free(0, .125)
    f.number(f.box[1][0] + .075 if up is None else up, out)


def two_tone(v):
    """Painted above, dark below and further out, a bright strip between them."""
    f = Face(v)
    (a0, a1), (b0, b1) = f.box
    m = _split(f)
    f.plate("BUMPER", "body", rect(a0, m - .02, a1, b1, 0), out=0, thick=.045, r=.010)
    f.plate("BUMPER LOWER", "black", rect(a0, b0, a1, m, 0), out=.022, thick=.055, r=.014)
    free = [(a, b) for a, b in _clear(f, m + .004)]
    if f.near:
        for a, b in free:
            f.strip("BUMPER STRIP", {"bright": "chrome", "paint": "body", "dark": "gloss"}[v.strip], [(max(a, .05 - a1), m + .002), (min(b, a1 - .05), m + .002)], EDGE, .004)
        for k in (1, -1):                                                    # a groove that parts the corners from the middle
            f.strip("BUMPER JOINT", "dark", [(k * a1 * .62, b0 + .012), (k * a1 * .62, _roof(f, k * a1 * .62, m) - .012)], [(-.004, -.003), (.0012, -.003), (.0012, .003), (-.004, .003)], .022)
    _plate(f, None, None, .030 if (f.free(0, .125) or 1) < m else .008)
    return f.done()


def _roof(f, a, top):
    """How high one gets from below at ``a`` before the first opening."""
    return min([min(q[1] for q in o) for o in f.holes if min(q[0] for q in o) - .01 < a < max(q[0] for q in o) + .01] + [top])


def _clear(f, z):
    """The stretches of the line at height ``z`` that lie in no opening."""
    (a0, a1), _b = f.box
    cuts = sorted(s for o in f.holes for s in f.spans(o, z))
    out, a = [], a0 + .02
    for c0, c1 in [*cuts, (a1 - .02, a1)]:
        if c0 - a > .06:
            out.append((a, c0 - .006))
        a = max(a, c1 + .006)
    return out


def steel(v):
    """Three pieces of bent steel bolted to brackets, a tread edge on top, two towing eyes."""
    f = Face(v)
    (a0, a1), (b0, b1) = f.box
    mat = {"grey": "steel", "paint": "body", "black": "chassis"}[v.colour]
    w = min([min(abs(q[0]) for q in o) for (i, o) in v.holes if i == "headlamps"] + [a1 * .62]) - .022
    f.plate("BUMPER BACK", "dark", rect(-w - .03, b0, w + .03, b1, 0) if f.near else None, out=-.034, thick=.012, r=0)
    c = .055                                                                 # its corners are cut off
    if not f.near:
        f.out.clear()
        f.plate("BUMPER", mat, out=.020, thick=.05)
        _plate(f, None, None, .034)
        return f.done()
    f.plate("BUMPER", mat, [(-w, b0), (w, b0), (w, b1), (-w, b1)], out=.026, thick=.050, r=.005)
    for k in (1, -1):
        o = [(k * (w + .012), b0), (k * (a1 - c), b0), (k * a1, b0 + c), (k * a1, b1), (k * (w + .012), b1)]
        f.plate("BUMPER CORNER", mat, o if k > 0 else o[::-1], out=.014, thick=.045, r=.005)
    if f.near:
        n = f.v.pick(1, 0, 0)
        for k in (1, -1) if v.close else ():
            for y in (w - .05, w + .062):
                for z in (b0 + .05, b1 - .045):
                    if not any(f.spans(o, z) and any(s0 - .03 < k * y < s1 + .03 for s0, s1 in f.spans(o, z)) for o in f.holes):
                        P = f.at(k * y, z, .030 if y < w else .018).reshape(3)
                        from ..kit import rbox, revolve
                        f.out.append(revolve("BUMPER BOLT", "steel", [(0, .010), (.010, .010), (.012, .004), (.017, .003), (.017, -.004)], 12 if n else 6, "x").moved(t=P) if n or y < w else rbox("BUMPER BOLT", "steel", (.014, .024, .024), tuple(P), 0))
        f.strip("BUMPER TREAD", "alu", [(-w + .03, b1 - .012), (w - .03, b1 - .012)], [(-.060, -.006), (.030, -.006), (.034, .000), (.030, .006), (-.060, .006)], .0)
        z = _eye(f)
        from ..kit import rbox, tube
        for k in (1, -1):
            P = f.at(k * w * .62, z, .026).reshape(3)
            a = np.linspace(0, 2 * np.pi, f.v.pick(15, 9, 7))
            if v.close:
                f.out.append(tube("TOWING EYE", "castiron", np.stack([P[0] + .030 + .034 * np.cos(a), 0 * a + P[1], P[2] + .034 * np.sin(a)], 1).tolist(), .013, f.v.pick(8, 5, 4)))
            f.out.append(rbox("TOWING EYE", "castiron", (.016, .075, .095), (P[0] + .004, P[1], P[2]), .004, 1))
    _plate(f, None, None, .034)
    return f.done()


def _eye(f):
    a = f.box[0][1] * .36
    q = f.free(a, .10, wide=.05)
    return f.box[1][0] + .06 if q is None else q


def splitter(v):
    """Painted all over, a dark lip under it that reaches forward, three slats in each corner."""
    f = Face(v)
    (a0, a1), (b0, b1) = f.box
    lip = b0 + .075
    vents = []
    for k in (1, -1):
        y = a1 - .16
        lo, hi = lip + .030, _roof(f, k * y, b1) - .030
        if hi - lo > .07:
            o = rounded([(k * (y - .13), lo), (k * (y + .07), lo), (k * (y + .07), hi), (k * (y - .10), hi)][::k], .012, 3)
            if not any((cross(o) ^ cross(h)).area() > 0 for h in f.holes):
                vents.append(o)
    f.plate("BUMPER", "body", rect(a0, lip - .025, a1, b1, 0), vents, out=0, thick=.045, r=.012)
    f.plate("BUMPER LIP", "gloss", rect(a0, b0, a1, lip, 0), out=.040, thick=.075, r=.020, bend=lambda a, b: -.030 * np.clip((b - b0) / (lip - b0), 0, 1))
    for o in vents:
        f.well("BUMPER VENT", o, .038)
        if f.near:
            z0, z1 = min(q[1] for q in o), max(q[1] for q in o)
            f.bars("BUMPER VENT SLAT", "body", o, np.linspace(z0, z1, 5)[1:-1], [(-.026, -.005), (-.002, -.007), (.002, .000), (-.002, .005), (-.026, .005)], -.004)
    _plate(f, lip, None, .008)
    return f.done()


BULL = lambda out: lambda v: {"bumper": Mount((out, 0, 0), (1.0, 0, 0), 1.0, .30)}                       # noqa: E731
MODULES = (
    Part("two_tone", "Bumper in two colours", two_tone, slot="bumper", asks=ASKS, wide=(1.9, 2.6), high=(.40, .9), fits=("truck", "wrap"), ahead=lambda v: .02, mounts=BULL(.03), weight=3,
         fields=(Field("strip", "Strip", (Option("bright", "Bright"), Option("paint", "As the cab"), Option("dark", "Dark"))),)),
    Part("steel_three", "Steel bumper in three pieces", steel, slot="bumper", asks=ASKS, wide=(1.9, 2.6), high=(.40, .9), fits=("truck", "wrap"), ahead=lambda v: .06, mounts=BULL(.04), mass=.08, gives=("towing_eye",), weight=2,
         fields=(Field("colour", "Colour", (Option("grey", "Bare steel"), Option("paint", "As the cab"), Option("black", "Black"))),)),
    Part("splitter", "Painted bumper with a dark lip", splitter, slot="bumper", asks=ASKS, wide=(1.9, 2.6), high=(.40, .9), fits=("truck", "wrap"), ahead=lambda v: .02, mounts=BULL(.03), weight=3),
)
