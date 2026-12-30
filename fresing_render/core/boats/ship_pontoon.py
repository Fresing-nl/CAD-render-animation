"""A working pontoon (task 0890e3; no Blender): a flat box with an opening at one end for what works through it, a narrower stern on a long one, a slot for a spud that moves. ``Plan`` = where
all of that lies on a dredger with a cutter, from her length and how deep she digs: hull, ladder, spuds, house and pumps read the same numbers (the fact ``cuts``), none knows another.

Metres; x forward from the middle of her length, y to port, z up from the water. Sizes: six real ones from 16 to 59 m of hull (``tasks/0890/REF-ships.md``, family 5; task 0890e3's report)."""
from __future__ import annotations

import math
from dataclasses import dataclass, replace
from functools import lru_cache

import manifold3d as m3
import numpy as np

from .cabin import ccw
from .hull import arrays, side_prism
from .ship_form import Area, Form, painted
from .ship_forms import weigh

# her hull's length: how deep she digs, how far her ladder stands out over the bow, her cutter, spuds and pipe (across), how far her spud carries her on, how high her frame stands over the
# water, the size of her gear
REAL = np.array([(16.5, 9, 8.2, 1.15, .406, .35, 0, 4.4, .56), (19.8, 12, 10.0, 1.45, .508, .45, 0, 5.2, .64), (25.5, 14, 11.8, 1.625, .61, .50, 0, 6.3, .74), (33, 16, 13.2, 1.81, .711, .60, 4.75, 8.3, .84),
                 (49.3, 18, 10.0, 2.10, .914, .65, 6, 13.2, 1.02), (58.8, 25, 9.4, 2.10, .914, .65, 6, 14.6, 1.08)], float)
SLOPE = 50.0                                                            # degrees her ladder hangs down at her greatest depth
CARRY = 30.0                                                            # from this length on her spud stands in a carriage
TOWER = 45.0                                                            # … her control house is a tower, pump and engines stand in the open
STEP = 40.0                                                             # … and her stern is narrower


def real(length: float, k: int) -> float:
    """A number of the table for a hull of this length."""
    return float(np.interp(length, REAL[:, 0], REAL[:, k]))


@dataclass(frozen=True)
class Plan:
    length: float
    beam: float
    tall: float                         # her deck over the water
    dig: float
    ladder: float                       # from its hinge to the cutter's middle
    slot: float                         # how long the opening at the bow is …
    gap: float                          # … and half its breadth
    step: float                         # how much shorter her sides are at the stern …
    narrow: float                       # … and half the breadth of what goes on there
    stroke: float                       # how far the spud moves in its slot; 0: it stands behind the stern
    car: float                          # half the breadth of that slot

    # ---- sizes of her gear
    @property
    def k(self) -> float:
        return real(self.length, 8)

    @property
    def cutter(self) -> float:
        """The cutter's radius."""
        return real(self.length, 3) / 2

    @property
    def spud(self) -> float:
        return real(self.length, 4) / 2

    @property
    def pipe(self) -> float:
        """The radius of the pipe that carries off the sand."""
        return real(self.length, 5) / 2 + .02

    @property
    def head(self) -> float:
        """The frame's head over the deck."""
        return real(self.length, 7) - self.tall

    # ---- places, over the deck where it says z
    @property
    def bow(self) -> float:
        return self.length / 2

    @property
    def back(self) -> float:
        """x where the opening ends."""
        return self.bow - self.slot

    @property
    def hinge(self) -> tuple:
        """The ladder's hinge from the bow at deck height."""
        return -self.slot + .55 * self.k, 0.0, .30 * self.k - self.tall

    @property
    def carriage(self) -> tuple:
        """x of the spud's slot, from her stern."""
        return 1.1, 1.1 + self.stroke + 2.6 * self.k

    @property
    def pipe_at(self) -> tuple:
        """(y, z over the deck) of the pipe where it leaves her."""
        return (0.0 if not self.stroke else -(self.car + .66 * self.k + .32 + self.pipe) if self.step else -(self.beam / 2 - .75 - self.pipe)), 2.32 + .5 * self.k

    @property
    def outlet(self) -> tuple:
        """Where that pipe ends behind her, over the water: a floating one goes on from there. From her stern at deck height."""
        return -1.55 * self.k - 2.2 * self.pipe, self.pipe_at[0], .55 * self.k - self.tall

    @property
    def spuds(self) -> tuple:
        """((x, y) of the spud she works with, (x, y) of the one she steps with), from her stern; the first one's where it stands at the front of its slot."""
        off = self.spud + .30 * self.k
        if not self.stroke:
            y = .27 * self.beam
            return (-off, y), (-off, -y)
        return (self.carriage[1] - 1.3 * self.k, 0.0), (self.step - off, (self.narrow + self.beam / 2) / 2 if self.step else .30 * self.beam)

    @property
    def spud_long(self) -> float:
        return self.dig + self.tall + 4.7 * self.k

    @property
    def arm(self) -> float:
        """How broad the deck is beside the opening."""
        return self.beam / 2 - self.gap

    def slope(self, depth: float) -> float:
        """Degrees the ladder hangs down when its cutter cuts ``depth`` metres under the water."""
        x, _y, z = self.hinge
        lo, hi = -10.0, 75.0
        for _ in range(40):
            a = (lo + hi) / 2
            low = z + self.tall - self.ladder * math.sin(math.radians(a)) - self.cutter * math.cos(math.radians(a))
            lo, hi = (a, hi) if -low < depth else (lo, a)
        return (lo + hi) / 2

    @property
    def up(self) -> float:
        """The same when it is lifted: her cutter hangs clear of the water."""
        return self.slope(-.35 * self.k)

    def cuts(self) -> tuple:
        return tuple(round(q, 4) for q in (self.dig, self.ladder, self.slot, self.gap, self.step, self.narrow, self.stroke, self.car))


