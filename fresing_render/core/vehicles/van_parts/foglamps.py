"""Fog lamps of vans (task 0903c), for any opening: round halogen ones, square LED ones with a cornering light beside them, blank covers."""
from __future__ import annotations

import numpy as np

from ..chassis._kit import Bench
from ..kit import rbox, revolve
from ..parts import lamp_over, tagged
from ..slots import Part, box, on_surface, panel

ASK = ("outline", "bow", "lean")


def _spot(v):
    (a0, a1), (b0, b1) = box(v)
    return (a0 + a1) / 2, (b0 + b1) / 2, a1 - a0, b1 - b0


def _way(v, a, b):
    """How the surface stands there: x outward, y across, z up."""
    P = on_surface(v, "front", np.array([a - .02, a + .02, a, a]), np.array([b, b, b - .02, b + .02]))
    y, z = P[1] - P[0], P[3] - P[2]
    x = np.cross(y, z)
    x = x / np.linalg.norm(x) * .8 + np.array([.3, 0, 0])                       # a lamp looks more ahead than the bumper's corner does
    x /= np.linalg.norm(x)
    y = np.cross([0, 0, 1.0], x)
    y /= np.linalg.norm(y)
    return np.stack([x, y, np.cross(x, y)], 1)


def halogen(v):
    b = Bench(v)
    a, c, w, h = _spot(v)
    b.add(panel(v, "front", "FOG LAMP PLATE", "black", out=-.006, thick=.02))
    r, R, at = min(w, h) * .40, _way(v, a, c), on_surface(v, "front", a, c, .004)
    n = 40 if v.close else 20 if v.near else 8
    if not v.near:
        b.add(tagged(revolve("FOG LAMP", "lens_white", [(0, .012), (r, .006), (r, -.01)], n, "x", 50), "fog.L", "face").moved(R, at))
    else:
        t = np.linspace(.0, 1, 7)
        b.add(revolve("FOG LAMP RING", "gloss", [(r - .001, -.010), (r + .001, .010), (r + .006, .012), (r + .009, .002), (r + .009, -.012)], n, "x", 45).moved(R, at),
              tagged(revolve("FOG LAMP REFLECTOR", "reflector", [(r * q, -.42 * r * (1 - q * q) - .004) for q in t], n, "x", 60), "fog.L", "reflector").moved(R, at),
              tagged(revolve("FOG LAMP SOURCE", "white_lamp", [(0, -.006), (.010, -.008), (.012, -.6 * r)], 12, "x", 50), "fog.L", "source").moved(R, at),
              tagged(revolve("FOG LAMP LENS", "lens_glass", [(r * q, .010 - .008 * q * q) for q in t], n, "x", 60), "fog.L", "lens").moved(R, at))
    b.lamps.append(lamp_over("fog.L", "front_fog", [p for p in b.out if p.lamp], (1, 0, 0)))
    return b.done()


def corner(v):
    b = Bench(v)
    a, c, w, h = _spot(v)
    b.add(panel(v, "front", "FOG LAMP PLATE", "gloss", out=-.006, thick=.02))
    R = _way(v, a, c)
    wide, tall = w * .40, min(h * .55, w * .40)
    L = []
    for k, (q, m) in enumerate(((-.23, R), (.23, _way(v, a + .23 * w, c)))):       # the outer one looks round the corner
        at = on_surface(v, "front", a + q * w, c, .002)
        if v.near:
            b.add(rbox("FOG LAMP RING", "black", (.020, wide + .008, tall + .008), (-.002, 0, 0), .006, 2).moved(m, at),
                  rbox("FOG LAMP LINE", "chrome", (.004, wide + .003, tall + .003), (.007, 0, 0), .002, 1).moved(m, at))
        lens = tagged(rbox("FOG LAMP LENS", "lens_white", (.012, wide, tall), (.004, 0, 0), .0055, 3 if v.close else 1).moved(m, at), "fog.L", "lens" if v.near and k else "face")
        L.append(lens)
        if v.close:                                                                 # the lens's own steps
            b.add(*(rbox("FOG LAMP LINE", "reflector", (.0015, wide * .86, .0016), (.0105, 0, z), 0, 0).moved(m, at) for z in np.linspace(-.3, .3, 4 if k else 2) * tall))
    b.add(*L)
    b.lamps.append(lamp_over("fog.L", "front_fog", L[:1], (1, 0, 0)))
    return b.done()


def blank(v):
    b = Bench(v)
    a, c, w, h = _spot(v)
    b.add(panel(v, "front", "FOG LAMP BLANK", "black", out=0, thick=.02))
    if v.near:
        for q in (-.24, 0, .24):
            at = on_surface(v, "front", np.linspace(a - .40 * w, a + .40 * w, 5), c + q * h, .0)
            from ..kit import bar
            b.add(bar("FOG LAMP BLANK", "black", at, [(-.004, -.004), (.0045, -.003), (.0045, .003), (-.004, .004)], np.array([1.0, 0, 0])))
    return b.done()


KIT = dict(slot="foglamps", fits=("van",), asks=ASK)
MODULES = (
    Part("fog_round", "Round, halogen", halogen, **KIT, weight=6),
    Part("fog_corner", "LED, with a cornering light", corner, **KIT, weight=3),
    Part("fog_blank", "Blank covers", blank, **KIT, weight=6),
)
