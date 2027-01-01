"""The self-propelled modular transporter (task 0889a; no Blender): its real sizes, and how its wheels stand.

A transporter = trains side by side; a train = modules in a row; a module = 2 – 8 axle lines on one bed; a line = two wheel pairs, each on a bent arm
under a turntable of its own. ``TYPES`` = one row of numbers per kind of module, from the makers' sheets (``tasks/0889/REF-heavy.md`` says which).
What is not on a sheet (arm, ring, web) is worked out here so that every wheel pair turns all the way round at every height and touches nothing.

Metres and tonnes; x forward, y left. ``spmt_frame.py`` puts one together, ``heavy_parts/`` draws, ``tasks/0889/SPMT-API.md`` explains.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from .spec import Kind

MODULES = (2, 3, 4, 5, 6, 8)            # lines a module can have
SAID = "An estimate that looks right; it is no transport plan"


@dataclass(frozen=True)
class Type:
    """One kind of module. Lengths in metres, ``tonnes`` = what one line carries, itself included."""
    id: str
    label: str
    width: float                        # the bed
    spacing: float                      # from line to line
    mid: float                          # bed height in the middle of its stroke
    stroke: float                       # … and how far up and down from there
    pair: float                         # y of a pair's turntable
    r: float                            # tyre: radius, width
    tw: float
    over: float                         # a pair, over its tyres
    tonnes: float
    own: float                          # own weight of one line
    twin: bool = False                  # four small tyres a pair
    beside: float = .47                 # gap between two trains coupled side by side
    half: bool = False                  # there is a half module: one and a half wide
    ahead: float = .60                  # the arm's hinge before the turntable's middle
    lean: float = 10.0                  # degrees an axle can lean on its arm before a tyre meets the cylinder
    solid: bool = False                 # tyres of solid rubber: smooth, no blocks (steel works, factories: 0889b)

    @property
    def low(self):
        return round(self.mid - self.stroke, 3)

    @property
    def high(self):
        return round(self.mid + self.stroke, 3)

    @property
    def gap(self):
        """Between the two wheels of a pair."""
        return self.over - 2 * (2 * self.tw + .035 if self.twin else self.tw)

    @property
    def edge(self):
        """How thick the bed is at its side: at its lowest it must still stand clear of the tyres."""
        return round(self.low - 2 * self.r - .02, 3)

    @property
    def hinge(self):
        """The arm's hinge below the bed's top."""
        return round(self.mid - self.r - .12, 4)

    @property
    def web(self):
        """The middle girder's lower edge below the bed's top: the arms pass under it."""
        return round(self.hinge - .13, 4)

    @property
    def eye(self):
        """The coupling pin below the bed's top."""
        return round(self.web - .11, 4)

    @property
    def arm(self):
        """The swinging arm, hinge to axle."""
        return math.hypot(self.ahead, .12)


TYPES = {t.id: t for t in (
    Type("normal", "Normal, 2.43 m wide", 2.43, 1.40, 1.500, .350, .75, .475, .315, .930, 48.8, 4.23),
    Type("light", "Light, 2.43 m wide", 2.43, 1.40, 1.500, .325, .755, .4475, .285, .925, 40.0, 4.15),
    Type("heavy", "Heavy, lines 1.6 m apart", 2.43, 1.60, 1.515, .350, .74, .4975, .385, .975, 60.0, 5.15, lean=7.0),
    Type("wide", "Wide and low, 3 m, small twin tyres", 3.00, 1.50, 1.220, .300, .90, .3825, .215, 1.160, 45.0, 4.28, twin=True, beside=.30, half=True, ahead=.56, lean=8.0),
    Type("wide_single", "Wide, 3 m, large tyres", 3.00, 1.50, 1.450, .325, 1.04, .4475, .285, .925, 48.4, 4.60, beside=.30, half=True))}


def swing(t: Type, height: float) -> tuple:
    """(how far the arm hangs down in degrees, the axle's x from the turntable's middle, its z below the bed's top) with the bed at this height."""
    down = height - t.r - t.hinge                                       # axle below hinge
    return math.degrees(math.asin(down / t.arm)), t.ahead - math.sqrt(t.arm ** 2 - down ** 2), -(height - t.r)


@lru_cache(None)
def web_half(kind: str, below: float) -> float:
    """Half the width the middle girder may have so far below the bed's top: no tyre and no bent arm reaches it, at any height and angle."""
    t = TYPES[kind]
    zs, xs = (t.edge + .05, (t.edge + t.hinge) / 2 - .10, t.hinge - .13), (.318, t.ahead * .5 + .186, t.ahead + .055)       # the arm's front, as it is drawn
    x = xs[0] + (xs[1] - xs[0]) * (below - zs[0]) / (zs[1] - zs[0]) if below < zs[1] else xs[1] + (xs[2] - xs[1]) * (below - zs[1]) / (zs[2] - zs[1])
    out = min(.26, t.pair - math.hypot(max(xs[0], x), min(.25, t.gap - .055) / 2) - .012)
    for k in range(29):
        h = t.low + 2 * t.stroke * k / 28
        _a, x, z = swing(t, h)
        up = -below - z
        if abs(up) < t.r:
            out = min(out, t.pair - math.hypot(t.over / 2 - .004, math.sqrt(t.r ** 2 - up ** 2) + abs(x)) - .008)
    return max(out, .022)


