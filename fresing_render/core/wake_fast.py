"""A boat that planes (task 0838d): how she lies in the water at a speed, the hollow behind her transom, the rooster tail
where it closes, her spray – as numbers. No Blender. ``core/wake.py`` has the wide water behind any vessel (its narrow V
goes by the same Froude number); this is what only a fast boat has.

    boat = Boat(length=8.4, beam=1.85, draught=0.45, weight=3.2, lcg=3.5, deadrise=20)
    p = running(boat, 20)               # Pose: trim (rad, bow up), rise (m, at her weight), depth (m, the keel at the transom)
    h = hollow(boat, 20)                # Hollow: depth, long, tail … of the water behind her
    z, white, glass = shape(x, y, h)    # m aft of the transom, m to a side -> height (m), white 0 … 1, smooth water 0 … 1

**Where the numbers come from.** ``running``: a planing hull carries her weight on the water under her, and that push must
lie under the weight (Savitsky, Marine Technology 1964: lift and centre of pressure of a prismatic hull). The formulas are
written **from memory** – the paper could not be opened when this was built –, checked only against the usual 3 – 6 degrees
of real boats (``tests/test_wake_fast.py``). She lies as at rest below ``PLANE`` [0], in between the two are blended.
``hollow``: as deep as the keel at the transom; its length and the way it fills (a sine of x^1.5) are those of Savitsky and
Morabito's wake profiles (2010), again from memory; the height of the tail, the ridges beside it and all white are **by eye**.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np

from . import units_text as ut
from .wake import G, KNOT, smoothstep

VERSION = 1
TOP = 45.0                       # kn: the fastest the app sails a vessel
RHO = 1.025                      # t/m³
PLANE = (0.38, 0.75)             # Froude number (length on the water): lies as at rest … planes
FROM = 0.36                      # … below this nothing of this module is there (a ship: 100 m at 22 kn)
DRY = (1.6, 2.8)                 # speed / sqrt(g x transom depth): the water lets go of the transom between these
TRIM = (0.8, 7.0)                # degrees: no boat runs outside this
WET = 4.0                        # the longest wetted length, x beam (the formula's own limit)
# --- the water behind her, x beam or x depth, by eye
CLOSE = 3.0                      # x beam x (Cv / 2)^(2/3): where the hollow has closed
CLOSE_MAX = 6.0
TAIL = {"high": 0.55, "at": 1.10, "front": 0.26, "back": 0.62, "wide": 0.24}      # x depth; x length; x beam
NARROW = 0.55                    # the hollow is this much narrower where it closes
WALL = 0.30                      # its walls: x half beam
RIDGE = {"high": 0.30, "at": 1.14, "out": 0.10, "wide": 0.17, "back": 1.1}        # x depth, x half beam, m per m, x beam
SIDE = (1.15, 0.12, 0.16, 0.75, 0.3, 1.1)       # the white water beside her: x half beam, m per m, x beam, how white, … its
#                                                 width grows with this share of the m per m, goes with the length (exp)
UNDER = (0.55, 0.25)             # x beam ahead of the transom: the hollow begins under her
WIDE = (1.08, 0.20)              # x beam, x how far back it goes: outside this to a side there is nothing
END = 3.0                        # x length: all of it has gone here
TAIL_MAX = 1.6                   # m


@dataclass(frozen=True)
class Boat:
    length: float                # m on the water
    beam: float                  # m of the bottom that carries her (chine to chine)
    draught: float               # m of the hull body at rest (no outboards)
    weight: float                # t
    lcg: float                   # m from the transom to her weight
    deadrise: float              # degrees of the V of the bottom, aft
    stern: float = 0.0           # m from the middle of her waterline to the transom, along her (< 0: behind it)
    side: float = 0.0            # m to port of the same middle: her keel
    hulls: int = 1               # 2: a catamaran (two bottoms; one hollow is drawn)


@dataclass(frozen=True)
class Pose:
    trim: float = 0.0            # rad, bow up
    rise: float = 0.0            # m up, at her weight
    depth: float = 0.0           # m of the keel at the transom under the still water
    planes: float = 0.0          # 0 lies as at rest … 1 planes
    wet: float = 0.0             # m of her bottom in the water, from the transom


@dataclass(frozen=True)
class Hollow:
    depth: float = 0.0           # m at the transom
    long: float = 1.0            # m until it has closed
    tail: float = 0.0            # m, the rooster tail
    beam: float = 1.0            # m
    vee: float = 0.0             # tan(deadrise)
    wet: float = 1.0             # m ahead of the transom: from there on the water runs off beside her


def froude(knots, length):
    return np.abs(knots) * KNOT / math.sqrt(G * max(float(length), 0.1))


def is_fast(knots, length) -> bool:
    return bool(froude(knots, length) > FROM)


def _balance(cv: float, share: float) -> float:
    """The mean wetted length (x beam) at which the water's push lies ``share`` beams ahead of the transom."""
    lo, hi = 0.05, WET
    for _ in range(40):
        lam = 0.5 * (lo + hi)
        if lam * (0.75 - 1.0 / (5.21 * (cv / lam) ** 2 + 2.39)) < share:
            lo = lam
        else:
            hi = lam
    return 0.5 * (lo + hi)


