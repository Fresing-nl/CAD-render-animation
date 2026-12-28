"""Car parks worked out from a few choices: a yard with bays, a multi-storey, bays on a surface of the user's own model (task 0895c).

No Blender. ``plan(spec)`` → ``Plan``: the bays as places of ``core/park_slots.py`` (so ``core/park_plan.py`` fills them), lanes, what
is in the way, and what is drawn (paint, islands, trees, lamps; ``core/car_park_shapes.py`` makes the meshes). A spec is a plain dict,
every word may be left out (``DEFAULT``). Hand-over note: ``tasks/0895/CARPARK-API.md``.

**Own frame:** u (x) along the lanes, v (y) across them, z = 0 the ground; metres, radians. ``Plan.site_at(x, y, turn, z)`` puts the
places somewhere, ``on_plane`` on a surface that slopes. The same spec gives the same car park.

**Where the sizes come from** (25 Dec 2026). Only read as a search engine's summary of the pages – they could not be opened from the
machine –, so look them up before relying on one; this draws, it is no design to a standard:

- German: lane beside 2.50 m bays 6.00 m at 90°, 4.00 at 60°, 3.00 at 45°, bays at least 5 m long: BayGaV § 4
  (https://www.gesetze-bayern.de/Content/Document/BayGaV-4); ramps at most 15 %, 2.75 m wide, 3.50 m in a bend whose inner edge has a
  radius of at least 5 m, two-way lanes 5 m: BbgGStV (https://bravors.brandenburg.de/verordnungen/bbggstv_2017); at least 2 m clear
  height: the Saxon and Bavarian rules.
- Dutch: bays 2.50 x 5.00 m also at an angle, one-way lanes at least 3.50 m, two-way 5.00 m, along a kerb 2.00 x 6.00 m, accessible
  3.50 x 5.00 m: municipal rules after CROW's ASVV 2012. The summary did not say which of the pages it listed holds which number.
  CROW's own tables and NEN 2443 are not free and were not read.
- **Vans, lorries and buses: no source was found.** Their bays are the app's own choice: the longest legal vehicle (lorry and trailer
  18.75 m, bus 15 m, 2.55 m wide) plus room to walk round it, and lanes the planner can turn in from.
"""

from __future__ import annotations

import json
import math
import random
from dataclasses import dataclass, field, replace

import numpy as np

from . import park_slots as P

rad = math.radians
ANGLES = (90, 60, 45, 0)
KINDS = ("yard", "storeys", "own")
BAYS = ("normal", "accessible", "charging")
MOST = 2000                       # bays in one car park
EDGE = 0.4                        # m between a bay or a lane and the outline
KERB = 0.12                       # m: a kerb's height
GATE_OFF = 1.75                   # m from the middle of a way in with barriers to each of its lanes
ISLAND = 1.5                      # m: an island at a row's end
IN_ROW = 10                       # bays between two islands
OUT = 9.0                         # m the way in begins outside


@dataclass(frozen=True)
class Use:
    title: str
    bay: tuple                    # length, width
    kerb: tuple                   # along a kerb
    aisle: dict                   # degrees -> the lane's width; two-way only at 90
    cross: float                  # the lanes that join them, two-way
    height: float


USES = {
    "car": Use("Cars", (5.0, 2.5), (6.0, 2.0), {90: 6.0, 60: 4.0, 45: 3.5, 0: 3.5}, 6.0, 2.1),
    "van": Use("Vans", (7.0, 3.0), (8.0, 2.5), {90: 8.5, 60: 6.0, 45: 5.0, 0: 4.5}, 8.0, 3.2),
    "truck": Use("Lorries", (19.5, 3.7), (21.0, 3.2), {90: 22.0, 60: 16.0, 45: 12.0, 0: 7.0}, 14.0, 4.5),
    "bus": Use("Buses", (15.8, 4.0), (18.0, 3.2), {90: 20.0, 60: 15.0, 45: 11.5, 0: 7.0}, 14.0, 4.5),
}
ACCESSIBLE = 3.5
DEFAULT = {
    "id": "", "name": "", "kind": "yard", "use": "car", "angle": 90, "length": 64.0, "width": 35.0, "outline": None, "gate": None, "holes": [], "taken": [],
    "accessible": 2, "charging": 4, "trees": True, "lamps": True, "barriers": True, "arrows": True, "surface": "asphalt",
    "floors": 3, "ramp": "straight", "modules": 2, "fill": 0.5, "seed": 1,
    "x": 0.0, "y": 0.0, "z": None, "turn": 0.0,
}
SURFACES = ("asphalt", "concrete", "gravel")        # gravel (task 0860h): no kerb, no paint
# a multi-storey
STOREY = 2.9                      # m from floor to floor
PLATE, BEAM = 0.25, 0.45          # m: a floor, a beam under it: 2.2 m clear
CLEAR = 2.1                       # m on the height bar
GROUP = 3                         # bays between two columns
COLUMN = 0.4
SET_BACK = 0.8                    # m from the lane to a column
SLOPE = 0.15
EASE = 2.4                        # m at both ends of a ramp with half that slope
RAMP_W = 3.2                      # m: a straight ramp's lane
TURN_W = 4.0
MODULE = 16.8                     # m: bays, lane, bays – and the columns' own
BESIDE = 0.5                      # m between a column and the lanes at the ends
LANDING = 2.5                     # m from the lane to a ramp's foot


class ParkError(ValueError):
    """What cannot be made, as a sentence for the user."""


@dataclass(frozen=True)
class Bay:
    slot: P.Slot
    what: str = "normal"
    storey: int = 0
    corners: tuple = ()           # in the own frame, the entrance side first


@dataclass
class Plan:
    spec: dict
    outline: tuple
    site: P.Site
    bays: list
    aisles: list = field(default_factory=list)      # (id, (x, y, z), (x, y, z), width, one-way)
    paint: list = field(default_factory=list)       # (kind, corners, z)
    islands: list = field(default_factory=list)     # outlines
    plants: list = field(default_factory=list)      # (kind, x, y, z, turn, size)
    posts: list = field(default_factory=list)       # lamp posts (x, y, z, height, directions)
    tubes: list = field(default_factory=list)       # lamps under a floor (x, y, z)
    chargers: list = field(default_factory=list)    # (x, y, z, heading)
    signs: list = field(default_factory=list)       # accessible bays' signs (x, y, z, heading)
    gate: dict = field(default_factory=dict)
    build: dict = field(default_factory=dict)       # a multi-storey's numbers
    notes: list = field(default_factory=list)

    def count(self, what: str = "") -> int:
        return sum(1 for b in self.bays if not what or b.what == what)

    def site_at(self, x=None, y=None, turn=None, z=None) -> P.Site:
        s = self.spec
        return self.site.moved(s["x"] if x is None else x, s["y"] if y is None else y, s["turn"] if turn is None else turn,
                               (s["z"] or 0.0) if z is None else z)

    def words(self) -> str:
        n = self.count()
        extra = [f"{self.count(w)} {w}" for w in BAYS[1:] if self.count(w)]
        return f"{n} bay{'s' if n != 1 else ''}" + (f" ({', '.join(extra)})" if extra else "")


# =====================================================================================================================
# the choices
# =====================================================================================================================

def clean(spec: dict | None = None, **more) -> dict:
    """A whole spec from any part of one; ``ParkError`` for what no car park can have. Words it does not know are kept."""
    s = {**DEFAULT, **(spec or {}), **more}

    def num(k, lo, hi, none=False):
        v = s[k]
        if none and v is None:
            return
        try:
            v = float(v)
        except (TypeError, ValueError):
            v = math.nan
        if not math.isfinite(v):
            raise ParkError(f"The car park's {k} is not a number.")
        s[k] = min(max(v, lo), hi)
    for k, lo, hi in (("length", 6, 1000), ("width", 4, 1000), ("fill", 0, 1), ("x", -1e5, 1e5), ("y", -1e5, 1e5), ("turn", -1e3, 1e3)):
        num(k, lo, hi)
    num("z", -1e4, 1e4, True)
    for k, lo, hi in (("floors", 2, 6), ("modules", 1, 4), ("accessible", 0, 50), ("charging", 0, 200), ("seed", 0, 10 ** 9), ("angle", 0, 90)):
        num(k, lo, hi)
        s[k] = int(round(s[k]))
    for k, words in (("kind", KINDS), ("use", tuple(USES)), ("angle", ANGLES), ("surface", SURFACES), ("ramp", ("straight", "round"))):
        if s[k] not in words:
            raise ParkError(f"A car park has no {k} {s[k]!r}.")
    if s["kind"] == "storeys":
        s["use"], s["angle"], s["outline"], s["gate"] = "car", 90, None, None
    if s["outline"] is not None:
        try:
            ol = [(float(a), float(b)) for a, b in s["outline"]]
        except (TypeError, ValueError):
            raise ParkError("The car park's outline cannot be read.") from None
        ol = [p for k, p in enumerate(ol) if math.dist(p, ol[k - 1]) > 0.01]
        if len(ol) > 3 and crosses(ol):
            raise ParkError("The outline crosses itself.")
        if len(ol) < 3 or abs(area(ol)) < 4:
            raise ParkError("A car park needs an outline with room inside.")
        s["outline"] = [list(p) for p in (ol if area(ol) > 0 else ol[::-1])]
    if s["gate"] is not None:
        s["gate"] = [float(v) for v in s["gate"][:2]]
    s["taken"] = [str(q) for q in s["taken"]]
    s["holes"] = [[[float(a), float(b)] for a, b in h] for h in s["holes"]]
    return s


