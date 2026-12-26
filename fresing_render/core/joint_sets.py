"""Ready joints (task 0857c): the sums behind joints that belong together – no Blender.

A ball, a universal joint, a screw, a cylindrical joint, a flat one and a pin in a slot are each made of two or three
ordinary joints (``blender/joint_sets.py`` makes them). This module holds what they are made of and every number they need:

- ``KINDS`` – name, one line for the picture window, the joints it is made of (``Role``) and what the user clicks;
- **ball**: ``stem`` = which way its own line points, ``ball_axes`` = the three lines, ``turned`` / ``angles`` = three
  angles <-> one orientation. Three turns stand in line when the second is at 90°: ``angles`` gives the three values of any
  orientation, the ones nearest to where the joint stands, so turning it by hand goes through 90° without a stop;
- **universal**: ``Cross`` = the shafts' lines and the cross's pins; ``out`` / ``rock`` = how far the second shaft and the
  cross stand for an angle of the first (exact); ``curves`` = the same as points for "follows by a curve";
- **screw**: ``pitch_for`` = the usual pitch of a spindle of that size, ``advance`` = mm a turn, with its sign;
- **pin in a slot**: ``find_slot`` = the straight slot round a pin from its two round ends.

Units: metres and radians unless a name says ``deg`` or ``mm``; lines are (point, unit direction).
"""

from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

BALL, UNIVERSAL, SCREW, CYLINDRICAL, FLAT, SLOT = "BALL", "UNIVERSAL", "SCREW", "CYLINDRICAL", "FLAT", "SLOT"
ROTATE, SLIDE = "ROTATE", "SLIDE"

MEET = 5e-4                   # m: the lines of two shafts that pass closer than this meet
SQUARE = 0.02                 # cosine: two lines this near to 90° are square to each other
SAME_WAY = 0.9998             # cosine: two lines this near point the same way (1.1°)
MOST_BEND = math.radians(60)  # a universal joint bends less than this
STRAIGHT = math.radians(0.01)
CURVE_STEP = 2.0              # degrees between two points of a universal joint's curves


class Role(NamedTuple):
    """One of the joints a set is made of."""
    key: str
    kind: str                 # ROTATE / SLIDE
    words: str                # behind the set's name: "Hook: tilt 1"
    worked: bool = False      # the set works it out (it follows): no slider


class Kind(NamedTuple):
    key: str
    name: str
    line: str                 # one line under its picture
    roles: tuple
    clicks: tuple             # what is asked, one text per click
    moves_first: bool         # what moves is selected before the first click
    icon: str


KINDS = {k.key: k for k in (
    Kind(BALL, "Ball", "Turns every way about the middle of a ball: tow hooks, hangers, lamp arms",
         (Role("tilt1", ROTATE, "tilt 1"), Role("tilt2", ROTATE, "tilt 2"), Role("turn", ROTATE, "turn")),
         ("Click the ball, or the socket it sits in",), True, "SPHERE"),
    Kind(UNIVERSAL, "Universal", "Two shafts at an angle with a cross between them: the second one turns unevenly, as a real one",
         (Role("in", ROTATE, "shaft"), Role("cross", ROTATE, "cross", True), Role("out", ROTATE, "second shaft", True)),
         ("1 of 3: click the first shaft, the one you turn: a round face", "2 of 3: click the second shaft: a round face",
          "3 of 3: click the cross between them"), False, "CON_TRACKTO"),
    Kind(SCREW, "Screw", "A turn that also moves along by its pitch: spindles, jacks, clamps",
         (Role("turn", ROTATE, "turn"), Role("along", SLIDE, "travel", True)),
         ("1 of 2: click the spindle: a round face", "2 of 2: click its nut"), False, "MOD_SCREW"),
    Kind(CYLINDRICAL, "Cylindrical", "Turns and slides on one line, each by itself: a shaft in a bush, a drill",
         (Role("along", SLIDE, "slide"), Role("turn", ROTATE, "turn")),
         ("Click the shaft, or the hole it runs in",), True, "MESH_CYLINDER"),
    Kind(FLAT, "Flat", "Slides two ways over a face and turns on it: parts on a table, skids",
         (Role("x", SLIDE, "slide 1"), Role("y", SLIDE, "slide 2"), Role("turn", ROTATE, "turn")),
         ("Click the flat face it lies on",), True, "MESH_PLANE"),
    Kind(SLOT, "Pin in a slot", "Slides along a slot, from end to end, and turns about its pin: links, latches",
         (Role("along", SLIDE, "slide"), Role("turn", ROTATE, "turn")),
         ("1 of 2: click the pin", "2 of 2: click the slot: one of its round ends or sides"), True, "ARROW_LEFTRIGHT"),
)}