def planing(boat: Boat, knots: float) -> tuple[float, float, float]:
    """(trim in rad, keel depth at the transom in m, mean wetted length in m) of a boat that planes."""
    U, b = max(abs(float(knots)) * KNOT, 0.5), max(boat.beam, 0.2)
    cv = U / math.sqrt(G * b)
    beta = min(max(boat.deadrise, 0.0), 35.0)
    want = boat.weight * G / (0.5 * RHO * U * U * b * b)
    cl = want
    for _ in range(30):                                      # the V costs lift: what a flat plate must carry
        cl = want + 0.0065 * beta * cl ** 0.6
    lam = min(_balance(cv, boat.lcg / b), max(boat.length / b, 0.3))
    deg = (cl / (0.0120 * math.sqrt(lam) + 0.0055 * lam ** 2.5 / (cv * cv))) ** (1.0 / 1.1)
    trim = math.radians(min(max(deg, TRIM[0]), TRIM[1]))
    keel = lam * b + b * math.tan(math.radians(beta)) / (2.0 * math.pi * math.tan(trim))
    return trim, min(keel, boat.length) * math.sin(trim), lam * b


def running(boat: Boat, knots: float) -> Pose:
    """How she lies at ``knots`` (ahead; astern and slow: as at rest)."""
    share = float(smoothstep(*PLANE, froude(max(float(knots), 0.0), boat.length)))
    if share <= 0.0:
        return Pose(depth=boat.draught, wet=0.8 * boat.length)
    slow = PLANE[0] * math.sqrt(G * boat.length) / KNOT       # (the formula is not for a hull that still floats)
    trim, depth, wet = planing(boat, max(float(knots), 1.15 * slow))
    rise = boat.draught - depth + boat.lcg * math.sin(trim)
    return Pose(share * trim, share * rise, boat.draught + share * (depth - boat.draught), share, wet)


def rise_at(boat: Boat, p: Pose, u: float) -> float:
    """The rise at ``u`` metres ahead of the middle of her waterline (the point the app turns her about)."""
    return p.rise + (u - boat.stern - boat.lcg) * math.sin(p.trim)


def hollow(boat: Boat, knots: float) -> Hollow:
    p = running(boat, knots)
    U, b = max(float(knots), 0.0) * KNOT, max(boat.beam, 0.2)
    deep = max(p.depth, 0.02)
    dry = float(smoothstep(*DRY, U / math.sqrt(G * deep))) * float(smoothstep(FROM, PLANE[0] + 0.12,
                                                                              froude(knots, boat.length)))
    cv = U / math.sqrt(G * b)
    long = min(CLOSE * max(cv / 2.0, 0.1) ** (2.0 / 3.0), CLOSE_MAX) * b
    return Hollow(deep * dry, long, min(TAIL["high"] * deep * dry, TAIL_MAX), b, math.tan(math.radians(boat.deadrise)), max(p.wet, 0.6 * b))


def reach(h: Hollow) -> tuple[float, float, float]:
    """(m ahead of the transom, m behind it, m to each side): outside, ``shape`` is nothing."""
    back = END * h.long
    return max(h.wet, UNDER[0] * h.beam), back, h.beam * WIDE[0] + WIDE[1] * back


