"""Mirrors and sun visors for any cab (task 0883c)."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from ..chassis._kit import Bench
from ..kit import bar, rbox, tube
from ..slots import Part
from ._shaped import Face


def _head(v, h, w, d, mat, panes):
    from ..cab_kit import Cab
    if not v.near:
        return [rbox("MIRROR", mat, (d, w, h), (0, 0, 0), 0), rbox("MIRROR GLASS", "mirror", (.004, w * .86, h * .90), (-d / 2 - .002, 0, 0), 0)]
    return Cab.mirror_head(SimpleNamespace(near=True, close=v.close), h, w, d, mat, panes)


def _foot(b, x, y, z, size, mat):
    b.add(rbox("MIRROR FOOT", mat, size, (x, y, z), .010))
    if b.v.close:
        w, d, h = size
        b.add(rbox("MIRROR SEAL", "rubber", (w+.01, .012, h+.01), (x, y-d/2, z), .004, 1))
        for sign in (-1, 1):
            a = x+sign*(w/2-.014)
            b.add(tube("FOOT SCREW", "steel", [(a, y, z), (a, y+d/2+.006, z)], .007, 6))


def painted(v):
    """One tall head in the cab's colour with its indicator on the front, a dark shell behind it, on two short arms."""
    b = Bench(v)
    x, y = .06, .215
    b.add(*[p.moved(t=(x, y, .05)) for p in _head(v, .66, .225, .150, "body", ((-.47, .18), (.20, .47)))])
    b.add(tube("MIRROR ARM", "black", [(-.045, -.012, .27), (.02, .07, .285), (.05, .16, .275)], .020, v.pick(9, 7, 4)), tube("MIRROR ARM", "black", [(.0, -.004, -.24), (.03, .07, -.250), (.05, .16, -.225)], .020, v.pick(9, 7, 4)))
    if v.near:
        _foot(b, -.045, .008, .27, (.12, .05, .10), "black")
        _foot(b, 0, .014, -.24, (.12, .05, .10), "black")
        if v.close:
            b.add(tube("INDICATOR LOOM", "rubber", [(-.078, -.02, .25), (-.078, .046, .25),
                                                     (-.04, .058, .26), (.02, .07, .285)], .004, 6))
    b.lamp("MIRROR INDICATOR", "turn_mirror.L", "indicator", (.010, .080, .018), (x + .070, y - .004, .16), (1, 0, 0), .004, "lens_amber", function="left")
    return b.done()


def frame(v):
    """Two flat bright heads in a frame of tube, as on old lorries."""
    b = Bench(v)
    n = v.pick(9, 7, 4)
    b.add(tube("MIRROR ARM", "chrome", [(-.04, -.012, .30), (.03, .10, .36), (.05, .225, .36), (.05, .245, .33), (.05, .245, -.31), (.05, .225, -.34), (.03, .10, -.34), (.0, -.004, -.27)], .013, n))
    for z, h in ((.075, .42), (-.235, .15)):
        b.add(*[p.moved(t=(.052, .225, z)) for p in _head(v, h, .200, .070, "chrome", ((-.47, .47),))])
    if v.near:
        _foot(b, -.04, .004, .30, (.10, .04, .07), "chrome")
        _foot(b, 0, .010, -.27, (.10, .04, .07), "chrome")
    return b.done()


def _sheet(f, mat, half, reach, drop, sag=.012, up=.0, thick=.007, off=.045):
    """A bent blade over the screen on feet. It looks forward from the slot's surface."""
    y = np.linspace(-half, half, f.v.pick(25, 13, 7))
    e = np.abs(y / half) ** 6
    P = f.at(y, up - sag * (y / half) ** 2, off * (1 - .8 * e))
    t = np.linspace(0, 1, f.v.pick(7, 4, 2))
    top = np.stack([reach * (np.sin(t * np.pi / 2) * .55 + t * .45), -drop * t ** 1.25], 1)
    sec = np.concatenate([top, top[::-1] - [.002, thick]])
    P[:, 0] -= .05 * e
    f.out.append(bar("SUN VISOR", mat, P, sec, [1.0, 0, 0], angle=50))
    if f.near:
        for k in (.25, .85):
            for s in (1, -1):
                q = f.at(s * k * half, up, 0).reshape(3)
                if f.v.close:
                    f.add(rbox("VISOR PAD", "rubber", (.014, .08, .054), (q[0], q[1], q[2]-.032), .005, 1),
                          rbox("VISOR RETURN", "black", (.016, .03, .04), (q[0]+off, q[1], q[2]-.018), .004, 1))
                    for dy in (-.029, .029):
                        f.add(tube("VISOR BOLT", "steel", [q+[0, dy, -.032], q+[.013, dy, -.032]], .007, 6))
                f.add(rbox("VISOR FOOT", "black", (off + .05, .03, .024), (q[0] + off / 2, q[1], q[2] - .032), .006, 1))


def short(v):
    """A short smoked blade."""
    f = Face(v)
    a = f.box[0][1]
    _sheet(f, "smoke", a - .03, .10, .060, up=.030)
    return f.done()


def lit(v):
    """A deep visor with four lamps let into it."""
    f = Face(v)
    a = f.box[0][1]
    _sheet(f, "body", a - .075, .16, .115, up=.050)
    for i, k in enumerate((.28, .72)):
        at = f.at(k * a, -.012, .045 + .118).reshape(3)
        p = rbox("VISOR LAMP HOUSING", "gloss", (.030, .200, .060), (at[0] - .008, at[1], at[2]), .010, 1 if f.near else 0)
        if v.close:
            mount = f.at((.25 if i == 0 else .85)*a, .018, 0).reshape(3)
            f.pair([tube("VISOR WIRE", "rubber", [mount- [.012, 0, 0], mount+[.064, 0, 0],
                                                  at-[.046, 0, .01], at], .004, 6)])
        f.pair([p])
        f.lamp("VISOR LAMP", f"visor_{i + 1}.L", "main", (.010, .180, .042), (at[0] + .010, at[1], at[2]), (1, 0, 0), .004, "lens_white", both=True)
    return f.done()


VISOR = dict(slot="visor", asks=("outline", "bow", "lean"), wide=(1.5, 2.4), fits=("truck",))
MODULES = (
    Part("painted_mirrors", "Mirrors in the cab's colour", painted, slot="mirrors", fits=("truck",), version=2, weight=3, ages=("now", "new")),
    Part("frame_mirrors", "Bright mirrors in a tube frame", frame, slot="mirrors", fits=("truck",), version=2, weight=2, ages=("old", "square")),
    Part("short_visor", "Short smoked visor", short, **{**VISOR, "wide": (1.5, 2.15)}, version=2, weight=3),
    Part("lamp_visor", "Visor with four lamps", lit, **VISOR, version=2, weight=2),
)
