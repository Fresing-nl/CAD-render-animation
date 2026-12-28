"""A concrete pump on its legs, as numbers (task 0894h): how long the truck's body gets, where the legs are hinged, how far they go out, what stands in the arm's way.

Places are the bodies': (d, y, z), d metres back from the body's front, y to the left, z above the frame. Two makes of front legs (``LEGS``):
``swing`` a box along the side, hinged at its rear end: it swings out and two beams slide out of it; ``curve`` a bent beam that slides out on its own arc, the
left one and the right one crossing behind the cab. The rear ones swing out in both; the smallest pump's go straight down.
"""
from __future__ import annotations

import functools
import math
from dataclasses import dataclass, replace

import numpy as np

from . import pump_arm as PA

WIDTH = {24: (4.7, 2.3), 28: (5.9, 3.6), 36: (6.2, 5.6), 42: (7.8, 7.8), 52: (8.9, 9.9), 60: (9.3, 11.8)}              # between the feet: front, rear
FRONT_JACK = (.42, 1.10)                       # where the front feet are on the road: d, y
REAR_JACK = 1.72                               # this far before the body's end
REAR_Y = 1.10
HINGE_Y = .90
OPEN = 40.0                                    # how far the front legs swing out, degrees
BOW, FIRST = 6.0, 50.0                         # the bent beam: its radius; how far to the front it points where it comes out, degrees
TIMBER = .10                                   # what is laid under a foot
PLATE = .30                                    # half a foot plate's timber


def length(size, fold):
    """The body's length: the hopper ends a little behind the folded arm."""
    return round(round((PA.arm(size, fold).rear + .16) / .05) * .05, 2)


@dataclass(frozen=True)
class Leg:
    node: str                                  # "front" or "rear" + the side
    side: int
    jack: tuple                                # d, y on the road
    foot: tuple                                # d, y as far out as it goes
    hinge: tuple                               # d, y of what it turns about
    turn: float                                # degrees about the upright, seen from above to the left +
    out: float = 0.0                           # metres its beams slide out after that
    kind: str = "swing"

    def at(self, share=1.0, beams=None):
        """The foot's place (d, y) when it has gone ``share`` of its way (first it swings, then the beams slide)."""
        b = share if beams is None else beams
        if self.kind == "slide":
            return self.jack[0], self.jack[1] + self.side * self.out * b
        t = math.radians(self.turn * share)
        x, y = self.hinge[0] - self.jack[0] + self.out * b, self.jack[1] - self.hinge[1]
        return self.hinge[0] - (x * math.cos(t) - y * math.sin(t)), self.hinge[1] + x * math.sin(t) + y * math.cos(t)


def hinges(size, fold):
    """d of the front box's hinge and of the rear leg's."""
    L = length(size, fold)
    j = L - REAR_JACK
    lr = {24: 0.0, 28: 2.7, 36: 3.3, 42: 4.0, 52: 5.5, 60: 6.0}[size]
    lr = min(lr, j - 2.95)
    return (min(j - lr - .30, {24: 2.3, 28: 2.6, 36: 2.9, 42: 3.3, 52: 3.8, 60: 3.6}[size]), j - lr) if lr else (2.3, j)


@functools.lru_cache(None)
def legs(size, fold, make="swing") -> tuple:
    """The four, the left ones first."""
    wf, wr = WIDTH[size]
    hf, hr = hinges(size, fold)
    j = length(size, fold) - REAR_JACK
    d, y = FRONT_JACK
    if make == "slide":                                                    # straight out from under the turret, the rear ones only down
        front = ("slide", (d, y), (d, y), 0.0, round(wf / 2 - y, 3))
    elif make == "curve":                                                    # along a circle: it comes out pointing FIRST degrees to the front, further on less
        g = math.radians(FIRST)
        mid = (d + BOW * math.cos(g), y + BOW * math.sin(g))
        front = ("curve", (d, y), mid, FIRST - math.degrees(math.asin((mid[1] - wf / 2) / BOW)), 0.0)
    else:
        t = math.radians(OPEN)
        far = (wf / 2 - HINGE_Y - (y - HINGE_Y) * math.cos(t)) / math.sin(t)              # along the box, from its hinge
        front = ("swing", (d, y), (hf, HINGE_Y), OPEN, round(far - (hf - d), 3))
    if j - hr < .1 or make == "slide":
        y = min(wr / 2, 1.15)
        rear = ("down", (j, y), (j - .4, y), 0.0, 0.0)
    else:
        q = math.atan2(REAR_Y - HINGE_Y, j - hr)
        rear = ("swing", (j, REAR_Y), (hr, HINGE_Y), -math.degrees(math.asin((wr / 2 - HINGE_Y) / math.hypot(j - hr, REAR_Y - HINGE_Y)) - q), 0.0)
    out = []
    for s, side in ((1, ".L"), (-1, ".R")):
        for name, (kind, jack, hinge, turn, far) in (("front", front), ("rear", rear)):
            leg = Leg(name + side, s, (jack[0], s * jack[1]), jack, (hinge[0], s * hinge[1]), s * turn, far, kind)
            out.append(replace(leg, foot=tuple(round(c, 4) for c in leg.at())))
    return tuple(out)