def from_outline(points, **more) -> dict:
    """A spec for an outline drawn in the world (x, y): its lanes run along its longest side."""
    ol = [(float(p[0]), float(p[1])) for p in points]
    ol = [p for k, p in enumerate(ol) if math.dist(p, ol[k - 1]) > 0.01]
    if len(ol) < 3:
        raise ParkError("A car park needs at least three corners.")
    ol = ol if area(ol) > 0 else ol[::-1]
    a, b = max(((ol[k - 1], ol[k]) for k in range(len(ol))), key=lambda e: round(math.dist(*e), 6))
    turn = math.atan2(b[1] - a[1], b[0] - a[0])
    x, y = (sum(p[k] for p in ol) / len(ol) for k in (0, 1))
    c, s = math.cos(turn), math.sin(turn)

    def own(p):
        return [c * (p[0] - x) + s * (p[1] - y), -s * (p[0] - x) + c * (p[1] - y)]
    gate = more.pop("gate", None)
    return clean({"outline": [own(p) for p in ol], "x": x, "y": y, "turn": turn, "gate": own(gate) if gate is not None else None,
                  "holes": [[own(p) for p in h] for h in more.pop("holes", [])]}, **more)


# =====================================================================================================================
# plane geometry
# =====================================================================================================================

def area(p) -> float:
    a = np.asarray(p, float)
    return 0.5 * float(a[:, 0] @ np.roll(a[:, 1], -1) - a[:, 1] @ np.roll(a[:, 0], -1))


def crosses(p) -> bool:
    n = len(p)

    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    for i in range(n):
        a, b = p[i], p[(i + 1) % n]
        for j in range(i + 2, n):
            if (j + 1) % n == i:
                continue
            c, d = p[j], p[(j + 1) % n]
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                return True
    return False


def inside(poly, pts) -> np.ndarray:
    a, q = np.asarray(poly, float), np.atleast_2d(np.asarray(pts, float))
    b = np.roll(a, -1, 0)
    x, y = q[:, :1], q[:, 1:2]
    up = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return (up & (x < at)).sum(1) % 2 == 1