def unit(v) -> np.ndarray:
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    if n < 1e-12:
        raise ValueError("a direction of no length")
    return v / n


def rotation(axis, angle: float) -> np.ndarray:
    """3 x 3: a turn by ``angle`` about ``axis`` (right hand)."""
    x, y, z = unit(axis)
    c, s = math.cos(angle), math.sin(angle)
    k = np.array(((0.0, -z, y), (z, 0.0, -x), (-y, x, 0.0)))
    return np.eye(3) + s * k + (1.0 - c) * (k @ k)


def angle_about(axis, a, b) -> float:
    """How far ``a`` turns about ``axis`` to point as ``b`` does (-pi … pi; what lies along the axis does not count)."""
    k = unit(axis)
    a, b = np.asarray(a, float), np.asarray(b, float)
    a, b = a - k * float(a @ k), b - k * float(b @ k)
    return math.atan2(float(np.cross(a, b) @ k), float(a @ b))


def snapped(d, within: float = math.radians(15)) -> np.ndarray:
    """``d``, or the model axis (either way) it lies within ``within`` of."""
    d = unit(d)
    k = int(np.argmax(np.abs(d)))
    e = np.zeros(3)
    e[k] = math.copysign(1.0, d[k])
    return e if float(d @ e) >= math.cos(within) else d


# ---------------------------------------------------------------------------------------------------------------------
# ball
# ---------------------------------------------------------------------------------------------------------------------

def stem(centre, middle, size: float) -> np.ndarray:
    """Which way the ball's own line points: from the ball to the middle of what moves; straight up when that middle is at
    the ball. A line near a model axis is that axis."""
    d = np.asarray(middle, float) - np.asarray(centre, float)
    return snapped(d) if float(np.linalg.norm(d)) > 0.05 * max(size, 1e-6) else np.array((0.0, 0.0, 1.0))


def ball_axes(own) -> np.ndarray:
    """(3, 3) the lines of tilt 1, tilt 2 and turn, square to each other, right-handed. The turn is about its own line. What
    hangs or stands gets two level tilts; what sticks out sideways (a trailer behind its hitch) swings left and right first
    – that one goes all the way round – and tilts up and down on it, so it stands in line only when it points straight up."""
    c = unit(own)
    up = np.array((0.0, 0.0, 1.0)) if abs(c[2]) < 0.7 else np.array((1.0, 0.0, 0.0))
    a = unit(up - c * float(c @ up))
    k = int(np.argmax(np.abs(a)))
    a = a if a[k] > 0 else -a
    return np.array((a, np.cross(c, a), c))


def turned(axes, values) -> np.ndarray:
    """(3, 3) how the ball stands with these three angles (the turn first, then tilt 2, then tilt 1)."""
    a, b, c = (rotation(ax, v) for ax, v in zip(axes, values))
    return a @ b @ c


def _near(v: float, to: float) -> float:
    """``v`` plus the whole turns that bring it nearest to ``to``."""
    return v + 2.0 * math.pi * round((to - v) / (2.0 * math.pi))


