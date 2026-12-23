"""How fast the real machine is (task 0856e, study 0601 part e): the seconds a move needs, and the motion "Machine".

No Blender here. A joint may carry the speed the real machine moves it at (°/s or m/min; 4 Motion > Joints > Real speed);
0 = not known, and then nothing here says anything about it.

**A move is never faster than the machine:** ``needed`` gives the seconds after which its fastest moment is just the real
speed. All joints of a step start and stop together (as they always did), so the slowest one sets the time and the others
arrive with it. With D the way of a joint and v its speed:

    Constant speed      D / v
    Smooth, Slow start, Slow stop      D / v · π / 2         (a sine: its fastest moment is π / 2 x its mean)
    Machine, ramps of 15 %             D / v / 0.85
    Machine, ramps of r seconds        D / v + r              (a boom, 0.5 rad at 20 °/s: 1.43 s + its ramp)
                                       2 · √(D · r / v)       when the way is too short to get up to speed (D / v < r)

A way that is no straight line of the step's own motion (the arm of a cylinder, the joints of a lead motion or a scissor
lift) comes as its values at even shares of the motion; the steepest piece counts.

**"Machine"** = a real drive: the speed rises evenly, stays, falls evenly. ``machine(p, ramp)`` is the share of the way
at share p of the time; ``ramp`` is one ramp's share of the time (15 % unless the user types seconds; at most half). Its
three pieces are a parabola, a line and a parabola – exactly what ``bezier`` gives Blender's keys.

**Usual values** (``USUAL``): a start for a machine whose data sheet is not at hand, rounded from public data sheets
(looked up 23 Dec 2026: truck and all-terrain cranes 50 … 90 s for the whole boom way = 1 … 2 °/s and up to 2 rpm
slewing without a load; 5-axis machining centres 20 … 60 m/min and 120 … 300 °/s; sectional and sliding doors
0.2 … 0.5 m/s). Boom, slew and hoist are the speeds the lifting plan proposes its steps with (``lifting_path.SPEEDS``).
"""

from __future__ import annotations

import math

RAMP = 0.15                         # one ramp of "Machine", as a share of the move
HALF = 0.5
PIECES = 64                         # a way that is no straight line: read at so many even shares

# (id, words, "ROTATE" / "SLIDE", speed in °/s or m/min, what it is)
USUAL = (
    ("boom", "Boom", "ROTATE", 2.0, "A crane's boom going up or down"),
    ("slew", "Slew", "ROTATE", 4.0, "A crane turning with a load (without one it may turn faster)"),
    ("axis_turn", "Rotary axis", "ROTATE", 150.0, "The rotary table of a CNC machine at rapid"),
    ("door_turn", "Hinged door", "ROTATE", 30.0, "A door or guard on hinges, opened by hand or by a drive"),
    ("hoist", "Hoist", "SLIDE", 18.0, "A crane's hook with a load"),
    ("axis", "Axis", "SLIDE", 30.0, "A machine tool's linear axis at rapid"),
    ("door", "Sliding door", "SLIDE", 12.0, "An overhead door or a machine's sliding door"),
)


def clamp_ramp(ramp: float) -> float:
    return min(max(float(ramp), 0.0), HALF)


def ramp_share(seconds_ramp: float, seconds: float) -> float:
    """One ramp as a share of a move of ``seconds``: 15 % while no seconds are typed (0), never more than half."""
    if seconds_ramp <= 0.0:
        return RAMP
    return clamp_ramp(seconds_ramp / seconds) if seconds > 0.0 else HALF


def machine(p: float, ramp: float = RAMP) -> float:
    """The share of the way at share ``p`` of the time: ramp up, steady speed, ramp down. 0 and 1 exactly at the ends."""
    r = clamp_ramp(ramp)
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    if r <= 0.0:
        return p
    v = 1.0 / (1.0 - r)
    if p < r:
        return v * p * p / (2.0 * r)
    if p > 1.0 - r:
        return 1.0 - v * (1.0 - p) * (1.0 - p) / (2.0 * r)
    return v * (p - r / 2.0)