def planned(length, beam, tall, dig=None, stroke=None) -> Plan:
    dig = real(length, 1) if dig is None else dig
    stroke = (real(max(length, 33), 6) if length >= CARRY else 0.0) if stroke is None else stroke
    k, r = real(length, 8), real(length, 3) / 2
    ladder = (dig + .30 * k - r * math.cos(math.radians(SLOPE))) / math.sin(math.radians(SLOPE))
    slot = max(3.2 * k + 1.2, ladder + .55 * k - real(length, 2))
    long = length >= STEP
    return Plan(length, beam, tall, dig, ladder, slot, max(1.16 * r + .16, .150 * beam), .20 * length if long else 0.0, .285 * beam if long else beam / 2, stroke, real(length, 4) / 2 + .32 * k)


def plan_of(v) -> Plan:
    """The plan a module works by: from her hull, or – on a hull without one – as this file would lay her out."""
    c = getattr(v, "cuts", None) if "cuts" in v._got else None
    return Plan(v.length, v.beam, v.tall, *c) if c else planned(v.length, v.beam, v.tall)


# --------------------------------------------------------------------------------------------- the hull's form
class Barge(Form):
    family = "barge"
    ballast = .30

    def __init__(self, length, beam, depth, draught, dig, stroke):
        self.length, self.beam, self.depth, self.draught = length, beam, depth, draught
        self.stern, self.bow = -length / 2, length / 2
        self.plan = planned(length, beam, depth - draught, dig, stroke)
        self.cuts = self.plan.cuts()
        self.why = tuple(self._why())
        self.water = lru_cache(8)(self._water)

    def _why(self):
        p = self.plan
        most = .47 * self.length
        if p.slot > most:
            far = p.dig
            while far > 3 and planned(self.length, self.beam, p.tall, far, p.stroke).slot > most:
                far -= .5
            yield f"A ladder for {p.dig:g} m needs an opening of {p.slot:.1f} m in her bow; a hull of {self.length:g} m digs {math.floor(far):.0f} m at most", ("length", "dig")
        if p.stroke and p.carriage[1] > .30 * self.length + 1:
            yield f"A spud that moves {p.stroke:g} m takes {p.carriage[1]:.1f} m of her stern; a hull of {self.length:g} m has {.30 * self.length + 1:.1f} m for it", ("stroke", "length")
        if p.arm < 1.25:
            yield f"Beside the ladder {max(0, p.arm):.1f} m of deck are left on each side; it needs 1.3 m", ("beam",)

    # ---- her decks
    def deck(self, x) -> float:
        return self.depth - self.draught

    def edge(self, x) -> float:
        if not self.stern - 1e-6 <= x <= self.bow + 1e-6:
            return 0.0
        return self.plan.narrow if x < self.stern + self.plan.step else self.beam / 2

    def side(self, x, z) -> float:
        return self.edge(x) if -self.draught <= z <= self.depth - self.draught else 0.0

    def under(self, x, y) -> float:
        return -self.draught

    def areas(self) -> tuple:
        return (Area("main", self.stern, self.bow, self.deck(0), min(self.plan.narrow, self.beam / 2)),)

    def outline(self) -> list:
        """Her deck seen from above, port side first, without the spud's slot."""
        p, b = self.plan, self.beam / 2
        half = [(self.stern, p.narrow), *([(self.stern + p.step, p.narrow), (self.stern + p.step, b)] if p.step else []), (self.bow, b), (self.bow, p.gap), (p.back, p.gap)]
        return half + [(x, -y) for x, y in half[::-1]]

    def slots(self) -> list:
        """Openings right through her beside the one at the bow: (x0, x1, half breadth)."""
        p = self.plan
        return [(self.stern + p.carriage[0], self.stern + p.carriage[1], p.car)] if p.stroke else []

    # ---- her shape
    def solid(self, fine) -> m3.Manifold:
        D, T, r = self.depth, self.draught, .34 * self.depth
        M = m3.CrossSection([ccw(self.outline())])
        for a, b, h in self.slots():
            M = M - m3.CrossSection([[(a, -h), (b, -h), (b, h), (a, h)]])
        M = M.extrude(D).translate([0, 0, -T])
        # her ends rise a little from her bottom, her bilges are cut off
        M = M ^ side_prism([(self.stern + .8 * r, -T), (self.bow - r, -T), (self.bow, -T + r), (self.bow, 9), (self.stern, 9), (self.stern, -T + .8 * r)], -self.beam, self.beam)
        b, q = self.beam / 2, .09 * D
        P = m3.CrossSection([ccw([(-b + q, -T), (b - q, -T), (b, -T + q), (b, 9), (-b, 9), (-b, -T + q)])]).extrude(2 * self.length + 4).rotate([90, 0, 90]).translate([-self.length - 2, 0, 0])
        return M ^ P

    def _water(self, draught=None):
        T = self.draught if draught is None else draught
        w = weigh(self.solid((8, 20)), T, T - self.draught)
        return replace(w, block=w.weight / 1.025 / max(1e-6, w.lwl * w.bwl * T))

    def skin(self, M, angle=28.0) -> list:
        return painted(self, M, angle)

    def body(self) -> float:
        """Tonnes of her steel: .17 t for every cubic metre of a small one, .27 t of a large one (from the weights the makers give, less her gear)."""
        return float(np.interp(self.length, (25, 50), (.17, .27))) * abs(self.solid((8, 20)).volume())


__all__ = ["Barge", "Plan", "arrays", "plan_of", "planned", "real"]