# --------------------------------------------------------------------------------------------- what the arm must keep clear of
@dataclass(frozen=True)
class Post:
    """Something that stands on the ground: an outline seen from above, [(d, y)], and how high it is above the frame."""
    what: str
    outline: tuple
    top: float


def box(what, d0, d1, y0, y1, top):
    return Post(what, ((d0, y0), (d1, y0), (d1, y1), (d0, y1)), top)


def bar(what, p, q, half, top):
    """A beam from p to q, seen from above."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    u = (q - p) / max(1e-6, np.hypot(*(q - p)))
    n = np.array([-u[1], u[0]]) * half
    p, q = p - u * half, q + u * half
    return Post(what, tuple(map(tuple, (p - n, q - n, q + n, p + n))), top)


def pump_front(size, make="swing"):
    """How far before the body's end the pump's drive cylinders begin (the bent legs may push it back a little: ``pump_truck.pump_room``)."""
    s = .80 if make == "slide" else 1.40 if size <= 36 else 1.70
    return 1.12 + .02 + s + .36 + s + .06


@functools.lru_cache(None)
def rest(size, fold) -> tuple:
    """(d, z) of the pad the folded arm lies on: over the pump's front end."""
    a = PA.arm(size, fold)
    d = length(size, fold) - pump_front(size) + .10
    low = 9.0
    for k, s in enumerate(a.skeleton(PA.folded(a))):
        if abs(a.y[k]) - a.wide[k] < .42:
            u = s[:, 0] if s[0, 0] < s[-1, 0] else s[::-1, 0]
            zz = (s[:, 1] - s[:, 2]) if s[0, 0] < s[-1, 0] else (s[:, 1] - s[:, 2])[::-1]
            low = min(low, float(np.interp([d - .06 - PA.TURRET, d + .06 - PA.TURRET], u, zz).min()))
    return round(d, 3), round(low - .012, 3)


DECK = .98                                     # the front deck, the boxes of the legs
LOW = .62                                      # the walkway and the pump behind it
RAIL = 1.42                                    # the control stand and its rail, at the rear on the left
STAND_Y = .72                                  # they stand further out than this
JACK = 1.12                                    # a jack's head


def truck(size, fold, make="swing", out=("front.L", "front.R", "rear.L", "rear.R"), cab_roof=3.05, frame_z=1.06, cab_gap=.12, lid=False) -> list:
    """What the truck puts in the arm's way, with the legs named in ``out`` standing out."""
    L = length(size, fold)
    got = [box("cab", -cab_gap - 2.45, -cab_gap, -1.50, 1.50, cab_roof - frame_z), box("deck", 0.0, L - 3.2, -1.25, 1.25, DECK), box("deck", L - 3.2, L, -1.25, 1.25, LOW),
           box("control stand", L - 2.95, L - .76, STAND_Y, 1.25, RAIL),
           box("rail", L - 2.95, L - 1.18, -STAND_Y - .03, -STAND_Y + .02, RAIL)]
    if make != "slide":
        d, z = rest(size, fold)
        got.append(box("arm rest", d - .08, d + .08, -.40, .40, z))
    else:                                                                  # (this one carries a mixer drum)
        got.append(box("drum", 2.2, L - 1.5, -.96, .96, 2.10))
    if lid:
        got.append(box("lid", L - 1.18, L - .98, -.76, .76, 1.64))
    for g in legs(size, fold, make):
        if g.kind == "down":
            got.append(box("leg", g.jack[0] - .12, g.jack[0] + .12, g.jack[1] - .12, g.jack[1] + .12, JACK))
        if g.node in out and g.kind != "down":
            a = np.array(g.hinge if g.kind == "swing" else g.jack)
            got.append(bar("leg", a, g.foot, .24, JACK))
    return got


def rides(b, node, on):
    """What sits in something that slides goes along with that (``Works.move`` says so by itself only for what turns)."""
    b.doors[node] = replace(b.doors[node], on=on)