def bezier(x0: float, y0: float, x1: float, y1: float, ramp: float = RAMP) -> list:
    """"Machine" from (x0, y0) to (x1, y1) as the points of a curve: [(x, y, (left handle), (right handle), straight on?)].
    A parabola is a cubic curve whose handles lie at thirds, so the ramps are exact; the piece between them is a line."""
    r, dx, dy = clamp_ramp(ramp), x1 - x0, y1 - y0
    if r <= 0.0:
        return [(x0, y0, (x0, y0), (x0, y0), True), (x1, y1, (x1, y1), (x1, y1), True)]
    a, up = r * dx, dy * r / (2.0 * (1.0 - r))                   # (one ramp: its time and its way)
    xa, ya, xz, yz = x0 + a, y0 + up, x1 - a, y1 - up
    first = (x0, y0, (x0, y0), (x0 + a / 3.0, y0), False)
    last = (x1, y1, (x1 - a / 3.0, y1), (x1, y1), True)
    slope = 2.0 * up / 3.0                                        # (the way of a third of the ramp at full speed)
    if r >= HALF:                                                 # (no steady piece: the two ramps meet)
        return [first, (xa, ya, (xa - a / 3.0, ya - slope), (xa + a / 3.0, ya + slope), False), last]
    return [first, (xa, ya, (xa - a / 3.0, ya - slope), (xa, ya), True),
            (xz, yz, (xz, yz), (xz + a / 3.0, yz + slope), False), last]


def _rate(easing: str, u: float, r: float) -> float:
    """How fast the motion is where it has done share ``u`` of its way (1 = its mean speed)."""
    u = min(max(u, 0.0), 1.0)
    if easing == "LINEAR":
        return 1.0
    if easing == "EASE_IN":
        return math.pi / 2.0 * math.sqrt(max(0.0, 1.0 - (1.0 - u) ** 2))
    if easing == "EASE_OUT":
        return math.pi / 2.0 * math.sqrt(max(0.0, 1.0 - u * u))
    if easing == "MACHINE":
        v = 1.0 / (1.0 - r)
        return v if r <= 0.0 else min(v, math.sqrt(2.0 * min(u, 1.0 - u) * v / r))
    return math.pi * math.sqrt(u * (1.0 - u))


def _fastest(easing: str, a: float, z: float, r: float) -> float:
    """The motion's fastest moment while it does shares ``a`` … ``z`` of its way."""
    at = z if easing == "EASE_IN" else a if easing == "EASE_OUT" else min(max(0.5, a), z)
    return _rate(easing, at, r)


def _for_ramp(values, speed: float, easing: str, r: float) -> float:
    n = len(values) - 1
    return max((abs(values[i + 1] - values[i]) * n * _fastest(easing, i / n, (i + 1) / n, r) for i in range(n)),
               default=0.0) / speed


def seconds(values, speed: float, easing: str = "SMOOTH", ramp: float = 0.0) -> float:
    """The seconds one joint needs: ``values`` along its way (two: a straight line; more: at even shares of the motion),
    ``speed`` in the same unit per second, ``ramp`` = "Machine"'s ramp in seconds (0: 15 % of the move)."""
    if speed <= 0.0 or len(values) < 2:
        return 0.0
    if easing != "MACHINE" or ramp <= 0.0:
        return _for_ramp(values, speed, easing, RAMP)
    most = _for_ramp(values, speed, easing, HALF)
    if most <= 0.0:
        return 0.0
    if most <= 2.0 * ramp:                                        # it brakes before it is up to speed
        return math.sqrt(most * 2.0 * ramp)
    lo, hi = 2.0 * ramp, most
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if mid < _for_ramp(values, speed, easing, ramp / mid):
            lo = mid
        else:
            hi = mid
    return hi


def needed(ways, easing: str = "SMOOTH", ramp: float = 0.0) -> tuple[float, str]:
    """(seconds, which joint) for a step: ``ways`` = [(name, values, speed)]; a speed of 0 is not known and does not
    count. The slowest sets the time. (0.0, "") when nothing with a known speed moves."""
    best, who = 0.0, ""
    for name, values, speed in ways:
        t = seconds(values, speed, easing, ramp)
        if t > best * (1.0 + 1e-9) and t > 1e-9:
            best, who = t, name
    return best, who
