"""What the four straddling machines share (task 0889e; no Blender): how one is put together from its choices, how its wheels stand, what moves.

A machine's file says its sizes in a ``Straddle`` of its own: ``work(got)`` fills in ``corners`` (its wheel sets), ``nodes_`` (what moves), and calls ``put``
for every shape. x = 0 is the line through its front wheel sets, x points ahead; y = 0 its middle; the ground is z = 0.

A shape is drawn from plain numbers only (``v.d``, a tuple of (name, value)): two machines with equal numbers share it. ``tasks/0889/STRADDLE-API.md``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from types import SimpleNamespace

import numpy as np

from .. import kit
from ..modular import Clash, Frame, Module, Shelf, Turned, first, joined, plain_number, strange, values
from ..spec import Design, Field, Kind, Number, Option, Size, pick
from ..spmt import SAID, folded

# triangles: close, near, light
BUDGET = {"frame": (170000, 26000, 2600), "corner": (22000, 3600, 260), "trolley": (60000, 9000, 700), "hoist": (60000, 9000, 700), "block": (6000, 900, 90), "sling": (3000, 900, 120),
          "corner_many": (12500, 1100, 200), "block_many": (1150, 230, 12), "sling_many": (1500, 250, 60), "rope": (4000, 900, 150), "cab": (40000, 7000, 500), "load": (60000, 14000, 1500)}
FAR = {"frame": 168, "corner": 12, "trolley": 24, "hoist": 24, "block": 0, "corner_many": 12, "block_many": 0, "sling_many": 0, "sling": 12, "rope": 0, "cab": 12, "load": 36, "most": 300}
SHELF = Shelf((), {"d": "every number this shape is drawn from", "tyre_r": "radius for the distant wheel"})


@dataclass(frozen=True)
class Shape(Module):
    role = "shape"


def shape(i: str, label: str, make, version: int = 1, *, full=False) -> str:
    """Take a shape in: ``make(v, d)`` draws it from the numbers ``d.name``."""
    def run(v):
        return make(v, SimpleNamespace(**dict(v.d)))
    SHELF.add(Shape(i, label, run, version, asks=("d", "tyre_r") if i == "big_wheel" else ("d",), full=full))
    return i


def one(i, label, group, *options, shape=True):
    return Field(i, label, tuple(Option(*o) for o in options), shape, group)


def between(x, rows, how=math.log):
    """The numbers of a table [(size, a, b, …)] at a size between its rows."""
    X = [how(r[0]) for r in rows]
    return [float(np.interp(how(x), X, [r[k] for r in rows])) for k in range(1, len(rows[0]))]


@dataclass
class Corner:
    """One wheel set that steers about its own upright axis: ``wheels`` = 1, or 2 on both sides of its post."""
    node: str
    x: float
    y: float
    side: int
    turn: float = 0.0
    driven: bool = False


STEER = {"straight": ("Straight ahead", 6), "left": ("A bend to the left", 1), "right": ("A bend to the right", 1), "crab": ("Slanting", 1), "cross": ("Crosswise", 1), "spot": ("Turning on the spot", 1)}
RADIUS = Number("radius", "Round a point beside its middle", 3.0, 200.0, .5, "m", True, "How it stands")
CRAB = Number("crab", "Slant", -45.0, 45.0, 5.0, "degrees", True, "How it stands")


def wheels_field(*ids) -> Field:
    return one("wheels", "Wheels", "How it stands", *((i, *STEER[i]) for i in ids))


class Straddle:
    """One machine worked out. ``kind`` below stands for the class each file makes of it."""
    many = False                        # it has so many wheels, blocks and slings that each gets fewer triangles
    rope_long = 0.0
    limit = 135.0                       # degrees a wheel set turns to either side
    axle = "every"                      # or "rows": the wheels of one side stand in a row and steer together

    def __init__(self, sp, fields):
        self.sp, self.clashes, self.corners, self.pieces_, self.nodes_, self.extra = sp, [], [], [], {}, {}
        got = {}
        for f in fields:
            v = sp.get(f.id)
            if v is None:
                v = first(f)
            elif not f.takes(v):
                self.clash(f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}".strip() if f.sort == "number" else f"{f.label}: '{strange(f, v)}' is not known", f.id)
                v = first(f)
            got[f.id] = v
        self.got = got
        self.work(got)

    def work(self, got):
        raise NotImplementedError

    def auto(self, name, v):
        """A size: as chosen, else ``v``; remembered for ``value``."""
        self.got[name] = v if self.got.get(name) is None else self.got[name]
        return self.got[name]

    def clash(self, text, *fields):
        self.clashes.append(Clash(text, fields))

    def put(self, i, kind, at, /, turn=(1, 1), node="body", spin=0.0, **d):
        """A shape at a place. ``d`` = its numbers."""
        m = SHELF.get("shape", i)
        kind += "_many" if self.many and f"{kind}_many" in BUDGET else ""
        if i == "ropes":
            self.rope_long = float(d["long"])                      # as drawn: a hoist's movement shortens it
        d = tuple(sorted((k, plain_number(v)) for k, v in d.items()))
        self.pieces_.append(Turned(m, values(m, {}, {"d": d}), tuple(round(float(c), 4) for c in at), turn, node, kind, spin=math.radians(spin), hinge=self.nodes_.get(node)))

    # ---- the wheels
    def stand(self, got, t: dict, driven=lambda c: True):
        """Every wheel set square to the line to one point of the ground, and its shape: ``t`` = the numbers of ``_wheels.make``."""
        how = got["wheels"]
        xs, w = [c.x for c in self.corners], max(abs(c.y) for c in self.corners)
        mid = self.middle = ((max(xs) + min(xs)) / 2, 0.0)
        long = max(xs) - min(xs)
        if how in ("left", "right"):
            r = self.auto("radius", round(max(w + 2.0, 1.1 * long + w * .5), 1))
            cy = r if how == "left" else -r
            if r < w + 1.0:
                self.clash(f"A bend round a point {r:g} m beside its middle: that point lies between its own wheels; from {math.ceil((w + 1) * 2) / 2:g} m it works", "radius")
        crab = self.auto("crab", 25.0) if how == "crab" else 0.0
        most = 0.0
        for c in self.corners:
            if how in ("straight", "crab", "cross"):
                a = folded({"straight": 0.0, "crab": crab, "cross": 90.0}[how], c.side)
            else:
                dx, dy = c.x - mid[0], c.y - (0.0 if how == "spot" else cy)
                a = folded(math.degrees(math.atan2(dx, -dy)), c.side)
            c.turn, c.driven = round(a, 3), driven(c)
            most = max(most, abs(a))
        if most > self.limit + 1e-6:
            what = {"left": "bend", "right": "bend"}.get(how, "position")
            self.clash(f"This {what} turns a wheel by {most:.0f} degrees; {self.limit:g} is the most here", "radius" if what == "bend" else "crab" if how == "crab" else "wheels", "wheels")
        self.wheel_ = t
        for c in self.corners:
            self.put("wheel_set", "corner", (c.x, c.y, 0), (1, c.side), c.node, c.turn, driven=c.driven, limit=self.limit, **t)

    def per_wheel(self, load: float) -> tuple:
        """(tonnes on each wheel with this load in its middle, a sentence that says what that is worth)."""
        n = len(self.corners) * self.wheel_["n"]
        got = (self.own + load) / n
        return round(got, 1), f"About {got:.0f} t on each of its {n} wheels. {SAID}"

    # ---- what others ask
    def value(self, name):
        return self.got[name] if name in self.got else self.sp.get(name)

    def listed(self, name):
        v = self.sp.get(name)
        return list(v) if isinstance(v, (list, tuple)) else []

    def size(self) -> Size:
        return Size(self.x0, self.x1, self.wide, self.high, special=True)

    def waist(self):
        return -9.0

    def coupling(self):
        return {}

    def pieces(self):
        return self.pieces_

    def nodes(self) -> dict:
        """What several shapes move with: {"hoist": kit.Door(where it is now, "slide", (0, 0, how far it goes up), on)}. ``ways`` = both ends."""
        return self.nodes_

    def ways(self) -> dict:
        """How far what slides may go from where it stands now, metres: {node: (axis, least, most)}."""
        return self.extra

    def moves(self, node, at, axis, lo, hi, on=""):
        """A part that slides: ``at`` = where it is now, ``lo`` … ``hi`` metres from there along ``axis`` ("x", "y", "z")."""
        far = [0.0, 0.0, 0.0]
        far["xyz".index(axis)] = round(hi, 4)
        self.nodes_[node] = kit.Door(tuple(round(float(c), 4) for c in at), "slide", tuple(far), on)
        self.extra[node] = (axis, round(lo, 4), round(hi, 4))

    def axle_list(self):
        t, out, by = self.wheel_, [], {}
        for c in self.corners:
            by.setdefault(round(c.x, 3), {})[c.side] = c
        for x in sorted(by, reverse=True):
            p = by[x]
            le, ri = p.get(1), p.get(-1)
            if le is None or ri is None:
                continue
            for k in range(t["n"]):
                s = (1 if k == 0 else -1) * t["gap"] / 2 if t["n"] == 2 else 0.0
                n = f"wheel_{k + 1}"
                out.append(kit.Axle(x, abs(le.y) + s, t["r"], t["w"], {"L": f"{le.node}.{n}", "R": f"{ri.node}.{n}"}, True, le.driven, False))
        return out

    def pose(self):
        return {c.node: c.turn / self.limit for c in self.corners}


class StraddleFrame(Frame):
    shelf = SHELF
    limits = (BUDGET, FAR)

    def __init__(self, layout, fields, title, order=(), lead=(), lucky=None):
        super().__init__()
        self._layout, self._fields, self._title, self.order, self.lead, self._lucky = layout, fields, title, order, lead, lucky
        SHELF.changed.append(self.forget)

    def fields(self, sp):
        return self._fields(sp)

    def work_out(self, sp):
        return self._layout(sp, self.fields(sp))

    def title(self, sp):
        return self._title(self.layout(sp))

    def random(self, sp, seed, held):
        t = super().random(sp, seed, held)
        for n, choices in (self._lucky or {}).items():
            if held(n) is None and t.get(n) is None:
                t = {**t, n: pick(seed, n, choices)}
        return self.give_way(t, {n for n in (self._lucky or {}) if held(n) is not None})[0]


def machine(i: str, title: str, about: str, layout, fields, name, colour: str, order=(), lead=(), lucky=None) -> tuple:
    """(its kind, its design, its frame): one of each a machine."""
    frame = StraddleFrame(layout, fields, name, order, lead, lucky)

    def make(sp, level="near", split=False):
        lay = frame.layout(sp)
        return joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)
    return (Kind(i, title, "machine", (), weight=0.0, plates=False, waist=lambda sp: -9.0, pose=lambda sp: frame.layout(sp).pose()),
            Design(i, title, i, lambda sp: frame.layout(sp).size(), make, weight=0.0, offered=False, colour=colour, about=about, zones=lambda sp: False, fields=(), frame=frame), frame)


__all__ = ["BUDGET", "CRAB", "Corner", "FAR", "Number", "RADIUS", "SAID", "SHELF", "Size", "Straddle", "between", "machine", "one", "shape", "wheels_field"]
