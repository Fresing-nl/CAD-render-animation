"""What the trains of ``tasks/0905/TRAIN-WAY.md`` are drawn with (task 0905b): the cab kit's true skins (``cab_kit``: a body from curves, panels cut out of it with a rolled edge)
for the big painted sheets, the machine kit's castings and plates (``machine_kit``) for everything else. A module's own coordinates, metres."""
from __future__ import annotations

import contextlib

import numpy as np

from .. import cab_kit, coarse, machine_kit as M
from ..kit import Model, Part, flats_keep, triangles
from ..train_frame import BUDGET, LAMPS
from ._kit import Bench

KEEP = ("GRILLE BLADE", "BADGE", "CONTACT", "PANTO FRAME")                   # thinned last: one sees at once when they bend
LIMITS = BUDGET                                 # triangles of a piece at Close-up, Normal, Traffic


@contextlib.contextmanager
def detail(v):
    """The machine kit makes its shapes for this level."""
    was, M.DETAIL[0] = M.DETAIL[0], v.level
    try:
        with flats_keep():
            yield
    finally:
        M.DETAIL[0] = was


def within(parts, limit, drop=()):
    """At most ``limit`` triangles: small things first (``drop`` = beginnings of names), then every shape as coarse as it may be by how far it is then
    off – the same distance for all (``coarse``), so that no corner goes before a rounding does."""
    if triangles(parts) <= limit:
        return parts
    parts = [p for p in parts if not p.name.startswith(drop) or p.lamp]
    todo, seen = [], {}
    sizes = sorted((len(p.T) for p in parts if not getattr(p, "even", False)), reverse=True)                                       # the small ones stay as they are when the large ones have enough to give
    least = next((n for n in (120, 60, 24) if sum(q - n for q in sizes if q > n) * .55 > triangles(parts) - limit), 12)
    for p in parts:
        fixed = len(p.T) <= least or p.uv is not None or (getattr(p, "even", False) or p.name.startswith(KEEP)) and M.DETAIL[0] != "light"
        todo.append((p, None if fixed else coarse.once(seen, p.V, cab_kit._one(p.V)[p.T], np.zeros(len(p.T), int), .0006, .03, grow=1.7)))
    off = .0006
    while sum(len(p.T) if k is None else len(coarse.pick(k, off, whole=True)[2]) for p, k in todo) > limit and off < .06:
        off *= 1.07
    out = []
    for p, k in todo:
        if k is not None:
            e, P, F, _lab, _used = coarse.pick(k, off, whole=True)
            if e > 0:
                if not len(F):
                    continue
                q = M.part(p.name, p.mat, P, F, 40, p.node)
                q.lamp, q.zone = p.lamp, p.zone
                p = q
        out.append(p)
    return out


class Look(Bench):
    """``Bench`` with a limit of its own. ``both(ps)`` = also on the other side."""
    def __init__(self, v, limits, zone=0, drop=()):
        super().__init__(v, zone)
        self.limits, self.drop = limits, drop

    def put(self, *ps):
        for p in ps:
            self.out += [p] if isinstance(p, Part) else list(p)

    def both(self, *ps):
        for p in ps:
            for q in [p] if isinstance(p, Part) else list(p):
                self.out += [q, q.mirrored()]

    def close(self, *ps, both=False):
        if self.v.close:
            (self.both if both else self.put)(*ps)

    def ready(self) -> Model:
        k = ("close", "near", "light").index(self.v.level)
        if not self.v.near:                                                               # from further off a window is a dark, shining field
            for p in self.out:
                p.mat = "gloss" if p.mat in ("pane", "frit") else p.mat
        self.out = within(self.out, self.limits[k] * .985, self.drop[:0] if self.v.close else self.drop)
        return self.done(self.zone)


def train_lamp(end, colour) -> str:
    return LAMPS[end, colour]