def shape(x, y, h: Hollow):
    """(height in m, white 0 … 1, smooth 0 … 1: the bare hollow, no foam) of the water ``x`` m behind the transom, ``y`` m to a side.
    (``blender/wake_fast.shape_nodes`` is the same in nodes; ``tests/test_wake_fast_nodes.py`` compares them.)"""
    x, ay = np.asarray(x, float), np.abs(np.asarray(y, float))
    b = h.beam
    s = np.maximum(x, 0.0) / h.long
    s1 = np.minimum(s, 1.0)
    begin = smoothstep(-UNDER[0] * b, -UNDER[1] * b, x)
    beside = smoothstep(-h.wet, -0.35 * h.wet, x)
    end = 1.0 - smoothstep(0.7 * END, END, s)
    fill = np.cos(0.5 * math.pi * s1 ** 1.5)                               # 1 at the transom … 0 closed
    half = 0.5 * b * (1.0 - NARROW * smoothstep(0.0, 1.0, s1))
    wall = 1.0 - smoothstep(half * (1.0 - WALL), half * (1.0 + WALL), ay)
    vee = np.minimum(ay * h.vee * (1.0 - s1), h.depth)                     # it leaves with the V of the bottom
    down = -(h.depth - vee) * fill * wall
    ds = s - TAIL["at"]
    along = np.exp(-(ds / np.where(ds < 0.0, TAIL["front"], TAIL["back"])) ** 2)
    across = np.exp(-(ay / (TAIL["wide"] * b * (1.0 + 0.5 * s))) ** 2)
    up = h.tail * along * across
    away = np.exp(-(((ay - (0.5 * RIDGE["at"] * b + RIDGE["out"] * np.maximum(x, 0.0))) / (RIDGE["wide"] * b)) ** 2))
    ridge = RIDGE["high"] * h.depth * away * np.exp(-s / RIDGE["back"])
    z = ((down + up) * begin + ridge * beside) * end
    on = np.minimum(h.depth / 0.15, 1.0)                                   # (a few centimetres deep: hardly white)
    edge = np.exp(-(((ay - half) / (0.10 * b)) ** 2)) * (0.35 + 0.65 * s1) * np.where(s < 1.0, 1.0, 0.0)
    wash = smoothstep(0.15, 0.8, s) * np.exp(-(ay / (0.30 * b * (1.0 + 0.5 * s))) ** 2) * np.exp(-0.45 * s)
    side = np.exp(-(((ay - (0.5 * SIDE[0] * b + SIDE[1] * np.maximum(x + 0.5 * h.wet, 0.0)))
                     / (SIDE[2] * b + SIDE[4] * SIDE[1] * np.maximum(x + 0.5 * h.wet, 0.0))) ** 2)) * np.exp(-SIDE[5] * s)
    white = np.clip((0.9 * edge + 1.25 * wash) * begin + SIDE[3] * side * beside, 0.0, 1.0) * end * on
    glass = fill * wall * begin * on
    return z, white, glass


def spray(boat: Boat, knots: float) -> tuple[float, float, float]:
    """(how much 0 … 1, m/s aft past the boat, m/s to a side) of the water off her chines. The jet of a planing V leaves
    it as fast as she goes, at twice the angle between her keel and the line where her bottom meets the water
    (Savitsky 1964, from memory: tan = pi / 2 · tan(trim) / tan(deadrise)); air and chines take a third of it."""
    p = running(boat, knots)
    if p.planes <= 0.0:
        return 0.0, 0.0, 0.0
    U = abs(float(knots)) * KNOT
    vee = math.tan(math.radians(max(boat.deadrise, 6.0)))
    a = min(2.0 * math.atan(0.5 * math.pi * math.tan(max(p.trim, 0.01)) / vee), math.radians(60.0))
    return p.planes, 0.8 * U * math.cos(a), min(0.60 * U * math.sin(a), 5.0)


def speeds(top: float, length: float) -> np.ndarray:
    """The knots at which the app keeps a boat's pose and hollow (a line between them)."""
    first = FROM * math.sqrt(G * max(length, 0.1)) / KNOT
    return np.concatenate([[0.0], np.linspace(first, max(TOP, top, first + 1.0), 40)])


def to_dict(boat: Boat) -> dict:
    return {k: round(v, 4) if isinstance(v, float) else v for k, v in asdict(boat).items()}


def from_dict(d: dict) -> Boat:
    return Boat(**{k: d[k] for k in Boat.__dataclass_fields__ if k in d})