def angles(axes, R, near=(0.0, 0.0, 0.0)) -> tuple:
    """The three angles that give the orientation ``R``: of the two ways there are (and all whole turns) the one nearest to
    ``near``. With tilt 2 at 90° tilt 1 and the turn are about one line: tilt 1 stays where it is and the turn does it."""
    A = np.asarray(axes, float)
    M = A @ np.asarray(R, float) @ A.T                       # in the ball's own three lines: Rx(a) Ry(b) Rz(c)
    sb = float(np.clip(M[0, 2], -1.0, 1.0))
    cb = math.hypot(M[0, 0], M[0, 1])
    if cb < 1e-6:
        a = float(near[0])
        N = rotation((1.0, 0.0, 0.0), a).T @ M
        b = _near(math.copysign(math.pi / 2.0, sb), near[1])
        return a, b, _near(math.atan2(N[1, 0], N[1, 1]), near[2])
    b = math.atan2(sb, cb)
    a, c = math.atan2(-M[1, 2], M[2, 2]), math.atan2(-M[0, 1], M[0, 0])
    ways = [tuple(_near(v, n) for v, n in zip(w, near))
            for w in ((a, b, c), (a + math.pi, math.pi - b, c + math.pi))]
    return min(ways, key=lambda w: sum((v - n) ** 2 for v, n in zip(w, near)))


# ---------------------------------------------------------------------------------------------------------------------
# universal joint
# ---------------------------------------------------------------------------------------------------------------------

def meet(line_a, line_b) -> tuple:
    """(point halfway between two lines where they pass each other closest, how far apart they are there). Two lines the
    same way: the first one's point nearest to the other's."""
    p, u = np.asarray(line_a[0], float), unit(line_a[1])
    q, v = np.asarray(line_b[0], float), unit(line_b[1])
    w, n = q - p, np.cross(u, v)
    nn = float(n @ n)
    if nn < 1e-10:
        off = w - u * float(w @ u)
        return p + u * float(w @ u), float(np.linalg.norm(off))
    s = float(np.cross(w, v) @ n) / nn
    t = float(np.cross(w, u) @ n) / nn
    a, b = p + u * s, q + v * t
    return (a + b) / 2.0, float(np.linalg.norm(a - b))


class Cross(NamedTuple):
    """A universal joint as drawn: the shafts' directions (both from the first shaft towards the second) and the cross's
    pin that sits in the first shaft's fork (``pin``; the other one is square to it and to the second shaft)."""
    first: np.ndarray
    second: np.ndarray
    pin: np.ndarray

    @property
    def bend(self) -> float:
        return math.acos(float(np.clip(self.first @ self.second, -1.0, 1.0)))

    def _pins(self, t: float) -> tuple:
        p = rotation(self.first, t) @ self.pin
        return p, unit(np.cross(self.second, p))

    def out(self, t: float) -> float:
        """The second shaft's angle for the first one's angle ``t`` (it goes round with it, turn for turn)."""
        _p, q0 = self._pins(0.0)
        _p, q = self._pins(t)
        return _near(angle_about(self.second, q0, q), t)

    def rock(self, t: float) -> float:
        """How far the cross has rocked about its pin in the first fork."""
        _p, q0 = self._pins(0.0)
        _p, q = self._pins(t)
        return angle_about(self.pin, q0, rotation(self.first, -t) @ q)


def cross(first, second, pin) -> Cross:
    """``Cross`` with everything square and unit; ValueError in words when it cannot be one."""
    a, b = unit(first), unit(second)
    b = b if float(a @ b) >= 0 else -b
    if math.acos(float(np.clip(a @ b, -1.0, 1.0))) > MOST_BEND:
        raise ValueError(f"The two shafts stand at {math.degrees(math.acos(float(a @ b))):.0f}° to each other: a universal "
                         f"joint bends less than {math.degrees(MOST_BEND):.0f}°")
    p = np.asarray(pin, float)
    return Cross(a, b, unit(p - a * float(p @ a)))


def pin_of(first, second, cross_axes, first_axes=()) -> np.ndarray | None:
    """Which pin of the cross sits in the first shaft's fork. ``cross_axes``: the directions of the cross's round faces;
    ``first_axes``: those of the first shaft's through the middle (its fork's holes). None: no two pins that fit."""
    a, b = unit(first), unit(second)
    dirs = [unit(d) for d in cross_axes]
    held = [unit(d) for d in first_axes]
    best, best_off = None, math.inf
    for i, p in enumerate(dirs):
        for k, q in enumerate(dirs):
            if i == k or abs(float(p @ q)) > SQUARE or abs(float(p @ a)) > SQUARE or abs(float(q @ b)) > SQUARE:
                continue
            off = abs(float(p @ a)) + abs(float(q @ b)) + abs(float(p @ q))
            if held:                                          # a straight one fits both ways round: the fork's holes say
                off += 1.0 - max(abs(float(p @ h)) for h in held)
            if off < best_off - 1e-9:
                best, best_off = p, off
    return best