@lru_cache(None)
def reach(kind: str, below: float) -> float:
    """How far from its turntable's middle a turning pair comes so far below the bed's top, at any height: its tyres, its bent arm."""
    t = TYPES[kind]
    z0, z1, x1 = t.edge, t.hinge, t.ahead
    arm = x1 + .115 if below > z1 - .14 else .32 + (x1 - .27) * max(0.0, (below - z0 - .05) / max(.05, z1 - z0 - .19))
    out = math.hypot(arm, min(.25, t.gap - .055) / 2)
    for k in range(29):
        _a, x, z = swing(t, t.low + 2 * t.stroke * k / 28)
        up = -below - z
        if abs(up) < t.r:
            out = max(out, math.hypot(t.over / 2 - .004, math.sqrt(t.r ** 2 - up ** 2) + abs(x)))
    return out


def end_free(kind: str, below: float, back: float = .02) -> tuple:
    """At a bed's end, ``back`` metres into it: what stands there must have |y| below the first or above the second number – between them the
    first pair turns. (1e3, 0) = free all the way."""
    t = TYPES[kind]
    r, d = reach(kind, below) + .012, t.spacing / 2 - back
    if r <= d:
        return 1e3, 0.0
    a = math.sqrt(r * r - d * d)
    return t.pair - a, t.pair + a


# --------------------------------------------------------------------------------------------- how the wheels stand
def folded(deg: float, side: int) -> float:
    """The same rolling direction within a quarter turn; a pair turned square to the bed has its arm on the outside."""
    d = (deg + 90.0) % 180.0 - 90.0
    return 90.0 * side if abs(abs(d) - 90.0) < 1e-6 else d


def angles(places: list, wheels: str, radius: float, crab: float, middle: tuple, close: bool = False) -> list:
    """Every pair square to the line to one point of the ground: [(x, y, side)] -> degrees from straight ahead, + = to the left.
    ``wheels``: straight, left, right (a bend of ``radius`` round a point beside ``middle``), crab, cross, spot (round ``middle`` itself).
    ``close``: trains coupled side by side – crosswise all arms point the same way, or those of two neighbours would meet."""
    if wheels in ("straight", "crab", "cross"):
        a = {"straight": 0.0, "crab": crab, "cross": 90.0}[wheels]
        return [90.0 if close and wheels == "cross" else folded(a, s) for _x, _y, s in places]
    cx, cy = middle[0], middle[1] + {"left": radius, "right": -radius, "spot": 0.0}[wheels]
    out = []
    for x, y, s in places:
        dx, dy = x - cx, y - cy
        out.append(0.0 if math.hypot(dx, dy) < 1e-6 else folded(math.degrees(math.atan2(dx, -dy)), s))
    return out


def outline(t: Type, height: float) -> list:
    """What a pair covers on the ground, from its turntable's middle: rectangles (x0, x1, half width): its tyres, its arm with the hinge."""
    _a, x, _z = swing(t, height)
    return [(x - t.r, x + t.r, t.over / 2), (min(0.0, x), t.ahead + .115, min(.18, t.gap / 2 + .004))]


def touch(t: Type, height: float, a: tuple, b: tuple) -> bool:
    """Do two pairs (x, y, degrees) stand in each other's way?"""
    if math.hypot(a[0] - b[0], a[1] - b[1]) > 2.4:
        return False
    boxes = []
    for x, y, d in (a, b):
        c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
        boxes.append([[(x + u * c - v * s, y + u * s + v * c) for u, v in ((x0, -h), (x1, -h), (x1, h), (x0, h))] for x0, x1, h in outline(t, height)])
    return any(_cross(p, q) for i, p in enumerate(boxes[0]) for j, q in enumerate(boxes[1]))


def _cross(p, q) -> bool:
    """Two rectangles: no line between them."""
    for r in (p, q):
        for i in (0, 1):
            nx, ny = r[i + 1][1] - r[i][1], r[i][0] - r[i + 1][0]
            m = math.hypot(nx, ny)
            u, v = ([(a * nx + b * ny) / m for a, b in k] for k in (p, q))
            if max(u) <= min(v) + .004 or max(v) <= min(u) + .004:
                return False
    return True


def _pose(sp):
    from .spmt_frame import FRAME
    return FRAME.layout(sp).pose()


KINDS = (Kind("spmt", "Modular transporter", "machine", (), weight=0.0, plates=False, waist=lambda sp: -9.0, pose=_pose),)