def from_grid(xs, ys, bottom, hl: float) -> Boat | None:
    """A boat from soundings: ``bottom`` [i, j] = metres of hull under the still water at ``xs`` [i] (m ahead of the middle
    of her waterline) and ``ys`` [j] (m to port), 0 where there is none. An outboard's leg, a rudder, a propeller below the
    body do not count as body. None: nothing that floats."""
    xs, ys, d = np.asarray(xs, float), np.asarray(ys, float), np.maximum(np.asarray(bottom, float), 0.0)
    if d.size == 0 or not np.any(d > 0.0):
        return None
    dx, dy = float(xs[1] - xs[0]), float(ys[1] - ys[0])
    wide = (d > 0.02).sum(axis=1) * dy
    usual = float(np.percentile(wide[wide > 0.0], 75))
    hull = np.nonzero(wide > 0.5 * usual)[0]                   # (outboards behind her are no hull)
    if len(hull) < 3:
        return None
    first, last = int(hull[0]), int(np.nonzero(wide > 0.0)[0][-1])
    transom, bow = float(xs[first]) - 0.5 * dx, float(xs[last]) + 0.5 * dx
    half = d[first:first + max((last - first) // 2, 1) + 1]     # the after half: what planes
    keel = float(np.median(half.max(axis=1)))
    body = np.minimum(d[first:last + 1], 1.08 * keel)
    water = body.sum() * dx * dy
    lcg = float((body.sum(axis=1) * (xs[first:last + 1] - transom)).sum() / max(body.sum(), 1e-9))
    beam = float(np.median((half > 0.02).sum(axis=1))) * dy
    mean = half.mean(axis=0)
    there = mean > 0.02
    gaps = int(np.count_nonzero(np.diff(there.astype(int)) == 1) + int(there[0]))
    mid = float((mean * ys).sum() / max(mean.sum(), 1e-9))
    each = beam / max(gaps, 1)
    if gaps > 1:
        dead = 15.0
    else:                                                      # a V: how much shallower it is towards the chine
        t = np.abs(ys - mid)
        inner = there & (t > 0.10 * each) & (t < 0.42 * each)
        slope = np.polyfit(t[inner], mean[inner], 1)[0] if np.count_nonzero(inner) >= 2 else 0.0
        dead = math.degrees(math.atan(max(-float(slope), 0.0)))
    return Boat(length=bow - transom, beam=beam, draught=keel, weight=float(water * RHO), lcg=lcg,
                deadrise=min(max(dead, 0.0), 30.0), stern=transom, side=mid, hulls=min(max(gaps, 1), 2))


def guess(hl: float, hb: float, draught: float) -> Boat:
    """A boat of a usual shape for her waterline's box: when her bottom cannot be read."""
    L, b, t = 2.0 * hl, 1.7 * hb, max(min(draught, 0.5 * hb), 0.1)
    return Boat(length=L, beam=b, draught=t, weight=0.42 * L * b * t * RHO, lcg=0.40 * L, deadrise=16.0, stern=-hl)


def usual_top(boat: Boat) -> tuple[float, str]:
    """(kn, name) the nearest of the app's kinds of vessel reaches; a small hull with a V under her stern is one of the two
    that plane."""
    from . import vessel_kinds as VK
    if boat.length < 40.0 and (boat.deadrise >= 8.0 or boat.hulls == 2):
        keys = sorted(("RIB", "CTV"), key=lambda k: abs(math.log(boat.length / VK.BY_KEY[k].lwl)))
    else:
        keys = VK.nearest(boat.length, boat.beam, boat.draught, boat.hulls)
    k = VK.BY_KEY[keys[0]]
    return float(k.top), k.name


def words(boat: Boat, knots: float) -> list[str]:
    """What the panel says about a fast boat at ``knots`` (nothing for a slow one)."""
    out = []
    top, name = usual_top(boat)
    if knots > top + 0.5:
        out.append(f"Faster than a hull like this usually goes ({name}: up to {ut.like(top * KNOT, 'sea_speed', 0)}). It "
                   "sails at this speed all the same")
    if not is_fast(knots, boat.length):
        return out
    p, h = running(boat, knots), hollow(boat, knots)
    if p.planes > 0.05:
        out.append(f"She planes: bow up {ut.deg(math.degrees(p.trim), 1)}, {ut.m(p.rise, 2)} higher at her weight")
    if h.depth > 0.05:
        out.append(f"A hollow of {ut.m(h.depth, 1)} behind the transom, closed after {ut.m(h.long, 0)}")
    return out