def curves(x: Cross) -> tuple:
    """((degrees of the first shaft, degrees of the second)…, (…, degrees the cross rocks)…) over one turn, for "follows by
    a curve" with "repeats each turn"."""
    n = int(round(360.0 / CURVE_STEP))
    at = [360.0 * k / n for k in range(n + 1)]
    out = [(d, math.degrees(x.out(math.radians(d)))) for d in at]
    rock = [(d, math.degrees(x.rock(math.radians(d)))) for d in at]
    out[0], out[-1], rock[0], rock[-1] = (0.0, 0.0), (360.0, 360.0), (0.0, 0.0), (360.0, 0.0)
    return out, rock


# ---------------------------------------------------------------------------------------------------------------------
# screw
# ---------------------------------------------------------------------------------------------------------------------

RIGHT, LEFT = "RIGHT", "LEFT"
NUT_SLIDES, SPINDLE_MOVES, NUT_MOVES = "NUT_SLIDES", "SPINDLE_MOVES", "NUT_MOVES"
# the usual pitch (mm) of a metric thread by its outside diameter up to 5 mm …, of a trapezoidal spindle above that:
# the preferred pitches of ISO 261 and ISO 10208-2 – a first guess, typed over by the user
_USUAL = ((1.0, 0.25), (1.6, 0.35), (2.0, 0.4), (2.5, 0.45), (3.0, 0.5), (4.0, 0.7), (5.0, 0.8), (8.0, 1.5), (9.0, 1.5),
          (10.0, 2.0), (11.0, 2.0), (12.0, 3.0), (14.0, 3.0), (16.0, 4.0), (20.0, 4.0), (22.0, 5.0), (28.0, 5.0), (30.0, 6.0),
          (36.0, 6.0), (38.0, 7.0), (44.0, 7.0), (46.0, 8.0), (52.0, 8.0), (55.0, 9.0), (60.0, 9.0), (65.0, 10.0),
          (80.0, 10.0), (85.0, 12.0), (110.0, 12.0), (120.0, 14.0), (140.0, 14.0), (150.0, 16.0), (170.0, 16.0))


def pitch_for(diameter_mm: float) -> float:
    """The usual pitch (mm) of a spindle of this diameter: that of the nearest size."""
    return min(_USUAL, key=lambda u: (abs(u[0] - diameter_mm), u[0]))[1]


def advance(pitch_mm: float, hand: str, moves: str) -> float:
    """mm along the spindle's line for one turn (right hand rule about that same line) of what turns. What turns AND moves
    screws itself forward; a nut on a turning spindle comes the other way."""
    k = abs(float(pitch_mm)) * (1.0 if hand == RIGHT else -1.0)
    return -k if moves == NUT_SLIDES else k


# ---------------------------------------------------------------------------------------------------------------------
# pin in a slot
# ---------------------------------------------------------------------------------------------------------------------

class Arc(NamedTuple):
    """A round face that may be a slot's end: its line, radius and which way it is open (from the wall to the middle)."""
    point: np.ndarray
    axis: np.ndarray
    radius: float
    open: np.ndarray           # zero length: a whole hole, open nowhere
    index: tuple = ()          # its round faces


class Slot(NamedTuple):
    along: np.ndarray          # unit direction, end to end
    low: float                 # from the pin's place as drawn to the two ends, along it (m)
    high: float
    radius: float
    middle: np.ndarray         # the pin's place, on the slot's middle line


