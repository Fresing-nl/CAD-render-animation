"""Cables lifted from a rack over the quadrants of a machine, one after another, by a crane (task 0870d): what lies between the
film of one lifted cable (``cable_lift.Film``), the cables of a machine (``land_lay`` / ``ground_cable``) and a crane
(``lifting_reach.Rig``). NumPy only, no Blender; metres, world axes, z up, angles of a rig in its own units.

* ``start`` – how a cable lies before it is lifted: from its lane on the ground ahead of the machine in a soft S beside it, up onto
  the rack, along it and down behind it – as long as the piece that will lie over the quadrant, so both have the same metres.
* ``plan`` – the crane's joints and its hook at every picture for up to eight cables: to the cable, take it, up, over, lay it in,
  let go, away to the next; at the end back to where it stood.
* ``film`` – the cable lifted by that hook. ``legs`` – where the slings or the grip are at every picture.
* ``splice`` – the lifted pictures put into the numbers the cable is drawn from (``ground_cable.Pack``); from the picture the cable is
  let go on, its own numbers show: the machine's cable takes over in the same picture.

It looks right; it is no calculation of forces."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import cable_lift as CL
from . import ground_cable as G
from . import units_text as ut
from .flex_avoid import Body

MOST = 8                                # cables in one step
SLEW = 26.0                             # degrees a second: no crane turns faster than this with the times the app proposes
CALM = 0.06                             # s: a loose end that jumps off an edge does it softly
BESIDE = 0.5                            # m: so far along the cable it gives way where it is pushed out of something
BRIEF = 0.2                             # s: a loose end that drops off a rack may kink for a picture or two; nobody sees it
LOOSE = 2.0                             # … this many times as softly towards its very end
HANGS = 0.9                             # a loose end behind the last sling hangs at most this share of its length below it
CLEAR = 1.0                             # m: a loose end swings freely this far off everything, and less the nearer it comes
MOST_SWAY = 0.4                         # m: … and never farther than this
SWAY = 1.2                              # a hanging cable's own swing: this x the root of g / its length (radians a second)
DAMPED = 0.22                           # … and how fast it dies down (1: no swing at all)
PLANK = 0.2                             # m to both sides of a cable's middle: its loose end slides over the rack's supports, never down between them
DROPS = 0.3                             # m: what is farther below that than this is not on the rack
CHAMFER = 2.0                           # how much a rack's upright side leads up (2: as a slope of about 60 degrees)
LANE = 10.0                             # m of its lane on the ground before the S that are worked out with it
STEP = 0.1                              # m between the points of a start line
SPREAD = 1.2                            # m: two slings hold this far to both sides of the middle
LEAD = 10                               # pictures of a cable's film before it is taken
TAIL = 1.2                              # s of its film after it is let go: then the machine's own cable shows
SLIDES = 0.6                            # of the lane: over this share it comes from its lane to where it is pulled
NEAR = 0.08                             # m allowed between the two lines at the hand-over
SETTLE = 20                             # pictures in which it settles there onto the machine's own cable
TAKE, LET_GO = 0.8, 0.6                 # s the hook stands still to take a cable, and to let it go
ROOM, WIDER = 1.12, 1.3                 # the start line and the film are bent this much wider than the cable's limit
TIGHT = 0.95                            # a bend in the air under this share of the limit is said
EMPTY, LOADED = 2.0, 1.3                # m/s: how fast the hook goes on the way when no time is set, empty and with a cable
QUICK = 3.0                             # s: a lift shorter than this lays a cable badly
RISE = 0.8                              # m: over this height the slings swing between hanging and holding
SWING = 2.6                             # s: … and never quicker than this: they fall, they do not snap
HANG = math.radians(3.0)                # two empty slings hang this far apart
SMALL = 0.25                            # m: a hook this far beside its place is said


class LiftError(ValueError):
    """A sentence for the user."""


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6.0 * x - 15.0) + 10.0)


def at(points, s, m):
    """The places on a line (n, 3) with the metres ``s`` at the metre(s) ``m``."""
    return np.stack([np.interp(m, s, points[:, k]) for k in range(3)], axis=-1)


def _unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-12)


def _unit_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)


def _spread(raw, wide: float):
    """The pictures ``raw`` (F, …), every one mixed with its neighbours over about ``wide`` pictures."""
    n = max(int(math.ceil(2.5 * wide)), 1)
    w = np.exp(-0.5 * (np.arange(-n, n + 1) / max(wide, 1e-6)) ** 2)
    padded = np.concatenate([np.repeat(raw[:1], n, axis=0), raw, np.repeat(raw[-1:], n, axis=0)])
    return sum(x * padded[i:i + len(raw)] for i, x in enumerate(w / w.sum()))


# ------------------------------------------------------------------------------------------------- the ground, read once

class Grid:
    """Heights read once on a grid round some points and asked as often as one likes (between its nodes: straight)."""

    def __init__(self, height, points, room: float = 4.0, cell: float = 0.25):
        p = np.concatenate([np.asarray(q, float).reshape(-1, np.shape(q)[-1])[:, :2] for q in points])
        lo, hi = p.min(axis=0) - room, p.max(axis=0) + room
        self.lo, self.cell = lo, max(cell, float((hi - lo).max()) / 600.0)
        self.n = np.maximum(np.ceil((hi - lo) / self.cell).astype(int), 1) + 1
        x, y = np.meshgrid(lo[0] + self.cell * np.arange(self.n[0]), lo[1] + self.cell * np.arange(self.n[1]), indexing="ij")
        self.z = np.asarray(height(x, y), float).reshape(x.shape)
        good = np.isfinite(self.z)
        self.z = np.where(good, self.z, float(np.median(self.z[good])) if good.any() else 0.0)
        self.flat = float(np.ptp(self.z)) < 1e-4

    def __call__(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        if self.flat:
            return np.full(np.broadcast(x, y).shape, float(self.z[0, 0]))
        u = np.clip((x - self.lo[0]) / self.cell, 0.0, self.n[0] - 1.000001)
        v = np.clip((y - self.lo[1]) / self.cell, 0.0, self.n[1] - 1.000001)
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        z = self.z
        return (z[i, j] * (1 - a) + z[i + 1, j] * a) * (1 - b) + (z[i, j + 1] * (1 - a) + z[i + 1, j + 1] * a) * b

    def body(self):
        return CL.Ground(float(self.z[0, 0])) if self.flat else CL.Ground(self)


class Thicker(Body):
    """A body with a skin of ``by`` metres: what lies on it clears the thing itself by that much."""

    def __init__(self, body, by: float):
        self.body, self.by = body, float(by)
        self.lo, self.hi = np.asarray(body.lo, float) - by, np.asarray(body.hi, float) + by

    def distance(self, pts):
        d, n = self.body.distance(pts)
        return d - self.by, n

    def exit(self, pts, dirs):
        return self.body.exit(pts, dirs) + self.by


class Chamfered(Body):
    """A body whose upright sides lead a cable up and over: the loose end of a cable that is pulled off a rack slides over its edges
    and posts, as it does over their round corners, and never hooks behind one."""

    def __init__(self, body, matrix):
        self.body, self.up = body, np.asarray(matrix, float)[2, :3]              # (the world's up in the body's own directions)
        self.lo, self.hi = body.lo, body.hi

    def distance(self, pts):
        d, n = self.body.distance(pts)
        z = n @ self.up
        side = np.flatnonzero((z > -0.3) & (z < 0.7))
        if len(side):
            m = n[side] + CHAMFER * self.up
            n = np.array(n)
            n[side] = m / np.sqrt((m * m).sum(axis=1))[:, None]
        return d, n

    def exit(self, pts, dirs):
        return self.body.exit(pts, dirs)


class Plank(Body):
    """What a cable's loose end slides on as it is pulled off its rack: under the ``line`` it lay on, from the first support to its very
    end, ``wide`` to both sides. Without it the end drops off a support and comes up from below against the next one."""

    def __init__(self, line, radius: float, wide: float = PLANK):
        p = np.asarray(line, float).reshape(-1, 3)
        way = (p[-1] - p[0])[:2]
        self.long = float(np.linalg.norm(way))
        self.way, self.at, self.wide = way / max(self.long, 1e-9), p[0, :2].copy(), float(wide)
        m = (p[:, :2] - self.at) @ self.way
        k = np.argsort(m, kind="stable")
        self.m, self.z, self.side = m[k], p[k, 2] - radius, ((p[:, :2] - self.at) @ self._left())[k]
        self.lo = np.array([*(p[:, :2].min(axis=0) - wide), float(self.z.min()) - DROPS])
        self.hi = np.array([*(p[:, :2].max(axis=0) + wide), float(self.z.max())])

    def _left(self):
        return np.array([-self.way[1], self.way[0]])

    def distance(self, pts):
        p = np.asarray(pts, float)
        q = p[:, :2] - self.at
        m, side = q @ self.way, q @ self._left()
        d = p[:, 2] - np.interp(m, self.m, self.z)
        on = (m >= 0.0) & (m <= self.long) & (np.abs(side - np.interp(m, self.m, self.side)) <= self.wide) & (d > -DROPS)
        n = np.zeros_like(p)
        n[:, 2] = 1.0
        return np.where(on, d, np.inf), n


# ------------------------------------------------------------------------------------------------- how it lies at the start

@dataclass
class Start:
    line: np.ndarray                    # (n, 3) how it lies before it is lifted
    over: np.ndarray                    # (m, 3) where that piece lies at the end
    first: float                        # the cable's own metre at which the piece begins
    hold: float                         # the piece's metre that comes to lie on top of the quadrant
    rack: tuple                         # (from, to): its metres that lie on the rack
    lane: float = 0.0                   # its first metres lie in its lane at the start and at the end
    drawn: float = math.inf             # up to this metre its bends are its own; after it only its weight bends it


def _hermite(p0, t0, p1, t1, n: int):
    t = np.linspace(0.0, 1.0, n)[:, None]
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * t0 + (3 * t ** 2 - 2 * t ** 3) * p1
            + (t ** 3 - t ** 2) * t1)


def sag(x, high: float, long_: float, soft: float):
    """How far a cable hangs down at ``x`` metres past its last support, there still level: by its weight and its bending stiffness
    alone (``soft`` = stiffness / weight of a metre, m³; a beam). ``high``: how far the ground is below it; ``long_``: how much
    sticks out (inf: it goes on over the ground)."""
    x, high = np.asarray(x, float), max(float(high), 0.0)
    down = touch(high, soft)                                # from here on it would lie on the ground
    L = min(float(long_), down)
    if L < 1e-6:
        return np.full(x.shape, high)
    push = 3.0 * max(L ** 4 / 8.0 - high * soft, 0.0) / L ** 3                    # its end stands on the ground
    x_ = np.clip(x, 0.0, L)
    got = x_ * x_ * ((x_ * x_ - 4.0 * L * x_ + 6.0 * L * L) / 24.0 - push * (3.0 * L - x_) / 6.0) / soft
    return np.minimum(np.where(x > L, high, got) if long_ >= down else got, high)


def touch(high: float, soft: float) -> float:
    """Metres past its last support at which a cable comes to lie on the ground ``high`` metres below."""
    return (72.0 * max(float(high), 0.0) * soft) ** 0.25


def top_metre(path, s, centre, radius: float) -> float:
    """The metre of the path that lies on top of a wheel (its ``radius`` to the cable's middle)."""
    p = np.asarray(centre, float) + (0.0, 0.0, float(radius))
    k = int(np.argmin(((np.asarray(path) - p) ** 2).sum(axis=1)))
    return float(s[k])


def start(path, s, end: float, hold: float, rack, radius: float, bend: float, ground, name: str = "The cable",
          soft: float = 0.0, stout: float = 0.0) -> Start:
    """How the cable lies before it is lifted. ``path`` (n, 3) and its metres ``s``: how it will lie, from its end before the
    machine to its other end; ``end``: up to this metre it is lifted; ``hold``: the metre on top of the quadrant; ``rack`` (k, 3): its
    middle line on the rack from its first to its last support, either way round: past them it hangs by its weight. ``soft``: the S on the ground is at least this wide (the widest bend of all the
    cables, so that they lie beside each other in it), and begins where a cable of the radius ``stout`` (the thickest of them) comes to
    lie on the ground. Raises ``LiftError``."""
    path, s = np.asarray(path, float), np.asarray(s, float)
    rack = np.asarray(rack, float).reshape(-1, 3)
    if len(rack) < 2 or float(np.linalg.norm(rack[-1] - rack[0])) < 0.2:
        raise LiftError(f"{name} needs at least 0.2 m on the rack.")
    R = ROOM * max(float(bend), float(soft))
    off = path[:, 2] - ground(path[:, 0], path[:, 1]) - radius
    up = np.flatnonzero(off > 0.02)
    leave = float(s[max(int(up[0]) - 1, 0)]) if len(up) else float(end)     # it comes off the ground here
    ahead = _unit((at(path, s, min(leave, s[-1])) - at(path, s, max(leave - 3.0, s[0]))) * (1.0, 1.0, 0.0))
    along = _unit((rack[-1] - rack[0]) * (1.0, 1.0, 0.0))
    if float(along @ ahead) < 0.0:                                          # front first: the end nearest its lane ahead
        rack, along = rack[::-1], -along
    if float(along @ ahead) < 0.5:
        raise LiftError(f"{name} lies across the machine's way on the rack: turn the rack along the machine.")
    t0, t1 = (_unit((b - a) * (1.0, 1.0, 0.0)) for a, b in ((rack[0], rack[1]), (rack[-2], rack[-1])))

    own = (40.0 * radius) ** 3                              # (its stiffness, as ``cable_lift.Film`` takes it)

    def leaves(p, way):
        """(metres to where it lies on the ground, how high it is over that, its stiffness) past a support in the direction ``way``."""
        n = 2.0
        for _ in range(6):
            q = p + n * way
            h = max(float(p[2] - ground(q[0], q[1]) - radius), 0.0)
            stiff = max(own, 2.0 * h * R * R)               # (no sharper than it may bend where it leaves the support)
            n = touch(h, stiff)
        return max(n, 4.0 * STEP), h, stiff
    (n0, h0, b0), (_n1, h1, b1) = leaves(rack[0], -t0), leaves(rack[-1], t1)
    run = max(n0, touch(h0, (40.0 * float(stout)) ** 3))
    q0 = rack[0] - run * t0
    side = float(np.linalg.norm(np.cross(ahead, (at(path, s, leave) - q0) * (1.0, 1.0, 0.0))))
    got = None
    for wide in (2.0 * R, 1.4 * R, R):                      # (a wide soft S where there is cable enough)
        got = _wide(path, s, leave, q0, t0, ahead, side, wide)
        if got is not None:
            break
    if got is None:
        raise LiftError(f"{name} is too short before the machine to come from the rack: give it more metres lying ahead, or put the "
                        "rack further back.")
    first, xy = got
    out = np.concatenate([xy, (q0 + np.linspace(0.0, 1.0, max(int(run / STEP), 4))[1:, None] * run * t0)[:, :2]])
    k0 = len(out) - 1
    out = np.concatenate([out, rack[1:, :2]])
    k1 = len(out) - 1
    far = max(float(end) - first, 1.0) + 5.0
    out = np.concatenate([out, rack[-1, :2] + np.arange(STEP, far, STEP)[:, None] * t1[:2]])
    flat = CL.metres(np.c_[out, np.zeros(len(out))])
    z = ground(out[:, 0], out[:, 1]) + radius
    m0, m1 = flat[k0], flat[k1]
    lies = float(end) - first - m1                          # what sticks out behind the rack
    z = np.where(flat < m0 - n0, z, np.maximum(z, np.where(
        flat < m0, rack[0, 2] - sag(m0 - flat, h0, math.inf, b0), np.where(
            flat > m1, rack[-1, 2] - sag(flat - m1, h1, max(lies, 0.0), b1),
            np.interp(flat, flat[k0:k1 + 1], rack[:, 2])))))
    line = np.c_[out, z]
    lane = min(LANE, max(first - float(s[0]), 0.0))         # (a piece of its lane goes along: pulled, it slides there)
    if lane > STEP:
        first -= lane
        line = np.concatenate([at(path, s, first + np.arange(0.0, lane - 0.5 * STEP, STEP)), line])
        k0, k1 = (k + len(line) - len(out) for k in (k0, k1))
    m = CL.metres(line)
    long_ = float(end) - first
    want = np.append(np.arange(0.0, long_ - 0.5 * STEP, STEP), long_)
    sw = np.append(np.arange(first, end - 0.025, 0.05), end)
    return Start(at(line, m, want), at(path, s, sw), first, float(hold) - first, (float(m[k0]), float(m[k1])), lane,
                 float(np.interp(m0 - n0, flat, m[-len(flat):])))


def _wide(path, s, leave: float, q0, t0, ahead, side: float, R: float):
    """``_join`` with as much room as an S needs that is nowhere tighter than R; None: the lane is too short for it."""
    room = max(2.6 * math.sqrt(max(side, 0.0) * R), 2.0)
    got = None
    for _ in range(24):
        got = _join(path, s, leave, q0, t0, ahead, room)
        if got is None or float(np.min(CL.bend_radii(np.c_[got[1], np.zeros(len(got[1]))]))) >= R:
            break
        room *= 1.15
    return got


def _join(path, s, leave: float, q0, t0, ahead, room: float):
    """(the metre it leaves its lane at, the S from there to q0 (n, 2)) with ``room`` metres for the S; None: no lane there."""
    back = np.arange(max(leave - 0.5, s[0]), s[0] - 1e-9, -0.1)
    if not len(back):
        return None
    p = at(path, s, back)
    ok = np.flatnonzero((q0 - p) @ ahead >= room)
    if not len(ok):
        return None
    m = float(back[ok[0]])
    a = at(path, s, m)
    way = _unit((at(path, s, m + 0.3) - at(path, s, max(m - 0.3, s[0]))) * (1.0, 1.0, 0.0))
    size = float(np.linalg.norm((q0 - a)[:2]))
    return m, _hermite(a[:2], way[:2] * size, q0[:2], t0[:2] * size, max(int(size / STEP), 12))


def cross(a, b, ra: float, rb: float) -> bool:
    """Do two cables' lines lie through each other?"""
    return float(CL.Rope(b, rb).distance(a)[0].min()) < 0.5 * ra


def crossings(starts: list, radii: list, names: list) -> list:
    """Sentences: cables that lie through each other before they are lifted, or once the earlier one is laid."""
    out = []
    for i in range(len(starts)):
        for j in range(i + 1, len(starts)):
            if cross(starts[i].line, starts[j].line, radii[i], radii[j]) or cross(starts[i].over, starts[j].line, radii[i], radii[j]):
                out.append(f"{names[i]} and {names[j]} cross on the ground before the rack: the cable for the farthest quadrant "
                           "lies nearest to the machine on the rack, and is lifted first")
    return out


# ------------------------------------------------------------------------------------------------- the crane

@dataclass
class Turn:
    """One cable's turn. ``pick`` / ``lay``: where its middle is held on the rack and on the quadrant; ``off0`` / ``off1`` (h, 3): the
    places held, from there; ``top``: how high the held middle goes (m, world)."""
    pick: np.ndarray
    lay: np.ndarray
    off0: np.ndarray
    off1: np.ndarray
    top: float
    fetch: float = 0.0                  # s to the cable (0: as long as the way needs)
    lift: float = 0.0                   # s up, over and down (0: the same)
    name: str = "The cable"
    first: float = 0.0                  # m it goes straight up first: its loose end hangs so far down, and leaves the rack before it goes over


@dataclass
class Plan:
    values: dict                        # joint name -> (N,) in the rig's units; only those that move
    hook: np.ndarray                    # (N, 3) the hook, world
    mid: np.ndarray                     # (N, 3) where the held middle is, or would be
    share: np.ndarray                   # (N,) how far over it is within its move (0 … 1)
    turn: np.ndarray                    # (N,) the cable it goes to or carries; the last one also on the way home
    take: list = field(default_factory=list)
    let_go: list = field(default_factory=list)
    seconds: list = field(default_factory=list)             # per cable (fetch, lift) as they were taken
    notes: list = field(default_factory=list)

    @property
    def pictures(self) -> int:
        return len(self.hook)


def turn_of(path_start: Start, two: bool, clear: float, name: str = "The cable", fetch: float = 0.0, lift: float = 0.0,
            spread: float = SPREAD) -> Turn:
    """The turn of a cable from how it lies at the start and at the end; ``clear``: metres over the quadrant's top."""
    st = path_start
    a, b = CL.metres(st.line), CL.metres(st.over)
    m = np.array([st.hold - spread, st.hold + spread]) if two else np.array([st.hold])
    if m[0] < 0.2 or m[-1] > a[-1] - 0.2:
        raise LiftError(f"{name} is held too near its end: pick one sling, or a quadrant further from the guide.")
    p, q = at(st.line, a, m), at(st.over, b, m)
    pick, lay = p.mean(axis=0), q.mean(axis=0)
    return Turn(pick, lay, p - pick, q - lay, float(st.over[:, 2].max()) + float(clear), fetch, lift, name,
                HANGS * float(a[-1] - m[-1]))


def drop(off, leg: float) -> np.ndarray:
    """How far the held middle hangs under the hook for legs of one length to the places ``off`` (…, h, 3) round it."""
    off = np.asarray(off, float)
    rho2, z = (off[..., :2] ** 2).sum(axis=-1), off[..., 2]
    if float(np.sqrt(rho2.max())) > 0.9 * leg:
        raise LiftError(f"Slings of {ut.dist(leg)} are too short to hold the cable in two places: make them longer.")
    h = np.sqrt(leg * leg - rho2.max(axis=-1))
    for _ in range(30):
        long_ = np.sqrt(rho2 + (h[..., None] + z) ** 2)
        h = h - (long_.mean(axis=-1) - leg) / np.maximum(((h[..., None] + z) / long_).mean(axis=-1), 0.2)
    return h


def _go(a, b, top: float, wide: float, n: int, first: float = 0.0):
    """(share over, height) of a move from the height a to b over ``wide`` metres in n pictures."""
    w = CL.way((0.0, 0.0, a), (max(wide, 1e-6), 0.0, b), top, n, first)
    return w[:, 0] / max(wide, 1e-6), w[:, 2]


def home_time(first: float, last: float) -> float:
    """The hook's way home is as long as its way to the first cable: from beside the machine to where the crane stood (0: worked out)."""
    return max(first, last, TAIL + 0.1) if min(first, last) > 0.0 else 0.0


def plan(rig, place, now: dict, turns: list, fps: float, leg: float, solve, home: bool = True) -> Plan:
    """The crane's film. ``rig``: ``lifting_reach.Rig``; ``place`` (4, 4): its model (mm) in the world (m), upright; ``now``: its
    joints' values at the start; ``leg``: the slings' length from the hook to the cable; ``solve(world point, values)`` ->
    ``lifting_reach.Answer``. Raises ``LiftError`` when it cannot get to a cable or a quadrant."""
    place = np.asarray(place, float)
    size = float(np.linalg.norm(place[:3, 2]))
    up_w = place[:3, :3] @ rig.up / max(float(np.linalg.norm(place[:3, :3] @ rig.up)), 1e-12)
    if float(up_w[2]) < 0.9999:
        raise LiftError("The crane stands at an angle: put it upright first.")
    hoist = rig.role["hoist"]
    lo, hi = rig.limits(hoist)
    now = dict(now)
    hook_at = lambda v: place[:3, :3] @ (rig.hook(v) / 1000.0) + place[:3, 3]            # noqa: E731
    base = float(place[:3, 3] @ up_w)

    def hoist_for(v, z):
        """The hoist that hangs the hook at the world height z with the other joints as given (not kept in its limits)."""
        v0 = dict(v, **{hoist: 0.0})
        dz = -float(rig.hook_dir(v0) @ rig.up)
        return (float(rig.hook(v0) @ rig.up) - (z - base) * 1000.0 / size) / max(dz, 0.5)

    def pose(p, high, v, what):
        """The joints that hang the hook over the world point p, from its height up to ``high``."""
        a = solve(p, v)
        if a.ok and hoist_for(dict(v, **a.values), high) >= lo - 1e-6:
            return dict(v, **a.values)
        b = solve(np.array([p[0], p[1], high]), v)
        if not b.ok:
            raise LiftError(f"The crane does not get to {what}: {a.reason or b.reason}")
        got = dict(v, **b.values)
        need = hoist_for(got, float(p[2]))
        if need > hi + 1e-6:
            raise LiftError(f"The crane does not get to {what}: its hook does not come down far enough.")
        got[hoist] = need
        return got

    rows, hooks, share, whose, notes = {}, [], [], [], []
    take, let_go, times = [], [], []
    names = [j for r_, j in rig.role.items() if r_ != "hoist"]
    now.update({j: rig.value_of(j, now) for j in (*names, hoist)})
    v, z = dict(now), float(hook_at(now)[2])
    z_home, short, highest = z, 0.0, 0.0

    def raised(q, high):
        """The pose with its hook as high as ``high`` over the same place: its own when its hoist does it, else the boom goes up."""
        if hoist_for(q, high) >= lo - 1e-6:
            return q
        p = hook_at(q)
        a = solve(np.array([p[0], p[1], high]), q)
        return dict(q, **a.values) if a.ok else q

    def move(target, z1, top, seconds, i, speed, n_min: int = 12):
        """The hook goes to a pose: up, over at the height ``top``, down. The seconds it takes."""
        nonlocal v, z
        a, up_, down_ = v, raised(v, top), raised(target, top)
        wide = float(np.linalg.norm((hook_at(target) - hook_at(v))[:2]))
        if seconds <= 0.0:
            around = max((abs(target[j] - v[j]) for r_, j in rig.role.items() if r_ == "slew"), default=0.0)
            swift = around * float(np.diff(_go(z, z1, top, wide, 101)[0]).max(initial=0.0)) * 100.0         # degrees in one second
            seconds = round(max((2.0 * top - z - z1 + wide) / speed, swift / SLEW, 4.0), 1)
        n = max(int(round(seconds * fps)), n_min)
        x, h = _go(z, z1, top, wide, n + 1)
        rise = np.clip((h - z) / max(top - z, 1e-6), 0.0, 1.0)           # the boom goes up with the hook, and down with it
        rise = np.where(np.arange(n + 1) >= int(np.argmax(h)), 1.0, rise)
        sink = np.where(np.arange(n + 1) <= int(np.argmax(h)), 0.0, np.clip((top - h) / max(top - z1, 1e-6), 0.0, 1.0))
        for k in range(1, n + 1):
            q = dict(v)
            for j in names:
                q[j] = (a[j] + rise[k] * (up_[j] - a[j]) + x[k] * (down_[j] - up_[j]) + sink[k] * (target[j] - down_[j]))
            want = hoist_for(q, h[k])
            q[hoist] = min(max(want, lo), hi)               # (an empty hook a little lower than asked is nothing to say)
            _put(q, x[k], i)
        v, z = q, float(hooks[-1][2])
        return seconds

    def _put(q, x, i):
        for name, val in q.items():
            rows.setdefault(name, []).append(val)
        hooks.append(hook_at(q))
        share.append(float(x))
        whose.append(i)

    def stay(seconds, x, i):
        for _ in range(max(int(round(seconds * fps)), 2)):
            _put(v, x, i)
    _put(v, 0.0, 0)
    for i, t in enumerate(turns):
        h0, h1 = float(drop(t.off0, leg)), float(drop(t.off1, leg))
        high = highest = max(t.top + max(h0, h1), highest if i else 0.0)      # (away from the last one at least as high as over it)
        up = np.array([0.0, 0.0, 1.0])
        on = pose(t.pick + h0 * up, high, v, f"{t.name} on the rack")
        over = pose(t.lay + h1 * up, high, on, f"the quadrant of {t.name}")
        fetch = move(on, float(t.pick[2]) + h0, high, t.fetch, i, EMPTY)
        stay(TAKE, 1.0, i)
        take.append(len(hooks) - 1)
        # the lift: the held middle goes up, over and down; the hook that much higher
        wide = float(np.linalg.norm((hook_at(over) - hook_at(v))[:2]))
        lift = t.lift if t.lift > 0.0 else round(max((2.0 * t.top - float(t.pick[2] + t.lay[2]) + wide) / LOADED, 6.0), 1)
        times.append((fetch, lift))
        n = max(int(round(lift * fps)), 20)
        x, mid = _go(float(t.pick[2]), float(t.lay[2]), t.top, wide, n + 1, t.first)
        hang = drop(t.off0 + x[:, None, None] * (t.off1 - t.off0), leg)
        a = dict(v)
        for k in range(1, n + 1):
            q = dict(a, **{j: a[j] + x[k] * (over[j] - a[j]) for j in names})
            want = hoist_for(q, mid[k] + hang[k])
            q[hoist] = min(max(want, lo), hi)
            short = max(short, (q[hoist] - want) * size / 1000.0)
            _put(q, x[k], i)
        v, z = q, float(hooks[-1][2])
        let_go.append(len(hooks) - 1)
        stay(LET_GO, 1.0, i)
        off = hooks[let_go[-1]] - (t.lay + h1 * up)
        if float(np.linalg.norm(off)) > SMALL:
            notes.append(f"The hook comes {ut.m(float(np.linalg.norm(off)), 2)} beside the quadrant of {t.name}")
        if lift < QUICK:
            notes.append(f"{t.name} is lifted over in {lift:.1f} s: that is too quick to lie well, give it {QUICK:.0f} s or more")
    if turns:
        last = turns[-1]
        move(now if home else v, z_home if home else highest, max(highest, z_home), home_time(turns[0].fetch, last.fetch), len(turns) - 1, EMPTY,
             max(12, int(TAIL * fps) + 2))
    if short > 0.05:
        notes.append(f"The crane's hook stays {ut.m(short, 2)} lower than asked: it is at its top. Set the height over the quadrant lower")
    hooks, whose, share = np.array(hooks), np.array(whose), np.array(share)
    values = {k: np.array(q, float) for k, q in rows.items()}
    values = {k: q for k, q in values.items() if float(np.ptp(q)) > 1e-7}
    out = Plan(values, hooks, hooks.copy(), share, whose, take, let_go, times, notes)
    for i, t in enumerate(turns):
        a, b = take[i], let_go[i]
        g = share[a:b + 1].copy()
        g[0] = 0.0
        out.mid[a:b + 1, 2] -= drop(t.off0 + g[:, None, None] * (t.off1 - t.off0), leg)
        out.mid[(whose == i) & (np.arange(len(hooks)) < a), 2] -= float(drop(t.off0, leg))
        out.mid[(whose == i) & (np.arange(len(hooks)) > b), 2] -= float(drop(t.off1, leg))
    return out


# ------------------------------------------------------------------------------------------------- the cable's film

@dataclass
class Lifted:
    """One cable's film within the plan: its pictures ``first`` … ``until`` (from there on its own numbers show)."""
    film: CL.Film
    first: int
    until: int
    start: Start
    lasts: int = 5                      # a fault is said when it lasts this many pictures (``BRIEF`` s)
    calm: float = 1.5                   # pictures: over how many a jerk is spread (``CALM`` s)
    dt: float = 0.04                    # s from one picture to the next
    _all: np.ndarray | None = None

    def points(self, k: int) -> np.ndarray:
        """The cable at the plan's picture ``k``, as it is drawn."""
        return self.all()[min(max(int(k) - self.first, 0), self.film.pictures - 1)]

    def all(self) -> np.ndarray:
        """(F, n, 3): the film's pictures, jerks of a loose end spread over a few of them (it starts and ends at rest, so both stay)."""
        if self._all is None:
            raw = self.film.all()
            soft = _spread(raw, self.calm)
            if self.film.lifts:                             # (the loose end twice as softly: nothing holds it to a sling)
                m = self.film.s - max(lf.at for lf in self.film.lifts)
                q = smooth(m / max(float(m[-1]), 1e-6) * 2.0)[None, :, None]
                soft = soft * (1.0 - q) + _spread(raw, LOOSE * self.calm) * q
            soft = self._clear(raw, soft)
            swung = self._swing(soft)
            self._all = soft if swung is None else swung
        return self._all

    def _swing(self, line):
        """The loose end behind the last sling lags and swings a little as the hook goes: the film itself knows no speed. ``line`` stays as
        it is up to the sling, near anything it could touch, and at both ends of the lift; None: nothing hangs free."""
        f = self.film
        if not f.lifts:
            return None
        at_, long_ = max(lf.at for lf in f.lifts), float(f.s[-1])
        take, last = min(lf.take for lf in f.lifts), max(lf.let_go for lf in f.lifts)
        n = np.flatnonzero(f.s > at_)
        long_ -= at_
        if long_ < 0.5 or len(n) < 3:
            return None
        tail = line[:, n]
        gap = np.full(len(line), np.inf)                    # how far the loose end is off everything in every picture
        pts = tail.reshape(-1, 3)
        for i in range(len(f.supports)):
            gap = np.minimum(gap, f._ask(i, pts, f.radius + CLEAR)[0].reshape(len(line), -1).min(axis=1) - f.radius)
        k = np.arange(len(line))
        free = smooth(gap / CLEAR) * smooth((k - take) * self.dt) * smooth((last - k) * self.dt / 2.0)
        w = max(int(0.3 / self.dt), 1)                      # (the least of its neighbours, then softly: never more than there is room)
        pad = np.pad(free, 2 * w, mode="edge")
        least = np.array([pad[j - w:j + w + 1].min() for j in range(w, len(pad) - w)])
        free = np.convolve(least, np.ones(2 * w + 1) / (2 * w + 1), "valid")
        if free.max() < 0.01:
            return None
        own = SWAY * math.sqrt(9.81 / long_)
        tip, off, speed = tail[:, -1], np.zeros((len(line), 3)), np.zeros(3)
        push = np.zeros_like(tip)
        push[1:-1] = (tip[2:] - 2.0 * tip[1:-1] + tip[:-2]) / self.dt ** 2 * (free[1:-1, None] > 0.0)
        g = np.exp(-0.5 * (np.arange(-3 * w, 3 * w + 1) / float(w)) ** 2)
        push = np.stack([np.convolve(np.pad(push[:, c], 3 * w), g / g.sum(), "valid") for c in range(3)], axis=1)
        for j in range(1, len(line)):
            speed = speed + self.dt * (-push[j - 1] - own * own * off[j - 1] - 2.0 * DAMPED * own * speed)
            off[j] = off[j - 1] + self.dt * speed
        off *= (MOST_SWAY / np.sqrt(MOST_SWAY ** 2 + (off * off).sum(axis=1)))[:, None]
        share = ((f.s[n] - at_) / long_) ** 2                # (level with the cable at the sling: no kink there)
        moved = tail + (free[:, None] * off)[:, None, :] * share[None, :, None]
        root = line[:, n[0] - 1:n[0]]
        way = np.diff(np.concatenate([root, moved], axis=1), axis=1)
        size = np.linalg.norm(np.diff(np.concatenate([root, tail], axis=1), axis=1), axis=2, keepdims=True)
        out = line.copy()                                   # (every piece as long as it was)
        out[:, n] = root + np.cumsum(way / np.maximum(np.linalg.norm(way, axis=2, keepdims=True), 1e-12) * size, axis=1)
        return out

    def _clear(self, raw, soft):
        """``soft`` pushed out of what the film itself stays out of (a softened end cuts the corners it went round)."""
        f, at_, own = self.film, soft.reshape(-1, 3), raw.reshape(-1, 3)
        need = np.zeros((len(at_), 3))
        for i in range(len(f.supports)):
            d, u = f._ask(i, at_, f.radius)
            k = np.flatnonzero(d < f.radius)
            if len(k):
                more = (f.radius - d[k]) - np.maximum(f.radius - f._ask(i, own[k], f.radius)[0], 0.0)
                k, more, u = k[more > 5e-4], more[more > 5e-4], u[k[more > 5e-4]]
                big = more > np.linalg.norm(need[k], axis=1)
                need[k[big]] = u[big] * more[big, None]
        need = need.reshape(soft.shape)
        size = np.linalg.norm(need, axis=2)
        for k in np.flatnonzero(size.max(axis=1) > 0.0):
            j = np.flatnonzero(size[k])
            share = np.exp(-((f.s[:, None] - f.s[j][None]) / BESIDE) ** 2)        # the cable beside such a place goes with it
            best = (share * size[k, j]).argmax(axis=1)
            soft[k] += share[np.arange(len(share)), best][:, None] * need[k, j[best]]
        return soft

    def end(self) -> np.ndarray:
        """(F, 4, 4): the cable's loose end in the film's pictures, x along the cable out of it, z as far up as it can be."""
        a = self.all()
        x = _unit_rows(a[:, -1] - a[:, -2])
        out = np.zeros((len(a), 4, 4))
        side = np.cross((0.0, 0.0, 1.0), x)
        n = np.linalg.norm(side, axis=1, keepdims=True)
        side = np.where(n > 1e-3, side / np.maximum(n, 1e-12), (0.0, 1.0, 0.0))
        side = _unit_rows(side - (side * x).sum(axis=1, keepdims=True) * x)
        out[:, :3, 0], out[:, :3, 1], out[:, :3, 2], out[:, :3, 3] = x, side, np.cross(x, side), a[:, -1]
        out[:, 3, 3] = 1.0
        return out

    @property
    def held(self) -> list:
        return [lf.at for lf in self.film.lifts]


def film(p: Plan, i: int, turn: Turn, st: Start, radius: float, bend: float, supports: list, fps: float, stiff=None,
         spread: float = SPREAD) -> Lifted:
    """The film of cable ``i`` (nothing worked out yet: ``film.work`` / ``film.run``)."""
    first = max(p.take[i] - LEAD, 0)
    until = min(p.let_go[i] + max(int(round(TAIL * fps)), 20), p.pictures - 1)
    k = np.arange(first, until + 1)
    g = np.clip(np.where(k <= p.take[i], 0.0, np.where(k >= p.let_go[i], 1.0, p.share[k])), 0.0, 1.0)
    mid = p.mid[k]
    lifts = []
    for j in range(len(turn.off0)):
        m = st.hold + (0.0 if len(turn.off0) == 1 else (-spread, spread)[j])
        way = mid + turn.off0[j] + g[:, None] * (turn.off1[j] - turn.off0[j])
        lifts.append(CL.Lift(way, p.take[i] - first, p.let_go[i] - first, at=m,
                             name="The grip" if len(turn.off0) == 1 else f"Sling {j + 1}"))
    f = CL.Film(st.line, radius, supports, lifts, stiff=stiff, min_radius=WIDER * bend, ends=("lying", "lying"), over=st.over,
                over_at=lifts[0].at, turn=False, drawn=st.drawn)
    return Lifted(f, first, until, st, max(int(round(BRIEF * fps)), 2), CALM * fps, 1.0 / fps)


def _lasting(v: list, n: int, of) -> list:
    """``of`` (max / min) every ``n`` values in a row: what holds for so long."""
    n = min(n, max(len(v), 1))
    return [of(v[k:k + n]) for k in range(len(v) - n + 1)]


def said(lifted: Lifted, bend: float, name: str, first_frame: int = 1) -> list:
    """What the user must know about a cable's film, in the animation's frames. (How it lies at the end is said by the cable itself.)"""
    f = lifted.film.run()
    keep, f.min_radius = f.min_radius, 0.0                  # (it was bent with some room: judged here, by the cable's own limit)
    try:
        words = f.words()
    finally:
        f.min_radius = keep
    deep, which, _piece, at_ = f._worst                    # a cable's end that dips into the ground for a moment is no news
    if deep > 0.0:
        k0 = max(at_ - lifted.lasts, 0)
        deep = max(_lasting([f._probe(x)[which] for x in lifted.all()[k0:at_ + lifted.lasts + 1]], lifted.lasts, min))
    if deep < 0.8 * f.radius:
        words = [w for w in words if " is pressed " not in w]
    words = [w for w in words if not re.search(r" is put \d mm into its place", w)]        # (``splice`` spreads that over ``SETTLE``)
    last = max(lf.let_go for lf in f.lifts)
    bends = [float(CL.bend_radii(x).min()) for x in lifted.all()[:last]]
    worst = min(((r, 0.0, k) for k, r in enumerate(_lasting(bends, lifted.lasts, max))), key=lambda t: t[0], default=(math.inf, 0.0, 0))
    for i, lf in enumerate(f.lifts):                        # (the same for a sling the cable is slow to follow)
        lag = _lasting([f.off(k)[i] or 0.0 for k in range(lf.take, lf.let_go + 1)], lifted.lasts, min)
        if max(lag) <= CL.OFF:
            words = [w for w in words if not w.startswith(f"{lf.name} loses the cable")]
    if worst[0] < TIGHT * float(bend):
        words.append(f"It bends to R {ut.m(worst[0], 2)} in picture {worst[2]}; it may take R {ut.m(bend, 2)}"
                     + (": hold it with two slings, or lift it less high" if len(f.lifts) == 1 else
                        ": lift it less high, or put the rack nearer"))
    out = []
    words = [w.replace(", or give it more length or more pictures", ", or give it more length or more time")
             .replace("give the lift more pictures", "give the lift more time") for w in words]
    for w in words:
        w = _frames(w, first_frame + lifted.first).rstrip(".")
        out.append(f"{name}: {w[0].lower() + w[1:] if w.startswith(('The ', 'It ')) else w}")
    return out


def _frames(text: str, first: int) -> str:
    return re.sub(r"picture (\d+)", lambda m: f"frame {int(m[1]) + int(first)}", text)


# ------------------------------------------------------------------------------------------------- slings and grip

@dataclass
class Legs:
    top: np.ndarray                     # (N, h, 4, 4): origin at the hook, -z along the leg to the cable, x along the cable
    end: np.ndarray                     # (N, h, 4, 4): origin where it holds, x along the cable, z towards the hook
    holds: np.ndarray                   # (N,) the cable it holds, -1 = none


def _frame(x, z):
    """(…, 3, 3) with z as given and x as near as it can be."""
    x = x - (x * z).sum(axis=-1, keepdims=True) * z
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    side = np.cross(np.array([0.0, 1.0, 0.0]), z)
    x = np.where(n > 1e-6, x / np.maximum(n, 1e-12), side / np.maximum(np.linalg.norm(side, axis=-1, keepdims=True), 1e-12))
    return np.stack([x, np.cross(z, x), z], axis=-1)


def legs(p: Plan, turns: list, films: list, leg: float, fps: float = 25.0) -> Legs:
    """Where the slings (two), the sling or the grip (one) are at every picture: hanging while empty, and on the cable's own
    held places – as it is drawn – while they hold."""
    N, n = p.pictures, len(turns[0].off0)
    Q, T = np.zeros((N, n, 3)), np.zeros((N, n, 3))
    holds = np.full(N, -1)
    k_all = np.arange(N)

    def way(st, m, line):
        s = CL.metres(line)
        return _unit((at(line, s, m + 0.15) - at(line, s, m - 0.15)))
    ends = []
    for i, (t, L) in enumerate(zip(turns, films)):
        m = L.held
        ends.append([np.stack([way(L.start, x, line) for x in m]) for line in (L.start.line, L.start.over)])
        for k in range(p.take[i], p.let_go[i] + 1):
            pts = L.points(k)
            for j, x in enumerate(m):
                Q[k, j] = at(pts, L.film.s, x)
                T[k, j] = _unit(at(pts, L.film.s, x + 0.15) - at(pts, L.film.s, x - 0.15))
            holds[k] = i
    # empty: from how it let go of the last cable to how it takes the next one
    for i in range(len(turns) + 1):
        a = 0 if i == 0 else p.let_go[i - 1] + 1
        b = N if i == len(turns) else p.take[i]
        k = k_all[a:b]
        if not len(k):
            continue
        was = (turns[i - 1].off1, ends[i - 1][1]) if i else (turns[0].off0, ends[0][0])
        nxt = (turns[i].off0, ends[i][0]) if i < len(turns) else was
        x = p.share[k][:, None]
        go = np.flatnonzero(x[:, 0] < 0.5)                  # (it stands there a moment first, its last move still at 1)
        x = np.where(np.arange(len(k))[:, None] < (go[0] if len(go) else len(k)), 0.0, x)
        z = p.hook[k, 2]
        for j in range(n):
            o0, o1 = was[0][j], nxt[0][j]
            a0, a1 = (math.atan2(d[1], d[0]) for d in (was[1][j], nxt[1][j]))
            turn_ = a0 + (math.remainder(a1 - a0, 2.0 * math.pi)) * smooth(x[:, 0])
            T[k, j] = np.stack([np.cos(turn_), np.sin(turn_), np.zeros(len(k))], axis=-1)
            side = 0.0 if n == 1 else (-1.0, 1.0)[j]
            open0 = _slow(_open(z - p.hook[p.let_go[i - 1], 2]), SWING * fps) if i else np.zeros(len(k))
            open1 = _slow(_open(z - p.hook[p.take[i], 2])[::-1], SWING * fps)[::-1] if i < len(turns) else np.zeros(len(k))
            full0 = math.asin(min(float(np.linalg.norm(o0[:2])) / leg, 0.9))
            full1 = math.asin(min(float(np.linalg.norm(o1[:2])) / leg, 0.9))
            near0 = open0 * (1.0 - smooth(x[:, 0]))
            near1 = open1 * smooth(x[:, 0])
            tilt = side * np.maximum(HANG, np.maximum(near0 * full0, near1 * full1)) if n > 1 else np.zeros(len(k))
            d = T[k, j] * np.sin(tilt)[:, None] - np.array([0.0, 0.0, 1.0]) * np.cos(tilt)[:, None]
            Q[k, j] = p.hook[k] + leg * d
    H = np.broadcast_to(p.hook[:, None, :], Q.shape)
    z = H - Q
    z = z / np.maximum(np.linalg.norm(z, axis=-1, keepdims=True), 1e-12)
    top, end = np.zeros((N, n, 4, 4)), np.zeros((N, n, 4, 4))
    top[..., :3, :3], top[..., :3, 3], top[..., 3, 3] = _frame(T, z), H, 1.0
    y = np.cross(z, T)                                      # (the grip sits square on the cable, not on the leg)
    y = y / np.maximum(np.linalg.norm(y, axis=-1, keepdims=True), 1e-12)
    end[..., :3, 0], end[..., :3, 1], end[..., :3, 2] = T, y, np.cross(T, y)
    end[..., :3, 3], end[..., 3, 3] = Q, 1.0
    return Legs(top, end, holds)


def _slow(x, n: float):
    """``x`` that never falls from 1 to 0 in fewer than ``n`` pictures, and starts and ends softly."""
    k = np.arange(len(x))
    line = np.maximum.accumulate(x + k / n) - k / n
    return smooth(np.clip(line, 0.0, 1.0))


def _open(dz):
    """1 = as wide as on the cable, 0 = hanging: by how far the hook is over where it held or will hold."""
    return 1.0 - np.clip(np.minimum(dz, 1e6) / RISE, 0.0, 1.0)


# ------------------------------------------------------------------------------------------------- into the drawn cable

@dataclass
class Match:
    shift: float
    off: float
    trim: int = 0                       # points of the spare lane left on the ground
    height: float = 0.0
    bend: float = 0.0                   # metres of cable from the quadrant towards the pickup


def handover(pack: G.Pack, lifted: Lifted, f: int, *, spare=True) -> Match:
    """Match the two lines at the top of the wheel. The cable in the drive can
    start many metres earlier. Only the piece the crane needs must coincide."""
    p, s = pack.at(f)
    over, m = lifted.start.over, CL.metres(lifted.start.over)
    q = at(over, m, lifted.start.hold)
    a, d = p[:-1], np.diff(p, axis=0)
    t = np.clip(((q - a) * d).sum(axis=1) / np.maximum((d * d).sum(axis=1), 1e-18), 0.0, 1.0)
    k = int(np.argmin(np.linalg.norm(a + t[:, None] * d - q, axis=1)))
    shift = float(s[k] + t[k] * (s[k + 1] - s[k])) - lifted.start.first - lifted.start.hold
    start = lifted.start.first + shift
    delta = at(p, s, start + m) - over
    error = np.linalg.norm(delta, axis=1)
    result = Match(shift, float(error.max()))
    if result.off <= NEAR or not spare:
        return result

    # Only the last part of the extra lane is needed to let the cable
    # slide into the S. Leave an earlier bend in the actual ground line.
    lane = lifted.start.lane
    last = int(np.flatnonzero(error > NEAR)[-1])
    trim = int(np.searchsorted(lifted.film.s, m[last], side="right"))
    if (lane > 1.0 and start > s[0] + G.NEAR and trim < len(lifted.film.s)
            and lifted.film.s[trim] <= (1.0 - SLIDES) * lane):
        return Match(shift, float(error[m >= lifted.film.s[trim]].max()), trim)

    # For a change of level, read the height at the wheel itself. Aligning
    # to the nearest point of a raised arc also shifts its metres slightly.
    dz = np.abs(delta[:, 2])
    wheel = float(np.interp(lifted.start.hold, m, dz))
    result.height = wheel if wheel > NEAR else float(dz.max())
    horizontal = np.linalg.norm(delta[:, :2], axis=1)
    bent = np.flatnonzero((horizontal > NEAR) & (m < lifted.start.hold))
    if len(bent) and horizontal.max() > dz.max():
        result.bend = float(lifted.start.hold - m[bent[-1]])
    return result


def fit(pack: G.Pack, lifted: Lifted, f: int) -> tuple:
    """Alignment and maximum distance over the entire original piece."""
    match = handover(pack, lifted, f, spare=False)
    return match.shift, match.off


def _first_turn(drive) -> float | None:
    """Metres along the drive to the first departure from its initial straight, ignoring stationary frames."""
    from .real_shapes import simplify
    # Remove pauses and sub-centimetre noise without requiring the machine
    # to travel a minimum distance in any single picture.
    if len(drive) < 3:
        return None
    corners = simplify(drive, 0.01)
    if len(corners) < 3:
        return None
    points = drive[corners]
    d = _unit(points[1] - points[0])
    side = (points - points[0]) @ np.array([-d[1], d[0]])
    turns = np.flatnonzero(np.abs(side) > NEAR)
    if not len(turns):
        return None
    end = corners[turns[0] - 1]
    return float(np.linalg.norm(np.diff(drive[:end + 1], axis=0), axis=1).sum())


def mismatch(match: Match, moved, drive, *, drove=False) -> str:
    """A refused hand-over. Only the machine's own positions can tell us it moved."""
    distance = math.hypot(*moved[:2])
    if distance > NEAR:
        if drove:
            return f"the machine has already moved {ut.m(distance, 2)}: put this step before the drive"
        return f"the machine starts {ut.m(distance, 2)} from where it stands. Start the drive where it stands"
    if match.bend:
        turn = _first_turn(drive)
        where = f"from {ut.m(turn, 1)} along the drive" if turn is not None else f"{ut.m(match.bend, 1)} along the cable from the wheel"
        return f"the way bends too soon after pickup, {where}. Leave a longer straight stretch before the first bend"
    if match.height > NEAR:
        return f"the cable height differs by {ut.m(match.height, 2)}. Match the starting height to the ground along the drive"
    return "the machine starts in a different pose. Match its starting direction to the drive"


def splice(pack: G.Pack, lifted: Lifted, first: int, shift: float = 0.0, trim: int = 0) -> G.Pack:
    """``pack`` with the cable as it is lifted in the pictures before it is let go. ``first``: the pack's picture (from 0) the plan
    starts at. ``shift`` and ``trim`` come from ``handover``. Pictures from ``first + lifted.until`` on stay as they are."""
    F = len(pack.table)
    until = min(first + lifted.until, F)
    if until <= 0:
        return pack
    n_film = lifted.until - lifted.first + 1
    which = np.clip(np.arange(until) - first - lifted.first, 0, n_film - 1)
    used = np.unique(which)
    line = lifted.all()[used, trim:]
    metres = lifted.film.s[trim:]
    s = lifted.start.first + shift + metres
    p, m = pack.at(min(first + lifted.until, F - 1))        # where it lies in the end
    if first + lifted.until < F:                            # (it settles the last millimetres onto the cable that takes over)
        off = at(p, m, s) - lifted.all()[n_film - 1, trim:]
        line = line + smooth((used - (n_film - 1 - SETTLE)) / float(SETTLE))[:, None, None] * off
    # Before the S it lies in its lane: what is pulled out of there slides along it, and what lies before that with it.
    lane = lifted.start.lane - metres[0] + min(float(s[0] - m[0]), 0.0)
    slid = np.zeros(len(used))
    if lane > 1.0 and s[0] > m[0] + G.NEAR:
        way = _unit(at(p, m, s[0] + 0.5) - at(p, m, s[0]))
        slid = (line[:, 0] - at(p, m, s[0])) @ way
        w = smooth((metres - metres[0]) / (SLIDES * lane))[None, :, None]
        line = line * w + at(p, m, s + slid[:, None]) * (1.0 - w)
    side = G.across(line, np.broadcast_to(s, line.shape[:2]))
    table = pack.table.copy()
    co, sm, nn = [pack.co], [pack.s], [pack.n]
    at_, made = len(pack.co), {}
    for f in range(until):
        j = int(np.searchsorted(used, which[f]))
        key = (j, tuple(np.round(pack.table[f, :8], 6).tolist()))
        got = made.get(key)
        if got is None:
            a0, na = int(round(pack.table[f, 2])), int(round(pack.table[f, 3]))
            still = pack.s[a0:a0 + na] + pack.table[f, 6] - slid[j]
            lies = np.flatnonzero((still > m[0] + G.NEAR) & (still < s[0] - G.NEAR))
            k, off = pack.index(f)
            mine = np.ones(len(k), bool)
            mine[1:1 + na] = False
            own = pack.s[k] + off - slid[j]
            mine[1:] &= (own[1:] > m[0] + G.NEAR) & (own[1:] < s[0] - G.NEAR)
            mine[0] = s[0] > m[0] + G.NEAR                  # (else the lifted piece begins at the cable's own end)
            q, own = pack.co[k[mine]].copy(), own[mine]
            if mine[0]:
                q[0], own[0] = _along(p, m, m[0] + slid[j]), m[0]
            else:
                lies = lies[:0]
            pts = np.concatenate([q, line[j]])
            co.append(pts)
            sm.append(np.concatenate([own, s]))
            nn.append(np.concatenate([pack.n[k[mine]], side[j]]))
            got = made[key] = at_, len(pts) + len(lies), a0 + (int(lies[0]) if len(lies) else 0), len(lies), pack.table[f, 6] - slid[j]
            at_ += len(pts)
        table[f, 0], table[f, 1], table[f, 2], table[f, 3], table[f, 6] = got
        table[f, 5] = 0.0
    return G.Pack(table, np.concatenate(co), np.concatenate(sm), np.concatenate(nn))


def _along(p, m, x: float):
    """The place at the metre ``x`` of a line, straight on before its first point."""
    return at(p, m, x) if x >= m[0] else p[0] + (x - m[0]) * _unit(p[1] - p[0])


def keep(pack: G.Pack, old: G.Pack, until: int, tol: float = 0.002) -> G.Pack | None:
    """``pack`` (worked out again) with the first ``until`` pictures of ``old``, as they were drawn; None when the cable lies
    elsewhere now than where they end."""
    if len(old.table) != len(pack.table) or not 0 < until < len(pack.table):
        return None
    a, sa = pack.at(until)
    b, sb = old.at(until)
    lo, hi = max(sa[0], sb[0]), min(sa[-1], sb[-1])
    m = np.linspace(lo, hi, 400)
    if hi - lo < 0.5 or float(np.abs(at(a, sa, m) - at(b, sb, m)).max()) > tol:
        return None
    table = pack.table.copy()
    table[:until] = old.table[:until]
    n = len(pack.co)
    table[:until, 0] += n
    table[:until, 2] += n
    table[:until, 4] += n
    return G.Pack(table, np.concatenate([pack.co, old.co]), np.concatenate([pack.s, old.s]), np.concatenate([pack.n, old.n]))