def edge_dist(poly, pts) -> np.ndarray:
    a, q = np.asarray(poly, float), np.atleast_2d(np.asarray(pts, float))
    d = np.roll(a, -1, 0) - a
    f = np.clip(((q[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    return np.sqrt((((q[:, None] - a) - f[..., None] * d) ** 2).sum(2)).min(1)


def overlap(p, q, by: float = 0.01) -> bool:
    """Two convex outlines lie more than ``by`` in each other."""
    p, q = np.asarray(p, float), np.asarray(q, float)
    for r in (p, q):
        e = np.roll(r, -1, 0) - r
        n = np.column_stack([-e[:, 1], e[:, 0]])
        n = n / np.maximum(np.hypot(n[:, 0], n[:, 1]), 1e-9)[:, None]
        a, b = p @ n.T, q @ n.T
        if ((a.max(0) - by <= b.min(0)) | (b.max(0) - by <= a.min(0))).any():
            return False
    return True


def band(a, b, half: float) -> tuple:
    """The rectangle round a stretch from a to b."""
    a, b = np.asarray(a[:2], float), np.asarray(b[:2], float)
    d = b - a
    d = d / max(float(np.hypot(*d)), 1e-9)
    n = np.array([-d[1], d[0]]) * half
    return tuple(map(tuple, (a - n, b - n, b + n, a + n)))


def hull(points) -> list:
    pts = sorted({(round(float(p[0]), 5), round(float(p[1]), 5)) for p in points})
    if len(pts) < 3:
        return pts

    def half(q):
        out = []
        for p in q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


class _Room:
    """The outline, the holes in it and what has been laid already."""

    def __init__(self, outline, holes, edge):
        self.poly, self.edge, self.taken = outline, edge, []
        self.holes = [h for h in (hull(h) for h in holes) if len(h) > 2]

    def free(self, quad, taken: bool = True) -> bool:
        q = np.asarray(quad, float)
        m = (q + np.roll(q, -1, 0)) / 2
        pts = np.vstack([q, m])
        if not inside(self.poly, pts).all() or edge_dist(self.poly, pts).min() < self.edge - 1e-6:
            return False
        if any(inside(quad, [p])[0] for p in self.poly):
            return False
        if any(overlap(quad, h) for h in self.holes):
            return False
        return not taken or not any(overlap(quad, t) for t in self.taken)

    def stretch(self, v: float, half: float, lo: float, hi: float, step: float = 0.25):
        """The longest run of u at height v where a lane of this half width lies free."""
        n = int((hi - lo) / step)
        if n < 1:
            return None
        ok = [self.free(((lo + k * step, v - half), (lo + (k + 1) * step, v - half), (lo + (k + 1) * step, v + half), (lo + k * step, v + half)),
                        False) for k in range(n)]
        best, at = (0, 0), None
        for k, o in enumerate([*ok, False]):
            if o and at is None:
                at = k
            elif not o and at is not None:
                if k - at > best[1] - best[0]:
                    best = (at, k)
                at = None
        return (lo + best[0] * step, lo + best[1] * step) if best[1] > best[0] else None


# =====================================================================================================================
# a yard
# =====================================================================================================================

def _sizes(s) -> tuple:
    u = USES[s["use"]]
    a = s["angle"]
    (L, W), w = (u.kerb if a == 0 else u.bay), u.aisle[a]
    depth = W if a == 0 else L * math.sin(rad(a)) + W * math.cos(rad(a))
    return u, L, W, w, depth


def least(s) -> tuple:
    """(m along, m across) the smallest rectangle with one lane and one row for these choices."""
    s = clean(s)
    u, L, W, w, depth = _sizes(s)
    return (2 * EDGE + 2 * (L if s["angle"] == 0 else W / math.sin(rad(s["angle"])) + L * math.cos(rad(s["angle"]))), 2 * EDGE + depth + w)


def _corners(t0: float, t1: float, a: float, L: float, W: float) -> list:
    """A bay between two dividing lines that meet the lane's edge at t0 and t1: corners (along, away from the lane), entrance first."""
    if a == 0:
        return [(t0, 0.0), (t1, 0.0), (t1, W), (t0, W)]
    d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    b = np.array([t1, 0.0])
    w = (t1 - t0) * math.sin(a)
    return [tuple(q) for q in (b + w * n, b, b + L * d, b + w * n + L * d)]


class _Row:
    """One side of a lane: ``put`` turns (along, away) into the own frame."""

    def __init__(self, name, lane, v, side, way, lo, hi, z=0.0):
        self.name, self.lane, self.v, self.side, self.way, self.lo, self.hi, self.z = name, lane, v, side, way, lo, hi, z

    def put(self, p) -> tuple:
        return (self.lo + p[0] if self.way > 0 else self.hi - p[0], self.v + self.side * p[1])

    @property
    def heading(self) -> float:
        return 0.0 if self.way > 0 else math.pi

    @property
    def turn(self) -> float:                # which way one turns into it: + = left
        return self.side * self.way


def _fill_row(room: _Room, r: _Row, s: dict, special: dict, islands: bool) -> tuple:
    """([(corners along / away, t0, t1, what)], [island corners]) along the row; ``special`` = {number in the row: what}."""
    _u, L, W, _w, _d = _sizes(s)
    a = rad(s["angle"])
    out, gaps, t, since, n = [], [], 0.0, 0, 0
    end = r.hi - r.lo
    pitch = L if a == 0 else W / math.sin(a)
    while t < end and len(out) < MOST:
        what = special.get(n, "normal")
        step = pitch * (ACCESSIBLE / W if what == "accessible" and a else 1.0)
        if islands and since == IN_ROW:
            q = _corners(t, t + pitch, a, L, W)
            if room.free([r.put(p) for p in q]):
                gaps.append(q)
            t, since = t + pitch, 0
            continue
        q = _corners(t, t + step, a, L, W)
        if t + step <= end + 1e-6 and room.free([r.put(p) for p in q]):
            out.append((q, t, t + step, what))
            t, since, n = t + step, since + 1, n + 1
        else:
            t, since = t + 0.1, 0
    return out, gaps


def _enter(s) -> tuple:
    return P.BOTH if s["angle"] == 90 else ("forwards",)


def _bays_of(r: _Row, got, s, room, first: int = 1, storey: int = 0, height=None) -> list:
    _u, L, W, _w, _d = _sizes(s)
    a = rad(s["angle"])
    out = []
    for k, (q, _t0, _t1, what) in enumerate(got):
        c = [r.put(p) for p in q]
        x, y = (sum(p[i] for p in c) / 4 for i in (0, 1))
        w = W if what != "accessible" or a == 0 else ACCESSIBLE
        h = P.wrap(r.heading + r.turn * a)
        name = f"{r.name}{k + first}"
        out.append(Bay(P.Slot(name, (x, y, r.z), h, L, w, height, enter=_enter(s), lane=r.lane, title=name), what, storey, tuple(c)))
        room.taken.append(c)
    return out


def _gate_point(poly, at) -> tuple:
    """(point on the outline, the way in) nearest to a place."""
    best = None
    for k in range(len(poly)):
        a, b = np.array(poly[k - 1], float), np.array(poly[k], float)
        d = b - a
        n = float(np.hypot(*d))
        f = float(np.clip((np.asarray(at) - a) @ d / (n * n), 0, 1))
        q = a + f * d
        e = float(np.hypot(*(q - at)))
        if best is None or e < best[0] - 1e-9:
            best = (e, tuple(q), (-d[1] / n, d[0] / n))
    return best[1], best[2]


def _reach(p, n, lines) -> tuple | None:
    """How far from p along n the first of the lanes' middles is met: (metres, which)."""
    best = None
    for i, a, b in lines:
        d = np.array([b[0] - a[0], b[1] - a[1]])
        m = np.array([[n[0], -d[0]], [n[1], -d[1]]])
        if abs(np.linalg.det(m)) < 1e-9:
            continue
        t, f = np.linalg.solve(m, [a[0] - p[0], a[1] - p[1]])
        ln = float(np.hypot(*d))
        if t > 0 and -0.3 / ln <= f <= 1 + 0.3 / ln and (best is None or t < best[0] - 1e-9):
            best = (float(t), i)
    return best


def _aim(poly, holes, p, n, lines):
    """(worth, the way in, (metres, which lane)) from p to the nearest place on a lane, turned at most 70 degrees from straight in."""
    best = None
    p = np.asarray(p, float)
    for i, a, b in lines:
        a, b = np.asarray(a, float), np.asarray(b, float)
        m = max(int(np.hypot(*(b - a)) / 1.0), 1)
        for k in range(m + 1):
            q = a + (b - a) * k / m
            d = float(np.hypot(*(q - p)))
            if d < 1.0:
                continue
            u = (q - p) / d
            c = float(u @ np.asarray(n))
            g = d * (1.6 - 0.6 * c)
            if c < 0.34 or best is not None and g >= best[0] - 1e-6:
                continue
            on = p + u * np.linspace(0.3, d, max(int(d / 0.5), 2))[:, None]
            if not inside(poly, on).all() or any(overlap(band(p + u * 0.1, q, 1.2), h) for h in holes):
                continue
            best = (g, (float(u[0]), float(u[1])), (d, i))
    return best


def yard(spec: dict) -> Plan:
    s = clean(spec)
    own = s["kind"] == "own"
    u, L, W, w, depth = _sizes(s)
    if s["outline"] is None:
        a, b = s["length"] / 2, s["width"] / 2
        poly = [(-a, -b), (a, -b), (a, b), (-a, b)]
    else:
        poly = [tuple(p) for p in s["outline"]]
    A = np.array(poly)
    (u0, v0), (u1, v1) = A.min(0), A.max(0)
    edge = EDGE if not own else 0.15
    room = _Room(poly, s["holes"], edge)
    green = not own and (s["trees"] or s["lamps"])
    H = v1 - v0 - 2 * edge
    one_way = s["angle"] != 90
    n = int((H + 1e-6) // (2 * depth + w))
    rest = H - n * (2 * depth + w)
    single = rest >= depth + w - 1e-6
    if n == 0 and not single:
        raise ParkError(f"Too narrow for {u.title.lower()} here: one row and its lane need {depth + w + 2 * edge:.1f} m, there are {v1 - v0:.1f} m.")
    left = rest - (depth + w if single else 0.0)
    between = min(left / max(n - 1 + single, 1), 3.0) if n + single > 1 else 0.0

    # the lanes past the bays, from the front backwards
    lanes, v = [], v0 + edge
    for k in range(n + single):
        full = k < n
        mid = v + depth + w / 2
        got = room.stretch(mid, w / 2, u0, u1)
        if got and got[1] - got[0] > 2 * W + (0 if n + single == 1 else 2 * u.cross):
            lanes.append({"v": mid, "lo": got[0], "hi": got[1], "sides": (-1, 1) if full else (-1,), "k": k})
        v = mid + w / 2 + (depth if full else 0.0) + between
    if not lanes:
        raise ParkError("No lane fits in this outline.")
    c = u.cross
    cross = []                                             # the lanes that join them at both ends
    for a, b in zip(lanes[:-1], lanes[1:]):
        for end in ("left", "right"):
            x = max(a["lo"], b["lo"]) + c / 2 if end == "left" else min(a["hi"], b["hi"]) - c / 2
            if room.free(band((x, a["v"]), (x, b["v"]), c / 2), False) and min(a["hi"], b["hi"]) - max(a["lo"], b["lo"]) > 2 * c:
                cross.append({"x": x, "a": a, "b": b, "end": end})
    notes = []
    keep = [lanes[0]]                                      # what hangs together
    for a, b in zip(lanes[:-1], lanes[1:]):
        if a is not keep[-1] or not any(q["a"] is a for q in cross):
            notes.append("A part of it cannot be reached and stays empty.")
            break
        keep.append(b)
    lanes, cross = keep, [q for q in cross if any(q["b"] is x for x in keep)]
    for ln in lanes:
        ln["id"] = f"lane {lanes.index(ln) + 1}"
        ln["way"] = 1 if not one_way or lanes.index(ln) % 2 == 0 else -1
        ends = {e: [q["x"] for q in cross if q["end"] == e and (q["a"] is ln or q["b"] is ln)] for e in ("left", "right")}
        ln["from"] = min(ends["left"]) if ends["left"] else ln["lo"] + 0.5
        ln["to"] = max(ends["right"]) if ends["right"] else ln["hi"] - 0.5
        if len(lanes) == 1:
            ln["from"], ln["to"] = ln["lo"], ln["hi"]
        room.taken.append(((ln["lo"], ln["v"] - w / 2), (ln["hi"], ln["v"] - w / 2), (ln["hi"], ln["v"] + w / 2), (ln["lo"], ln["v"] + w / 2)))
    for q in cross:
        room.taken.append(band((q["x"], q["a"]["v"] - w / 2), (q["x"], q["b"]["v"] + w / 2), c / 2))

    # the way in, and out
    lines = [(ln["id"], (ln["from"], ln["v"]), (ln["to"], ln["v"])) for ln in lanes]
    lines += [(f"cross {k + 1}", (q["x"], q["a"]["v"]), (q["x"], q["b"]["v"])) for k, q in enumerate(cross)]
    first = lanes[0]
    lefts = [q["x"] for q in cross if q["end"] == "left" and q["a"] is first]
    if s["gate"] is not None:
        p, inn = _gate_point(poly, s["gate"])
        g = np.array(p)
        for i, a, b in lines:                              # a lane's own end nearby: straight into it
            d = np.array(b) - np.array(a)
            d = d / np.hypot(*d)
            if abs(d @ np.array(inn)) > 0.98 and abs(d[0] * (g - a)[1] - d[1] * (g - a)[0]) < c:
                g = g - (d[0] * (g - a)[1] - d[1] * (g - a)[0]) * np.array([-d[1], d[0]])
                break
        p, inn = _gate_point(poly, g)
    elif len(lanes) == 1 or not lefts:
        p, inn = _gate_point(poly, (first["lo"], first["v"]))
        if abs(inn[0]) < 0.5:
            p, inn = (first["lo"], first["v"]), (1.0, 0.0)
    else:
        p, inn = _down_to(poly, lefts[0], first["v"]), (0.0, 1.0)
    met = _reach((p[0] - 0.01 * inn[0], p[1] - 0.01 * inn[1]), inn, lines)
    along_it = [ln for ln in lanes if abs(inn[1]) < 0.05 and abs(p[1] - ln["v"]) < 0.3]
    if along_it:
        ln = along_it[0]
        met = (abs((ln["from"] if inn[0] > 0 else ln["to"]) - p[0]) + 0.02, ln["id"])
        if one_way and len(lanes) == 1:
            ln["way"] = 1 if inn[0] > 0 else -1
    if met is None:                                        # not straight ahead: at an angle, to the nearest lane one can get to
        tries = [(p, inn)]
        if s["gate"] is None:
            tries += [((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f), _gate_point(poly, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))[1])
                      for a, b in zip(poly, poly[1:] + poly[:1]) for f in (0.25, 0.5, 0.75)]
        got = [(q[0], a, q[1], q[2]) for a, n_ in tries for q in [_aim(poly, room.holes, a, n_, lines)] if q]
        if got:
            _g, p, inn, met = min(got, key=lambda q: round(q[0], 6))
    if met is None:
        raise ParkError("No way in from there: the lanes cannot be reached straight from that place on the edge.")
    square = max(abs(inn[0]), abs(inn[1])) > 0.98
    barriers = s["barriers"] and not own and s["use"] in ("car", "van") and met[0] > 6.0 and not along_it and square
    half = (c + 1.6) / 2 if barriers else max(c / 2, w / 2) if not along_it else w / 2
    hit = (p[0] + inn[0] * met[0], p[1] + inn[1] * met[0])
    far = (p[0] - inn[0] * OUT, p[1] - inn[1] * OUT)
    if any(overlap(band(p, hit, half - 0.3), h) for h in room.holes):
        raise ParkError("Something stands in the way in: take another place on the edge.")
    room.taken.append(band(p, hit, half))
    gate = {"at": tuple(map(float, p)), "in": tuple(map(float, inn)), "half": float(half), "barriers": barriers, "hit": hit}
    exits = []
    if one_way and len(lanes) == 1 and along_it:           # out at the far end
        ln = lanes[0]
        x = ln["hi"] if ln["way"] > 0 else ln["lo"]
        q, o = _gate_point(poly, (x, ln["v"]))
        if abs(o[0]) > 0.9 and abs(q[1] - ln["v"]) < 0.3:
            exits.append((q, o))
            gate["out"] = {"at": tuple(map(float, q)), "in": tuple(map(float, o)), "half": w / 2}
        else:
            notes.append("A one-way lane without a way out at its far end: drive out the way you came.")

    # the bays
    rows = []
    for ln in lanes:
        for side in ln["sides"]:
            rows.append(_Row("ABCDEFGHJKLMNPQRSTUVWXYZ"[len(rows) % 24] * (1 + len(rows) // 24), ln["id"], ln["v"] + side * w / 2, side,
                             ln["way"], ln["lo"], ln["hi"]))
    if green:                                              # room for the islands at the rows' ends
        ends = [band((q["x"] + e * (c / 2 + ISLAND / 2 + 0.1), q[k]["v"] + sd * w / 2), (q["x"] + e * (c / 2 + ISLAND / 2 + 0.1), q[k]["v"] + sd * (w / 2 + depth)),
                     ISLAND / 2) for q in cross for k in ("a", "b") for sd in (-1, 1) for e in (-1, 1)] if s["angle"] == 90 else []
    else:
        ends = []
    near = min(rows, key=lambda r: abs(r.v - hit[1]) + (0 if r.side * inn[1] <= 0 else 0.5) + (100 if r.lane != lanes[0]["id"] and met[1] == lanes[0]["id"] else 0))
    order = [near] + [r for r in rows if r is not near]
    # along a kerb an accessible bay is 3 m wide: it would stand out into the lane, so none there
    want = {"accessible": s["accessible"] if s["use"] in ("car", "van") and s["angle"] else 0, "charging": s["charging"]}
    plan = Plan(s, tuple(poly), P.Site(), [], gate=gate, notes=notes)
    keep_free = [e for e in ends if room.free(e)]
    room.taken += keep_free
    by_row, islands = {}, list(keep_free)
    for r in order:
        got, gaps = _fill_row(room, r, s, {}, green and s["use"] == "car" and s["trees"])
        todo = ["accessible"] * want["accessible"] + ["charging"] * want["charging"]
        if todo and got:
            start = abs(r.put((got[0][1], 0))[0] - hit[0]) <= abs(r.put((got[-1][2], 0))[0] - hit[0])
            for m in range(len(got), 0, -1):               # wider bays: fewer fit
                sp = {(k if start else m - 1 - k): x for k, x in enumerate(todo[:m])}
                got2, gaps2 = _fill_row(room, r, s, sp, green and s["use"] == "car" and s["trees"])
                if len(got2) >= m:
                    got, gaps = got2, gaps2
                    break
            for g in got:
                if g[3] != "normal":
                    want[g[3]] -= 1
        by_row[r.name] = (r, got, gaps)
        plan.bays += _bays_of(r, got, s, room)
        gaps = [[r.put(p) for p in q] for q in gaps]
        room.taken += gaps
        islands += gaps
    if not plan.bays:
        raise ParkError(f"No bay for {u.title.lower()} fits here.")
    if len(plan.bays) >= MOST:
        plan.notes.append(f"More than {MOST} bays: the rest was left out.")
    if want["accessible"] > 0 and s["use"] in ("car", "van"):
        plan.notes.append(f"{want['accessible']} accessible bays found no place.")
    plan.bays.sort(key=lambda b: (len(b.slot.id.rstrip("0123456789")), b.slot.id.rstrip("0123456789"), int(b.slot.id.lstrip("ABCDEFGHJKLMNPQRSTUVWXYZ"))))
    # what is written down for the planner
    out = [P.Lane(ln["id"], [(ln["from"], ln["v"], 0), (ln["to"], ln["v"], 0)][::ln["way"]], w, u.height if own else None, one_way=one_way, open=True)
           for ln in lanes]
    out += [P.Lane(f"cross {k + 1}", [(q["x"], q["a"]["v"], 0), (q["x"], q["b"]["v"], 0)], c, one_way=False, open=True) for k, q in enumerate(cross)]
    if barriers and lefts and abs(p[0] - lefts[0]) < 0.3 and met[1] == lanes[0]["id"]:
        out[0] = _longer(out[0], -GATE_OFF)
    out += _ways_in(gate, far, hit, c, bool(lefts))
    for q, o in exits:
        ln = lanes[0]
        e = (ln["to"], ln["v"]) if ln["way"] > 0 else (ln["from"], ln["v"])
        out.append(P.Lane("way out", [(*e, 0), (q[0] - o[0] * OUT, q[1] - o[1] * OUT, 0)], w, one_way=True, open=True))
    plan.aisles = [(q.id, q.points[0], q.points[-1], q.width, q.one_way) for q in out]
    out += corners(out, c / 2 + 0.5)
    if green:
        islands += _row_ends(by_row, room, s)
        _plant(plan, islands, s)
    _paint(plan, by_row, s)
    if not own:
        _bay_things(plan)
    plan.site = P.Site(s["name"] or "car park", [b.slot for b in plan.bays], out, (), _blocks(plan, room, poly))
    return plan


def _down_to(poly, x: float, v: float) -> tuple:
    """Where the outline is met going back from (x, v) towards the front."""
    ys = []
    for k in range(len(poly)):
        a, b = poly[k - 1], poly[k]
        if (a[0] > x) != (b[0] > x):
            ys.append(a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0]))
    below = [y for y in ys if y < v]
    return (x, max(below) if below else v)


def _longer(ln: P.Lane, by: float) -> P.Lane:
    """A lane along u begun so much earlier on its left."""
    k = min(range(len(ln.points)), key=lambda k: ln.points[k][0])
    pts = list(ln.points)
    pts[k] = (pts[k][0] + by, *pts[k][1:])
    return replace(ln, points=tuple(pts))


def _ways_in(gate, far, hit, c, on: bool = False) -> list:
    """The lanes of the way in: one for both ways, or one each side of the island. ``on``: a lane goes on straight ahead past the first."""
    if not gate["barriers"]:
        return [P.Lane("way in", [(*far, 0), (*hit, 0)], min(2 * gate["half"], c), one_way=False, open=True)]
    ix, iy = gate["in"]
    out = []
    for name, side in (("in", 1), ("out", -1)):             # one drives on the right
        rx, ry = iy * GATE_OFF * side, -ix * GATE_OFF * side
        pts = [(far[0] + rx, far[1] + ry, 0), (hit[0] + rx, hit[1] + ry, 0)]
        out.append(P.Lane(f"way {name}", pts[::side], c / 2, one_way=True, open=True))
        if on:
            pts = [pts[1], (hit[0] + ix * 6.0, hit[1] + iy * 6.0, 0)]
            out.append(P.Lane(f"way {name}, on", pts[::side], c / 2, one_way=True, open=True))
    return out


def corners(lanes, q: float) -> list:
    """Where two painted lanes meet square: a short lane across the corner, so that one turns close by and not over what stands there."""
    out = []
    flat = [ln for ln in lanes if ln.open and len(ln.points) == 2 and abs(ln.points[0][2] - ln.points[1][2]) < 0.01 and ", on" not in ln.id]
    for i, a in enumerate(flat):
        for b in flat[i + 1:]:
            if abs(a.points[0][2] - b.points[0][2]) > 0.01:
                continue
            (p, p2), (o, o2) = (np.array(a.points)[:, :2], np.array(b.points)[:, :2])
            la, lb = float(np.hypot(*(p2 - p))), float(np.hypot(*(o2 - o)))
            if la < q or lb < q:
                continue
            da, db = (p2 - p) / la, (o2 - o) / lb
            if abs(da @ db) > 0.2:
                continue
            t, u = np.linalg.solve(np.array([[da[0], -db[0]], [da[1], -db[1]]]), o - p)
            if not (-0.3 < t < la + 0.3 and -0.3 < u < lb + 0.3):
                continue
            x, z = p + da * t, a.points[0][2]
            for ea, ra in ((1, la - t), (-1, t)):
                for eb, rb in ((1, lb - u), (-1, u)):
                    if min(ra, rb) < q + 0.2:
                        continue
                    go = (not a.one_way or ea < 0) and (not b.one_way or eb > 0)       # in along a, out along b
                    back = (not b.one_way or eb < 0) and (not a.one_way or ea > 0)
                    if go or back:
                        pts = [(*map(float, x + da * ea * q), z), (*map(float, x + db * eb * q), z)]
                        h = [v for v in (a.height, b.height) if v is not None]
                        out.append(P.Lane(f"corner {a.id} {b.id} {'+-'[ea < 0]}{'+-'[eb < 0]}", pts if go else pts[::-1], min(a.width, b.width),
                                          min(h) if h else None, one_way=not (go and back), open=True))
    return out


def _row_ends(by_row, room, s) -> list:
    """Islands beside the first and the last bay of every run, where there is room."""
    _u, L, W, _w, _d = _sizes(s)
    a = rad(s["angle"])
    out = []
    for r, got, _g in by_row.values():
        for k, (_q, t0, t1, _what) in enumerate(got):
            for free, lo, hi in ((k == 0 or got[k - 1][2] < t0 - 0.01, t0 - ISLAND, t0), (k == len(got) - 1 or got[k + 1][1] > t1 + 0.01, t1, t1 + ISLAND)):
                q = [r.put(p) for p in _corners(lo, hi, a, L if a else ISLAND, W)]
                if free and room.free(q):
                    room.taken.append(q)
                    out.append(q)
    return out


def _plant(plan: Plan, islands: list, s: dict) -> None:
    rng = random.Random(f"{s['id']} islands")
    n_lamp = 0
    for k, q in enumerate(sorted(islands, key=lambda q: (round(q[0][0], 2), round(q[0][1], 2)))):
        p = np.array(q)
        plan.islands.append([tuple(v) for v in _inset(p, 0.12)])
        a, b = (p[0] + p[1]) / 2, (p[2] + p[3]) / 2           # from the lane to the far end
        run = float(np.hypot(*(b - a)))
        m = max(1, int(run // 7))
        for j in range(m):
            at = a + (b - a) * ((j + 0.5) / m if m > 1 else 0.62)
            if s["lamps"] and (k + j) % 2 == 0:
                plan.posts.append((float(at[0]), float(at[1]), 0.0, 6.0 if s["use"] in ("car", "van") else 9.0, (0.0, math.pi)))
                n_lamp += 1
            elif s["trees"]:
                plan.plants.append(("tree", float(at[0]), float(at[1]), KERB, rng.uniform(0, 2 * math.pi), rng.uniform(0.42, 0.62)))
        if s["trees"]:
            for j in range(max(2, int(run // 1.6))):
                at = a + (b - a) * ((j + 0.6) / (max(2, int(run // 1.6)) + 0.4)) + np.array([rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12)])
                plan.plants.append(("bush", float(at[0]), float(at[1]), KERB, rng.uniform(0, 2 * math.pi), rng.uniform(0.32, 0.48)))
    if s["lamps"] and not n_lamp and plan.bays:
        b = plan.bays[len(plan.bays) // 2]
        c = np.array(b.corners)
        d = c[2] - c[1]
        at = c[2] + d / np.hypot(*d) * 0.25
        if inside(plan.outline, [at])[0]:
            plan.posts.append((float(at[0]), float(at[1]), 0.0, 6.0, (b.slot.heading + math.pi,)))


def _inset(p, d: float) -> np.ndarray:
    """A convex outline a little smaller."""
    p = np.asarray(p, float)
    if area(p) < 0:
        p = p[::-1]
    n = len(p)
    out = []
    for i in range(n):
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        u, v = (b - a) / np.hypot(*(b - a)), (c - b) / np.hypot(*(c - b))
        nu, nv = np.array([-u[1], u[0]]), np.array([-v[1], v[0]])
        out.append(b + d * (nu + nv) / (1 + nu @ nv))
    return np.array(out)


# ---- paint ---------------------------------------------------------------------------------------------------------

LINE = 0.10


def _line(plan, a, b, kind="white", z=0.0, w=LINE) -> None:
    plan.paint.append((kind, band(a, b, w / 2), z))


def _paint(plan: Plan, by_row, s, storey: int = 0) -> None:
    _u, L, W, w, _d = _sizes(s)
    a = rad(s["angle"])
    for r, got, _g in by_row.values():
        last = None
        for q, t0, t1, what in got:
            c = [r.put(p) for p in q]
            if a == 0:                                     # along a kerb: a corner mark at each end and the edge
                _line(plan, c[0], c[1], z=r.z)
                for p, e in ((c[0], c[3]), (c[1], c[2])):
                    if last is None or math.dist(last, p) > 0.05:
                        _line(plan, p, e, z=r.z)
                    last = p
            else:
                lo, hi = [r.put(p) for p in ((t0, 0.0), (t0 + L * math.cos(a), L * math.sin(a)))], (c[1], c[2])
                lo[1] = tuple(np.array(lo[0]) + np.array(c[2]) - np.array(c[1]))
                if last is None or abs(last - t0) > 0.02:
                    _line(plan, *lo, z=r.z)
                _line(plan, *hi, z=r.z)
                last = t1
            if what != "normal":
                plan.paint.append((what, tuple(c), r.z))
    if storey == 0 and s["arrows"]:
        for i, p, q, wide, one in plan.aisles:
            arrows(plan, i, p, q, wide, one, s)


def arrows(plan, i, p, q, wide, one, s) -> None:
    p, q = np.array(p, float), np.array(q, float)
    n = float(np.hypot(*(q - p)[:2]))
    if n < 7 or i.startswith("cross") and n < 12 or i.startswith("corner"):
        return
    d = (q - p) / n
    side = np.array([d[1], -d[0], 0.0])
    m = max(1, int(n // 22))
    for k in range(m):
        at = p + d * n * (k + 0.5) / m if not i.startswith("way") else np.array([*plan.gate["at"], 0.0]) + 1.9 * np.array([*plan.gate["in"], 0.0])
        if i.startswith("way"):                            # one, just inside
            if not one or "on" in i or k:
                continue
            at = p + d * float((at - p) @ d)
        size = 1.0 if s["use"] in ("car", "van") else 1.7
        if one:
            plan.paint.append(("arrow", (tuple(at[:2]), float(math.atan2(d[1], d[0])), size), float(at[2])))
        elif i.startswith(("lane", "floor")):
            for e in (1, -1):
                plan.paint.append(("arrow", (tuple((at + side * e * wide / 4)[:2]), float(math.atan2(e * d[1], e * d[0])), size), float(at[2])))


def _bay_things(plan: Plan) -> None:
    """Signs and charging posts behind the bays, where nobody drives."""
    for b in plan.bays:
        if b.what == "normal":
            continue
        c = np.array(b.corners)
        d = (c[2] - c[1]) / np.hypot(*(c[2] - c[1]))
        at = (c[2] + c[3]) / 2 + d * 0.22
        (plan.signs if b.what == "accessible" else plan.chargers).append((float(at[0]), float(at[1]), b.slot.at[2], math.atan2(-d[1], -d[0])))


def _blocks(plan: Plan, room: _Room, poly) -> list:
    out = []
    for k, h in enumerate(room.holes):
        out.append(P.Block(f"thing {k + 1}", h, 0.0, 3.0))
    if plan.spec["kind"] == "own":
        return out
    for k, (a, b) in enumerate(kerb_line(plan)):
        out += P.kerb(f"kerb {k + 1}", (a, b), 0.15, KERB)
    out += [P.Block(f"island {k + 1}", q, 0.0, KERB) for k, q in enumerate(plan.islands)]
    out += [P.post(f"lamp {k + 1}", p[0], p[1], 0.2, p[3]) for k, p in enumerate(plan.posts)]
    out += [P.post(f"tree {k + 1}", p[1], p[2], 0.25, 3.0) for k, p in enumerate(q for q in plan.plants if q[0] == "tree")]
    out += [P.post(f"charging post {k + 1}", p[0], p[1], 0.25, 1.5) for k, p in enumerate(plan.chargers)]
    out += [P.post(f"sign {k + 1}", p[0], p[1], 0.08, 2.2) for k, p in enumerate(plan.signs)]
    if plan.gate["barriers"]:
        out.append(P.Block("gate island", gate_island(plan.gate), 0.0, KERB))
        out += [P.post(f"barrier {k + 1}", *p[:2], 0.35, 1.1) for k, p in enumerate(barrier_posts(plan.gate))]
    return out


def kerb_line(plan: Plan) -> list:
    """The outline's stretches with a kerb: all of it but the ways in and out."""
    gaps = [plan.gate] + ([plan.gate["out"]] if "out" in plan.gate else [])
    out, poly = [], plan.outline
    for k in range(len(poly)):
        a, b = np.array(poly[k - 1], float), np.array(poly[k], float)
        n = float(np.hypot(*(b - a)))
        d = (b - a) / n
        cut = []
        for g in gaps:
            p = np.array(g["at"]) - a
            if abs(d[0] * p[1] - d[1] * p[0]) < 0.05 and -0.05 < p @ d < n + 0.05:
                cut.append((float(p @ d) - g["half"], float(p @ d) + g["half"]))
        s = 0.0
        for lo, hi in sorted(cut):
            if lo - s > 0.05:
                out.append((tuple(a + d * s), tuple(a + d * lo)))
            s = max(s, hi)
        if n - s > 0.05:
            out.append((tuple(a + d * s), tuple(b)))
    return out


def gate_island(g) -> list:
    (x, y), (ix, iy) = g["at"], g["in"]
    return [tuple(q) for q in band((x + ix * 0.4, y + iy * 0.4), (x + ix * 4.0, y + iy * 4.0), 0.3)]


def barrier_posts(g) -> list:
    """(x, y, the way its arm points): one for in, one for out, both on the island."""
    (x, y), (ix, iy) = g["at"], g["in"]
    a = math.atan2(iy, ix)
    return [(x + ix * 1.6, y + iy * 1.6, a - math.pi / 2), (x + ix * 2.8, y + iy * 2.8, a + math.pi / 2)]


# =====================================================================================================================
# a multi-storey
# =====================================================================================================================

def groups_of(s) -> int:
    """How many groups of three bays stand along a lane, from the length."""
    per = GROUP * USES["car"].bay[1] + COLUMN
    return max(4 if s["ramp"] == "straight" else 2, int((s["length"] - 2 * (6.0 + BESIDE) - COLUMN + 1e-6) // per))


def rise(run: float, height: float) -> list:
    """[(metres along, height)] of a ramp: half the slope at both ends."""
    g = height / (run - EASE)
    return [(0.0, 0.0), (EASE, EASE * g / 2), (run - EASE, height - EASE * g / 2), (run, height)]


def storeys(spec: dict) -> Plan:
    s = clean(spec)
    u, L, W, w, depth = _sizes(s)
    per, ng, nm, nf = GROUP * W + COLUMN, groups_of(s), s["modules"], s["floors"]
    if s["ramp"] == "round" and nm < 2:
        raise ParkError("Round ramps join two lanes: this needs at least two lanes side by side.")
    c = u.cross
    half_u = (ng * per + COLUMN) / 2 + BESIDE + c
    strip = 2 * RAMP_W + 0.9 if s["ramp"] == "straight" else 0.0
    v0 = -(nm * MODULE + strip) / 2
    mids = [v0 + (k + 0.5) * MODULE for k in range(nm)]
    v1 = v0 + nm * MODULE
    xl, xr = -half_u + c / 2, half_u - c / 2
    poly = ((-half_u, v0), (half_u, v0), (half_u, v1 + strip), (-half_u, v1 + strip))
    gate = {"at": (xl, v0), "in": (0.0, 1.0), "half": (c + 1.6) / 2 if s["barriers"] else c / 2, "barriers": s["barriers"], "hit": (xl, mids[0])}
    gate["half"] = min(gate["half"], c / 2 + 0.75)
    plan = Plan(s, poly, P.Site(), [], gate=gate)
    b = plan.build = {"half_u": half_u, "v0": v0, "v1": v1, "strip": strip, "mids": mids, "xl": xl, "xr": xr, "floors": nf, "columns": [],
                      "ramps": [], "storey": STOREY, "holes": [], "links": []}
    lanes, blocks = [], []
    lo = -half_u + c + BESIDE
    bc = SET_BACK + COLUMN / 2
    for g in range(ng + 1):
        x = lo + g * per + COLUMN / 2
        for m in mids:
            for e in (-1, 1):
                b["columns"].append((x, m + e * (w / 2 + bc + 0.35)))
        b["columns"] += [(x, v0 + 0.2)] + [(x, v1 - 0.2)]
    want = {"accessible": s["accessible"], "charging": s["charging"]}
    for f in range(nf):
        z = f * STOREY
        roof = f == nf - 1
        tall = None if roof else CLEAR
        for k, m in enumerate(mids):
            i = f"floor {f} lane {k + 1}"
            x0 = xl - GATE_OFF if f == 0 and k == 0 and s["barriers"] else xl
            lanes.append(P.Lane(i, [(x0, m, z), (xr, m, z)], w, tall, one_way=False, open=True))
            for e in (-1, 1):
                letter = "ABCDEFGH"[2 * k + (e > 0)]
                r = _Row(f"{f}{letter}", i, m + e * w / 2, e, 1, lo, half_u - c, z)
                n = 0
                got = []
                for g in range(ng):
                    t = g * per + COLUMN
                    q, left = [], GROUP * W
                    while left > W - 1e-6:
                        what = "normal"
                        if f == 0 and k == 0 and e < 0:
                            if want["accessible"] and len(q) == 0:            # two wide ones take a group
                                q = [("accessible", ACCESSIBLE)] * min(2, want["accessible"])
                                want["accessible"] -= len(q)
                                left -= len(q) * ACCESSIBLE
                                continue
                            if want["charging"] and not want["accessible"]:
                                what = "charging"
                                want["charging"] -= 1
                        q.append((what, W))
                        left -= W
                    for what, wide in q:
                        got.append((_corners(t, t + wide, math.pi / 2, L, wide), t, t + wide, what))
                        t += wide
                        n += 1
                for j, (q, _a, _b, what) in enumerate(got):
                    cs = [r.put(p) for p in q]
                    x, y = (sum(p[h] for p in cs) / 4 for h in (0, 1))
                    name = f"{r.name}{j + 1}"
                    plan.bays.append(Bay(P.Slot(name, (x, y, z), P.wrap(e * math.pi / 2), L, ACCESSIBLE if what == "accessible" else W, tall, lane=i,
                                                title=name), what, f, tuple(cs)))
                _paint(plan, {r.name: (r, got, [])}, s, 1)
            if not roof:
                plan.tubes += [(lo + (g + 0.5) * per, m + e * 1.4, z + STOREY - PLATE - 0.08) for g in range(ng) for e in (-1, 1)]
        top = v1 + strip / 2 if strip else mids[-1]
        for i, x in (("left", xl), ("right", xr)):
            a, e = mids[0], mids[-1]
            if strip:
                e = v1 + 0.45 + 1.5 * RAMP_W
            if e - a > 0.1:
                lanes.append(P.Lane(f"floor {f} {i}", [(x, a, z), (x, e, z)], c, tall, one_way=False, open=True))
            if not roof:
                plan.tubes += [(x, a + (top - a) * q, z + STOREY - PLATE - 0.08) for q in (0.1, 0.5, 0.9)]
    lanes += [replace(q, height=CLEAR) for q in _ways_in(gate, (xl, v0 - OUT), gate["hit"], c, nm > 1 or bool(strip))]
    for f in range(nf - 1):
        z = f * STOREY
        if s["ramp"] == "straight":
            a, e = -half_u + c + LANDING, half_u - c - LANDING
            run = min(e - a, STOREY / SLOPE + EASE + 0.6)
            e = a + run
            if (STOREY / (run - EASE)) > SLOPE + 0.005:
                raise ParkError("Too short for a ramp.")
            for name, k in (("up", 1.5), ("down", 0.5)):   # the outer one goes up: one drives on the right
                y = v1 + 0.45 + k * RAMP_W
                mid = [(a + t, y, z + h) for t, h in rise(run, STOREY)]
                foot, head = f"{name} {f + 1} foot", f"{name} {f + 1} head"
                pre = P.Lane(foot, [(xl, y, z), mid[0]], RAMP_W, CLEAR, one_way=True, open=True)
                post = P.Lane(head, [mid[-1], (xr, y, z + STOREY)], RAMP_W, CLEAR if f + 1 < nf - 1 else None, one_way=True, open=True)
                r = P.Lane(f"{name} {f + 1}", mid, RAMP_W - 0.1, CLEAR, one_way=True)
                got = (pre, r, post)
                lanes += got if name == "up" else [replace(q, points=q.points[::-1]) for q in got]
            b["ramps"].append({"kind": "straight", "line": [(a + t, v1 + 0.45 + RAMP_W, z + h) for t, h in rise(run, STOREY)], "half": RAMP_W + 0.05})
            b["hole"] = (a, e, v1 + 0.3, v1 + strip - 0.05)
        else:
            m, y0 = MODULE / 2, mids[0]
            run = math.pi * m
            h = np.array(rise(run, STOREY))
            for name, side in (("up", 1), ("down", -1)):
                x = side * (half_u + 1.0)
                th = np.linspace(0, math.pi, 25)
                arc = [(x + side * m * math.sin(t), y0 + m - m * math.cos(t), z + float(np.interp(t * m, h[:, 0], h[:, 1]))) for t in th]
                if name == "down":                         # in from the second lane a storey up, out into the first
                    arc = [(p[0], 2 * (y0 + m) - p[1], p[2]) for p in arc][::-1]
                ends = (arc[0], arc[-1])
                xe = xr if side > 0 else xl
                lanes.append(P.Lane(f"{name} {f + 1} foot", [(xe, ends[0][1], ends[0][2]), ends[0]], TURN_W, CLEAR, one_way=True, open=True))
                lanes.append(P.Lane(f"{name} {f + 1}", arc, TURN_W - 0.1, CLEAR, one_way=True))
                lanes.append(P.Lane(f"{name} {f + 1} head", [ends[1], (xe, ends[1][1], ends[1][2])], TURN_W, CLEAR if f + 1 < nf - 1 else None,
                                    one_way=True, open=True))
                b["ramps"].append({"kind": "round", "line": arc, "half": TURN_W / 2 + 0.05})
                b["links"] += [(side, ends[0][1], round(ends[0][2] / STOREY)), (side, ends[1][1], round(ends[1][2] / STOREY))]
    plan.aisles = [(q.id, q.points[0], q.points[-1], q.width, q.one_way) for q in lanes if not q.id.startswith(("up", "down"))]
    if s["arrows"]:
        for q in plan.aisles:
            arrows(plan, *q, s)
    lanes += corners(lanes, c / 2 + 0.5)
    top = (nf - 1) * STOREY
    if s["lamps"]:
        k = len(b["columns"]) // (ng + 1)
        for g in range(0, ng + 1, 2):
            for m, v in enumerate(mids[:-1]):
                plan.posts.append((b["columns"][g * k][0], v + MODULE / 2, top, 5.0, (math.pi / 2, -math.pi / 2)))
            if nm == 1:
                plan.posts.append((b["columns"][g * k][0], v0 + 0.3, top, 5.0, (math.pi / 2,)))
    ground = P.Floor("ground", ((-half_u - 60, v0 - 60), (half_u + 60, v0 - 60), (half_u + 60, v1 + strip + 60), (-half_u - 60, v1 + strip + 60)))
    floors = [ground] + [P.Floor(f"floor {f}", floor_outline(b, f, 2.0), f * STOREY) for f in range(1, nf)]
    for f in range(nf - 1):
        z = f * STOREY
        blocks += [P.post(f"column {f} {k + 1}", x, y, COLUMN, STOREY - PLATE, z) for k, (x, y) in enumerate(b["columns"])]
    for f in range(nf):
        for k, (p, q) in enumerate(parapets(plan, f)):
            blocks += P.wall(f"parapet {f} {k + 1}", (p, q), 0.18, 1.0, f * STOREY)
    for f in range(1, nf):
        blocks.append(P.Block(f"plate {f}", floor_outline(b, f), f * STOREY - PLATE, f * STOREY - 0.01))
    if gate["barriers"]:
        blocks.append(P.Block("gate island", gate_island(gate), 0.0, KERB))
        blocks += [P.post(f"barrier {k + 1}", *p[:2], 0.35, 1.1) for k, p in enumerate(barrier_posts(gate))]
    plan.site = P.Site(s["name"] or "multi-storey", [q.slot for q in plan.bays], lanes, (), blocks, floors)
    return plan


def floor_outline(b, f: int, on: float = 0.0) -> tuple:
    """A storey's floor: the whole rectangle without the ramps' opening, bridges to round ramps with it. ``on`` = so much further over the
    ramps' ends: where a vehicle stands with its wheels just off a ramp, its tail is still over it."""
    hu, v0, v1, st = b["half_u"], b["v0"], b["v1"], b["strip"]
    if st:
        a, e, lo, _hi = b["hole"]
        a, e = a + on, e - on
        return ((-hu, v0), (hu, v0), (hu, v1 + st), (e, v1 + st), (e, lo), (a, lo), (a, v1 + st), (-hu, v1 + st))
    out = []
    for side, ys in ((1, sorted({y for q, y, k in b["links"] if q > 0 and k == f})), (-1, sorted({y for q, y, k in b["links"] if q < 0 and k == f}, reverse=True))):
        out.append((side * hu, v0 if side > 0 else v1))
        for y in ys:
            h = side * TURN_W / 2
            out += [(side * hu, y - h), (side * (hu + 1.0 + on), y - h), (side * (hu + 1.0 + on), y + h), (side * hu, y + h)]
        out.append((side * hu, v1 if side > 0 else v0))
    return tuple(out)


def parapets(plan: Plan, f: int) -> list:
    """The stretches with a wall round a storey: not where one drives through."""
    b = plan.build
    hu, v0, v1, st = b["half_u"] - 0.09, b["v0"] + 0.09, b["v1"] - 0.09, b["strip"]
    out = []

    def run(p, q, gaps):
        d = np.subtract(q, p)
        n = float(np.hypot(*d))
        s = 0.0
        for lo, hi in sorted(gaps):
            if lo - s > 0.05:
                out.append((tuple(p + d * s / n), tuple(p + d * lo / n)))
            s = max(s, hi)
        if n - s > 0.05:
            out.append((tuple(p + d * s / n), tuple(q)))
    top = v1 + st
    g = plan.gate
    run((-hu, v0), (hu, v0), [(g["at"][0] - g["half"] + hu, g["at"][0] + g["half"] + hu)] if f == 0 else [])
    for side in (-1, 1):
        links = [(y - TURN_W / 2 - v0, y + TURN_W / 2 - v0) for q, y, k in b["links"] if q == side and k == f]
        run((side * hu, v0), (side * hu, top), links)
    if st:
        a, e, lo, _hi = b["hole"]
        if f:
            run((-hu, top), (a, top), [])
            run((e, top), (hu, top), [])
            run((a, lo - 0.09), (e, lo - 0.09), [])
        else:
            run((-hu, top), (hu, top), [])
            run((a + EASE, lo - 0.09), (e, lo - 0.09), [])
    else:
        run((-hu, top), (hu, top), [])
    return out


# =====================================================================================================================
# all of it
# =====================================================================================================================

def plan(spec: dict | None = None, **more) -> Plan:
    s = clean(spec, **more)
    return storeys(s) if s["kind"] == "storeys" else yard(s)


def on_plane(site: P.Site, m) -> P.Site:
    """The places of a surface that lies anywhere: ``m`` = 4 x 4, its own frame -> the world. What is in the way stays upright."""
    m = np.asarray(m, float)
    if m[2, 2] < math.cos(rad(20)):
        raise ParkError("This surface is too steep to park on.")

    def at(p):
        q = m[:3, :3] @ np.array([p[0], p[1], p[2] if len(p) > 2 else 0.0]) + m[:3, 3]
        return tuple(float(v) for v in q)

    def dirn(h):
        d = m[:3, :3] @ np.array([math.cos(h), math.sin(h), 0.0])
        return math.atan2(d[1], d[0]), math.atan2(d[2], math.hypot(d[0], d[1]))
    blocks = []
    for b in site.blocks:
        q = [at((*p, 0.0)) for p in b.outline]
        blocks.append(replace(b, outline=tuple(p[:2] for p in q), z0=min(p[2] for p in q) + b.z0, z1=max(p[2] for p in q) + b.z1))
    slots = []
    for q in site.slots:
        h, slope = dirn(q.heading)
        slots.append(replace(q, at=at(q.at), heading=h, slope=slope))
    return replace(site, slots=tuple(slots), lanes=tuple(replace(q, points=tuple(at(p) for p in q.points)) for q in site.lanes), blocks=tuple(blocks),
                   floors=())


def standing(p: Plan, share: float | None = None, seed: int | None = None) -> list:
    """Which bays are taken: [(Bay, a number 0 … 1 of its own, backwards)]. More filled = the same ones and more; a bay's vehicle does
    not change with the others."""
    s = p.spec
    share, seed = s["fill"] if share is None else share, s["seed"] if seed is None else seed
    ranks = sorted((b for b in p.bays if b.slot.id not in set(s["taken"])), key=lambda b: random.Random(f"{seed} {b.slot.id} there").random() + (0.35 if b.what == "accessible" else 0.0))
    n = min(int(round(share * len(p.bays))), len(ranks))
    out = []
    for b in ranks[:n]:
        r = random.Random(f"{seed} {b.slot.id}")
        out.append((b, r.random(), "backwards" in b.slot.enter and r.random() < 0.28))
    return sorted(out, key=lambda q: q[0].slot.id)


def footprint(p: Plan) -> list:
    """The ground it stands on, in its own frame: its outline, and round ramps beside it."""
    if p.spec["kind"] != "storeys" or p.spec["ramp"] != "round":
        return [tuple(q) for q in p.outline]
    far = p.build["half_u"] + 1.0 + MODULE / 2 + TURN_W / 2 + 0.8
    y = [q[1] for q in p.outline]
    return [(-far, min(y)), (far, min(y)), (far, max(y)), (-far, max(y))]


# ---- a surface of a model ----------------------------------------------------------------------------------------------

def surface(points, tris, face: int, tilt: float = 1.0, step: float = 0.003) -> tuple:
    """The flat piece a face lies in: (its frame 4 x 4, outline, holes – both in that frame's x, y). ``points`` V x 3 (metres, z up), ``tris``
    T x 3. Faces count that hang together, lie within ``tilt`` degrees and ``step`` metres of the plane."""
    P, F = np.asarray(points, float), np.asarray(tris, int)
    key, back = np.unique(np.round(P, 4), axis=0, return_inverse=True)
    G = back.reshape(-1)[F]
    N = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    ln = np.linalg.norm(N, axis=1)
    N = N / np.maximum(ln, 1e-12)[:, None]
    n = N[face]
    if n[2] < 0:
        n, N = -n, -N
    if n[2] < math.cos(rad(20)):
        raise ParkError("This surface is too steep to park on.")
    o = P[F[face]].mean(0)
    off = np.abs((P[F] - o) @ n).max(1)
    ok = (off < step) & (N @ n > math.cos(rad(tilt))) | (off < step) & (ln < 1e-10)
    ok[face] = True
    idx = np.flatnonzero(ok)
    E = np.concatenate([np.sort(G[idx][:, q], 1) for q in ((0, 1), (1, 2), (2, 0))])
    own = np.tile(idx, 3)
    _e, eid = np.unique(E, axis=0, return_inverse=True)
    group = np.arange(len(F))                              # faces over shared edges
    order = np.argsort(eid.reshape(-1), kind="stable")
    ee, oo = eid.reshape(-1)[order], own[order]
    a, b = oo[:-1][ee[1:] == ee[:-1]], oo[1:][ee[1:] == ee[:-1]]
    for _ in range(10000):
        lo = np.minimum(group[a], group[b])
        was = group.copy()
        np.minimum.at(group, a, lo), np.minimum.at(group, b, lo)
        group = group[group]
        if (group == was).all():
            break
    keep = idx[group[idx] == group[face]]
    half = {}
    for t in G[keep]:                                      # edges with one face only: the borders, walked round
        for i in range(3):
            e = (int(t[i]), int(t[(i + 1) % 3]))
            if (e[1], e[0]) in half:
                del half[e[1], e[0]]
            else:
                half[e] = True
    nxt = {}
    for p, q in half:
        nxt.setdefault(p, []).append(q)
    x = np.array([1.0, 0, 0]) - n[0] * n
    x = x / np.linalg.norm(x)
    y = np.cross(n, x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, n, o
    loops = []
    while nxt:
        p = start = next(iter(nxt))
        loop = []
        while p in nxt:
            q = nxt[p].pop()
            if not nxt[p]:
                del nxt[p]
            loop.append(key[p])
            p = q
            if p == start:
                break
        q = (np.array(loop) - o) @ np.column_stack([x, y])
        q = _straight(q)
        if len(q) > 2 and abs(area(q)) > 1e-3:
            loops.append(q)
    if not loops:
        raise ParkError("No outline was found round this surface.")
    loops.sort(key=lambda q: -abs(area(q)))
    out = loops[0] if area(loops[0]) > 0 else loops[0][::-1]
    return M, [tuple(map(float, q)) for q in out], [[tuple(map(float, q)) for q in h] for h in loops[1:]]


def _straight(q, by: float = 0.002) -> np.ndarray:
    """An outline without the points that lie on the line of their neighbours."""
    q = np.asarray(q, float)
    while len(q) > 3:
        a, c = np.roll(q, 1, 0), np.roll(q, -1, 0)
        d = c - a
        h = np.abs(d[:, 0] * (q[:, 1] - a[:, 1]) - d[:, 1] * (q[:, 0] - a[:, 0])) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
        k = np.flatnonzero(h < by)
        if not len(k):
            break
        q = np.delete(q, k[np.r_[True, np.diff(k) > 1]][:1] if len(k) > len(q) - 3 else k[np.r_[True, np.diff(k) > 1]], 0)
    return q


def standing_on(M, outline, things, low: float = 0.06, high: float = 2.2, turn: float = 0.0, cell: float = 0.2) -> list:
    """What stands on a surface, as rectangles in its frame: ``things`` = [(points V x 3 in the world, triangles)]. ``turn`` = the direction the
    lanes will have (rectangles along it). What lies lower than ``low`` is driven over, higher than ``high`` under."""
    ol = np.asarray(outline, float)
    c, s = math.cos(turn), math.sin(turn)
    R = np.array([[c, s], [-s, c]])
    q = ol @ R.T
    lo, hi = q.min(0), q.max(0)
    nx, ny = (int(v) for v in np.ceil((hi - lo) / cell) + 1)
    if nx * ny > 4e6:
        raise ParkError("This surface is too large.")
    grid = np.zeros((nx, ny), bool)
    I = np.linalg.inv(np.asarray(M, float))
    for P, F in things:
        P = np.asarray(P, float) @ I[:3, :3].T + I[:3, 3]
        P = np.column_stack([P[:, :2] @ R.T, P[:, 2]])
        T = P[np.asarray(F, int)]
        a, b = T.min(1), T.max(1)
        T = T[(b[:, 2] > low) & (a[:, 2] < high) & (b[:, :2] > lo).all(1) & (a[:, :2] < hi).all(1)]
        if not len(T):
            continue
        size = np.linalg.norm(T - np.roll(T, 1, 1), axis=2).max(1)
        for m in np.unique(np.ceil(np.log2(np.maximum(size / (0.45 * cell), 1.0)))):      # points close enough on every triangle
            k = int(2 ** min(m, 9))
            t = T[np.ceil(np.log2(np.maximum(size / (0.45 * cell), 1.0))) == m]
            u, v = (w.ravel() for w in np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij"))
            w = u + v <= k
            u, v = u[w] / k, v[w] / k
            for part in np.array_split(t, max(1, len(t) * len(u) // 400000)):
                p = part[:, None, 0] * (1 - u - v)[None, :, None] + part[:, None, 1] * u[None, :, None] + part[:, None, 2] * v[None, :, None]
                p = p.reshape(-1, 3)
                p = p[(p[:, 2] > low) & (p[:, 2] < high)]
                g = np.floor((p[:, :2] - lo) / cell).astype(int)
                g = g[(g >= 0).all(1) & (g[:, 0] < nx) & (g[:, 1] < ny)]
                grid[g[:, 0], g[:, 1]] = True
    out = []
    left = grid.copy()
    for j in range(ny):                                    # rectangles: a run along the lanes, as far across as it goes
        i = 0
        while i < nx:
            if not left[i, j]:
                i += 1
                continue
            e = i
            while e < nx and left[e, j]:
                e += 1
            k = j + 1
            while k < ny and left[i:e, k].all():
                k += 1
            left[i:e, j:k] = False
            box = np.array([(i, j), (e, j), (e, k), (i, k)], float) * cell + lo
            out.append([tuple(map(float, v)) for v in box @ R])
            i = e
    mid = [np.mean(h, 0) for h in out]
    ok = inside(ol, mid) | (edge_dist(ol, mid) < 0.5) if mid else []
    return [h for h, k in zip(out, ok) if k]


def write(specs: list) -> str:
    return json.dumps(specs, separators=(",", ":"), sort_keys=True)


def read(text: str) -> list:
    """The specs of a saved text; one that cannot be read is left out."""
    try:
        rows = json.loads(text or "[]")
    except ValueError:
        return []
    out = []
    for r in rows if isinstance(rows, list) else []:
        try:
            out.append(clean(r))
        except (ParkError, TypeError, ValueError, KeyError):
            continue
    return out