def arc_of(points, point, axis, index=()) -> Arc:
    """An ``Arc`` from a round face's points and its line. A face that goes all the way round is open nowhere."""
    k = unit(axis)
    p = np.asarray(points, float) - np.asarray(point, float)
    q = p - np.outer(p @ k, k)
    r = np.linalg.norm(q, axis=1)
    e = unit(np.cross(k, (1.0, 0.0, 0.0) if abs(k[0]) < 0.9 else (0.0, 1.0, 0.0)))
    f = np.cross(k, e)
    a = np.sort(np.unique(np.round(np.arctan2(q @ f, q @ e), 6)))
    gaps = np.diff(np.append(a, a[0] + 2.0 * math.pi))
    g = int(np.argmax(gaps))
    if gaps[g] < math.radians(100):
        way = np.zeros(3)
    else:
        m = a[g] + gaps[g] / 2.0                              # the middle of the open side
        way = math.cos(m) * e + math.sin(m) * f
    return Arc(np.asarray(point, float), k, float(np.median(r)), way, tuple(index))


def arcs_of(faces) -> list:
    """``Arc``s of a part's round faces [(points, point on the line, axis, radius, index)]. A round end that the CAD file cut
    in pieces is one arc: pieces of one line and one size belong together."""
    groups: list = []
    for pts, point, axis, r, k in faces:
        axis, point = unit(axis), np.asarray(point, float)
        for g in groups:
            if (abs(float(g[2] @ axis)) > SAME_WAY and abs(g[3] - r) < 1e-5 + 1e-3 * r and
                    float(np.linalg.norm(np.cross(point - g[1], g[2]))) < 1e-5 + 1e-3 * r):
                g[0].append(np.asarray(pts, float))
                g[4].append(k)
                break
        else:
            groups.append([[np.asarray(pts, float)], point, axis, r, [k]])
    return [arc_of(np.concatenate(g[0]), g[1], g[2], g[4]) for g in groups]


def find_slot(arcs, pin_point, pin_axis, pin_radius: float, clicked: int = -1, click=None) -> Slot:
    """The straight slot round the pin: two round ends of one size, open towards each other, with the pin on the line between
    them. ``clicked``: the round face that was clicked (one of the ends then); ``click``: where. ValueError in words."""
    k, c = unit(pin_axis), np.asarray(pin_point, float)
    flat = lambda v: np.asarray(v, float) - k * float(np.asarray(v, float) @ k)      # noqa: E731
    found, curved, tilted, off_line = [], False, False, None
    for i, a in enumerate(arcs):
        if abs(float(a.axis @ k)) < SAME_WAY:
            tilted = tilted or clicked in a.index
            continue
        for b in arcs[i + 1:]:
            if clicked >= 0 and clicked not in a.index + b.index:
                continue
            if abs(float(b.axis @ k)) < SAME_WAY or abs(a.radius - b.radius) > 1e-5 + 1e-3 * a.radius:
                continue
            d = flat(b.point - a.point)
            n = float(np.linalg.norm(d))
            if n < 1e-5 or float(np.linalg.norm(a.open)) < 0.5 or float(np.linalg.norm(b.open)) < 0.5:
                continue
            d = d / n
            if float(a.open @ d) < 0 or float(b.open @ d) > 0:
                continue
            if float(a.open @ d) < 0.999 or float(b.open @ d) > -0.999:
                curved = True
                continue
            w = flat(c - a.point)
            t = float(w @ d)
            off = float(np.linalg.norm(w - d * t))
            slack = max(a.radius - pin_radius, 0.0) + 1e-4 + 0.01 * a.radius
            if off > slack or t < -slack or t > n + slack or pin_radius > a.radius * 1.01 + 1e-5:
                off_line = off if off_line is None else min(off_line, off)
                continue
            near = 0.0 if click is None else abs(float(np.linalg.norm(np.cross(flat(np.asarray(click, float) - a.point), d))) - a.radius)
            found.append((near, n, Slot(d, min(-t, 0.0), max(n - t, 0.0), a.radius, c - (w - d * t))))
    if found:
        return min(found, key=lambda f: f[:2])[2]
    if curved:
        raise ValueError("This slot is curved: the pin goes round its middle. Add a rotate joint there instead")
    if tilted:
        raise ValueError("The slot does not run square to the pin: click the slot that this pin sits in")
    if off_line is not None:
        raise ValueError("The pin does not sit in that slot: click the slot it runs in")
    raise ValueError("No slot with two round ends found there: click one of its round ends, or add a slide and a turn by hand")
