"""What the trains of ``tasks/0905/TRAIN-WAY.md`` are drawn with (task 0905b): the cab kit's true skins (``cab_kit``: a body from curves, panels cut out of it with a rolled edge)
for the big painted sheets, the machine kit's castings and plates (``machine_kit``) for everything else. A module's own coordinates, metres."""
from __future__ import annotations

import contextlib
import functools
from dataclasses import replace

import numpy as np

from .. import cab_kit, coarse, machine_kit as M
from ..kit import Model, Part, flats_keep, triangles
from ..train_frame import BUDGET, LAMPS
from ._kit import Bench

KEEP = ("GRILLE BLADE", "GRILLE FRAME", "BADGE", "CONTACT", "PANTO FRAME", "FRONT NUMBER", "BUFFER CASE", "BUFFER BOX SIDE")                   # thinned last: one sees at once when they bend
KEEP_CLOSE = ("HEAD LAMP LENS", "HEAD LAMP GLASS", "HEAD LAMP CARRIER", "HEAD LAMP REFLECTOR", "DOOR GLASS RUBBER FRAME", "WIPER BEARING", "DOOR RAIL", "BUFFER", "BRAKE DISC", "AXLE COVER", "DAMPER ARM", "DAMPER FOOT", "YAW DAMPER", "LIFT DAMPER")      # these only from close by
STEPS = {"close": (.0006, .012), "near": (.0015, .03), "light": (.006, .09)}      # how far a thinned shape may be off, metres: the first try, the last
LIMITS = BUDGET                                 # triangles of a piece at Close-up, Normal, Traffic


@contextlib.contextmanager
def detail(v):
    """The machine kit makes its shapes for this level."""
    was, M.DETAIL[0] = M.DETAIL[0], "close" if v.level == "full" else v.level
    try:
        with flats_keep():
            yield
    finally:
        M.DETAIL[0] = was


def drawn(make):
    """A module's drawing function at its level of detail, worked out once per choice: both bogies, all wheelsets and both couplings of a vehicle are one shape."""
    kept = {}

    @functools.wraps(make)
    def ask(v) -> Model:
        k = (v.key(), v.level, v.split)
        if k not in kept:
            while len(kept) >= 12:
                kept.pop(next(iter(kept)))
            with detail(v):
                kept[k] = make(v)
        m = kept[k]
        return replace(m, parts=[replace(p) for p in m.parts], lamps=list(m.lamps), boxes=list(m.boxes))
    return ask


def within(parts, limit, drop=()):
    """At most ``limit`` triangles: small things first (``drop`` = beginnings of names), then every shape as coarse as it may be by how far it is then
    off – the same distance for all (``coarse``), so that no corner goes before a rounding does."""
    if triangles(parts) <= limit:
        return parts
    parts = [p for p in parts if not p.name.startswith(drop) or p.lamp]
    todo, seen = [], {}
    first, last = STEPS[M.DETAIL[0]]
    # the small ones stay as they are when the large ones have enough to give
    sizes = sorted((len(p.T) for p in parts if not getattr(p, "even", False)), reverse=True)
    least = next((n for n in (120, 60, 24) if sum(q - n for q in sizes if q > n) * .55 > triangles(parts) - limit), 12)
    for p in parts:
        fixed = len(p.T) <= least or p.uv is not None or (getattr(p, "even", False) or p.name.startswith(KEEP + KEEP_CLOSE * M.close())) and M.DETAIL[0] != "light"
        todo.append((p, None if fixed else coarse.once(seen, p.V, cab_kit._one(p.V)[p.T], np.zeros(len(p.T), int), first, last, grow=1.7, rings=p.end_rings(p.V))))
    off = first
    while sum(len(p.T) if k is None else len(coarse.pick(k, off, whole=True)[2]) for p, k in todo) > limit and off < 2.5 * last:
        off *= 1.07
    out = []
    for p, k in todo:
        if k is not None:
            e, P, F, _lab, _used = coarse.pick(k, off, whole=True)
            if e > 0:
                if not len(F):
                    continue
                q = M.part(p.name, p.mat, P, F, 40, p.node)
                q.lamp, q.zone, q.spin_axis = p.lamp, p.zone, p.spin_axis
                p = q
        out.append(p)
    return out


def thinned(parts, limit, level: str):
    """``within`` for a finished shape, at its level: a whole vehicle over its limit takes a little from every piece (``modular.fair``)."""
    was, M.DETAIL[0] = M.DETAIL[0], level
    try:
        with flats_keep():
            return within(parts, limit)
    finally:
        M.DETAIL[0] = was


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
        most = next(BUDGET.full.get(k, t[0]) for k, t in BUDGET.items() if t is self.limits) if self.v.full else self.limits[("close", "near", "light").index(self.v.level)]
        if not self.v.near:                                                               # from further off a window is a dark, shining field
            for p in self.out:
                p.mat = "gloss" if p.mat in ("pane", "frit") else p.mat
        self.out = within(self.out, most * .985, self.drop[:0] if self.v.close else self.drop)
        return self.done(self.zone)


def train_lamp(end, colour) -> str:
    return LAMPS[end, colour]
