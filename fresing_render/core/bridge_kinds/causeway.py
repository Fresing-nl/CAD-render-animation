"""Long low bridge over shallow water: many equal spans on rows of piles, a little higher where boats pass."""

import numpy as np

from .. import bridge_deck as D
from .. import bridge_plan as BP
from ..bridge_plan import Number
from .row import Kind

KIND = Kind("causeway", "Low causeway", "Many equal spans on piles, close over the water.", 12, 60, share=0.0, around=1.0, bends=True, order=95)
NUMBERS = [
    Number("depth", "Depth of its beams", lambda p: p.span / 19, lambda p: max(p.span / 28, 0.6), lambda p: p.span / 9, "span / 19 (guess)"),
    Number("pile", "Thickness of the piles", lambda p: 0.9 + 0.012 * p.span, lambda p: 0.5, lambda p: 2.6, "guess"),
]


def span(p, need, wet):
    return 40.0 if p.year >= 1975 else 24.0


def depth(p):
    return p.v["depth"]


def lay(p):
    l, r = BP.between(p, 0.0, p.a, p.span), BP.between(p, p.b, p.L, p.span)
    if l is None or r is None:
        return "There is no room for a pier beside what lies below it."
    p.supports, p.piers = [], l + [x for x in (p.a, p.b) if 1.0 < x < p.L - 1.0] + r
    return ""


def build(w):
    p, m = w.p, w.m()
    at = [0.0, *p.piers, p.L]
    ys = D.concrete_beams(w, m, at, p.v["depth"])
    D.roadway(w, m, 0.03, p.L - 0.03, lamps=True)
    for i, x in enumerate(p.piers):
        D.footing(w, m, x, p.v["depth"], ys, thick=p.v["pile"], shape="piles", half=0.86 * p.deck.half)
        if i % 4 == 0:
            D.expansion(w, m, x)
    D.abutment(w, m, 0.0, -1.0, p.v["depth"])
    D.abutment(w, m, p.L, 1.0, p.v["depth"])
    if p.ships is not None:
        z = float(w.z(p.mid))
        D.marks(w, m, p.mid, z - p.v["depth"], z)
