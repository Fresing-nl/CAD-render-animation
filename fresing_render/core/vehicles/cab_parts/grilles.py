"""Upper grilles for any opening in a front hatch (task 0883c): upright bars, slim bars, a honeycomb."""
from __future__ import annotations

import numpy as np

from ..slots import Part, box
from ..truck_frame import Field, Option
from ._shaped import Face, cross

ASKS = ("outline", "bow", "lean")
RIM = [(-.050, -.012), (.000, -.012), (.006, -.006), (.006, .004), (.000, .008), (-.050, .008)]
COLOUR = Field("bars", "Bars", (Option("dark", "Dark"), Option("bright", "Bright"), Option("paint", "As the cab")))
MATS = {"dark": "gloss", "bright": "alu", "paint": "body"}


def _in(outline, d):
    return max(cross(outline).offset(-d).to_polygons(), key=len)


def _start(v, rim="black"):
    f = Face(v)
    f.well("GRILLE", v.outline, .060, "dark", "black")
    if f.near:
        f.rim("GRILLE FRAME", rim, _in(v.outline, .010), RIM)
    return f, _in(v.outline, .016)


def upright(v):
    """Broad flat bars from top to bottom, close together, a slim one across behind them."""
    f, o = _start(v)
    (a0, a1), (b0, b1) = box(np.asarray(o))
    n = f.v.pick(int((a1 - a0) / .075) // 2 * 2 + 1, int((a1 - a0) / .10) // 2 * 2 + 1, 7)
    f.uprights("GRILLE BAR", MATS[v.bars], o, np.linspace(a0, a1, n + 2)[1:-1], [(-.050, -.012), (-.004, -.013), (.003, -.006), (.003, .006), (-.004, .013), (-.050, .012)] if f.near else [(-.01, -.016), (0, -.016), (0, .016), (-.01, .016)], -.004)
    if f.near:
        f.bars("GRILLE STAY", "black", o, np.linspace(b0, b1, 4)[1:-1], [(-.012, -.006), (0, -.006), (0, .006), (-.012, .006)], -.034)
    return f.done()


def slim(v):
    """Many slim bars across, each with its edge folded over, and one broad one at a third of the height."""
    f, o = _start(v)
    (a0, a1), (b0, b1) = box(np.asarray(o))
    n = max(3, round((b1 - b0) / f.v.pick(.062, .085, .16)))
    zs = b0 + (b1 - b0) * (np.arange(n) + .5) / n
    f.bars("GRILLE BAR", MATS[v.bars], o, zs, [(-.044, -.004), (-.006, -.015), (.001, -.013), (.003, -.005), (-.004, .009), (-.044, .012)] if f.near else [(-.01, -.022), (0, -.022), (0, .022), (-.01, .022)], -.004)
    if f.near:
        f.uprights("GRILLE STAY", "black", o, np.linspace(a0, a1, 5)[1:-1], [(-.012, -.007), (0, -.007), (0, .007), (-.012, .007)], -.038)
    return f.done()


def comb(v):
    """A honeycomb in a bright frame, a painted blade across it."""
    f, o = _start(v, "chrome")
    (a0, a1), (b0, b1) = box(np.asarray(o))
    if f.near:
        w = f.v.pick(.066, .150, 0)
        f.net("GRILLE COMB", "gloss", o, (w, w * .866), f.v.pick(.011, .020, 0), -.014, thick=f.v.pick(.020, .012, .01), kind="comb")
    mid = b0 + (b1 - b0) * .56
    f.bars("GRILLE BLADE", MATS[v.bars], o, (mid,), [(-.030, -.030), (-.004, -.036), (.008, -.024), (.010, .000), (.004, .024), (-.010, .032), (-.030, .028)], -.004, short=.002)
    return f.done()


PAINT = Field("bars", "Blade", (Option("paint", "As the cab"), Option("bright", "Bright"), Option("dark", "Dark")))
SIZE = dict(slot="grille", asks=ASKS, wide=(.8, 2.1), high=(.18, .9), fits=("truck",))
MODULES = (
    Part("upright_bars", "Upright bars", upright, **SIZE, weight=3, fields=(COLOUR,)),
    Part("slim_bars", "Many slim bars", slim, **SIZE, weight=3, fields=(COLOUR,)),
    Part("honeycomb", "Honeycomb with a bright frame", comb, **SIZE, weight=2, ages=("now", "new", "square"), fields=(PAINT,)),
)
