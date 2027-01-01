"""A way along the roads (task 0847d, study 0598 V6): in the lane of the side the country drives on, through crossings and round
roundabouts. No Blender.

A **route** is what the user said, as plain data (it lies in the drive's ``extra["road"]``): the road he clicked, the way he
drives along it, where he starts, which road he takes at each junction, and where he stops::

    {"road": "Street 1", "dir": 1, "from": [x, y], "turns": [["Road 2", -1], …], "to": [x, y] or None}

``walk(t, route)`` lays it on the roads as they are now: ``Way.xy`` = the dense line, ``Way.exits`` = where he can go next, each
an ``Exit`` with the place to click. A road that was moved gives the line on its new place; a road that is gone raises
``ValueError`` in words. ``points(way)`` = the few points a drive needs for it.

In a **crossing** the way takes the widest bend that keeps clear of the kerbs and does not cut the corner; round a
**roundabout** it goes round the middle of the ring, the way the country does; at a **T-junction** (a road that ends on another)
it turns into that road's lane. Straight on past a side road is not asked: its exit is there to click.

Metres, world x, y; ``dir`` 1 = the way the road was drawn, -1 = back.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import road_junctions as J
from . import roads as R

STEP = 0.25                     # m between two places of the line
TURN = 6.0                      # m: the bend into a side road starts so far from the other road's edge
TOL = 0.06                      # m: the drive's few points keep to the line
CLEAR = 1.3                     # m from the middle of the way to a kerb in a crossing
PAST = 1.5                      # m beyond the middle of a crossing a turn across the other lane may cut
SWING = math.radians(38)        # how far round the ring the way in and the way out blend with it


@dataclass
class Exit:
    road: str
    dir: int
    at: tuple                   # (x, y) of its arrow
    heading: float              # rad, the way it goes there
    words: str                  # "straight on – Street 1"
    junction: str = ""          # its crossing's or roundabout's name


@dataclass
class Way:
    xy: np.ndarray
    exits: list = field(default_factory=list)
    words: str = ""             # why it ends here
    ends: bool = False          # the road ends: nothing to choose

    @property
    def length(self) -> float:
        return float(np.sqrt((np.diff(self.xy, axis=0) ** 2).sum(1)).sum()) if len(self.xy) > 1 else 0.0


# ------------------------------------------------------------------------------------------------ finding a road

def road_at(t, x: float, y: float, more: float = 0.0):
    """(road, station, offset) of the road whose carriageway lies under a place, or None. A road drawn over another (a later
    tier) counts first, a crossing belongs to the nearest one."""
    best = None
    for r in R.roads(t):
        s, o, a, near = r.locate(np.array([float(x)]), np.array([float(y)]), far=r.edge + more + 1.0)
        if not near[0] or a[0] > 0.5 or abs(o[0]) > r.half + more:
            continue
        if best is None or abs(o[0]) < abs(best[2]):
            best = (r, float(s[0]), float(o[0]))
    return best


def start_at(t, x: float, y: float) -> dict:
    """The route of a click on a road: the lane that was clicked, the way it is driven. ValueError in words beside a road."""
    got = road_at(t, x, y, 0.3)
    if got is None:
        raise ValueError("There is no road there: click on a road")
    r, s, o = got
    d = 1 if r.lanes == 1 or (o <= 0.0) == (r.drive != "left") else -1
    P = r.place(np.array([s]), 0.0)[0]
    return {"road": r.id, "dir": d, "from": [round(float(P[0]), 3), round(float(P[1]), 3)], "turns": [], "to": None}


def turned(route: dict) -> dict:
    """The same road the other way."""
    return dict(route, dir=-int(route["dir"]), turns=[], to=None)


# ------------------------------------------------------------------------------------------------ what lies ahead

def _road(t, rid: str):
    r = t.stamp(str(rid))
    if not isinstance(r, R.Road):
        raise ValueError(f"The road '{rid}' is gone")
    return r


def _station(road, xy) -> float:
    s, _o, _a, _n = road.locate(np.array([float(xy[0])]), np.array([float(xy[1])]), far=1e6)
    return float(s[0])


@dataclass
class _Event:
    s: float                    # where the lane is left
    kind: str                   # "junction" | "end" | "mouth"
    what: object                # the junction, or the other road
    outs: list                  # [(road, dir)]


def _gaps(road, i: int) -> tuple:
    for n in road.nodes:
        if int(n[0]) == i:
            return float(n[4]), float(n[5])
    return 0.0, 0.0


def _events(t, road, d: int, s: float) -> list:
    """What comes along ``road`` from station ``s`` on, in the order it is met."""
    out = []
    L = road.line().length
    for j in J.junctions(t):
        for r, i in J.members(t, j):
            if r.id != road.id:
                continue
            back, ahead = _gaps(road, i)
            sc = R._pin_s(road, i)
            edge = sc - d * (back if d > 0 else ahead)
            if d * (edge - s) < -1e-6:
                continue
            outs = []
            for q, k in J.members(t, j):
                b, a = _gaps(q, k)
                sq, Lq = R._pin_s(q, k), q.line().length
                for e, room in ((1, Lq - sq - a), (-1, sq - b)):
                    if room > 0.5 and not (q.id == road.id and e == -d and j.kind != "roundabout"):
                        outs.append((q, e))
            out.append(_Event(edge, "junction", (j, sc), outs))
    for q in R.roads(t):
        if q.id == road.id:
            continue
        for k in (0, 1):
            if q.joins[k] != road.id:
                continue
            sm = _station(road, q.points[0 if k == 0 else -1])
            at = sm - d * min(q.half + TURN, 0.45 * L)
            if d * (at - s) >= 0.0:
                out.append(_Event(at, "mouth", q, [(q, 1 if k == 0 else -1)]))
    k = 1 if d > 0 else 0
    main = R._main_of(t, road, k)
    if main is not None:
        at = (L if d > 0 else 0.0) - d * min(main.half + TURN, 0.45 * L)
        if d * (at - s) >= 0.0:
            sm = _station(main, road.points[-1 if d > 0 else 0])
            Lm = main.line().length
            out.append(_Event(at, "end", main, [(main, e) for e in (1, -1) if (Lm - sm if e > 0 else sm) > 3.0]))
    out.sort(key=lambda e: d * e.s)
    return out


def _enter(t, ev: _Event, road, d: int, q, e: int) -> float:
    """The station on ``q`` where the way is in its lane again."""
    if ev.kind == "junction":
        j, _sc = ev.what
        i = next(i for r, i in J.members(t, j) if r.id == q.id)
        back, ahead = _gaps(q, i)
        return R._pin_s(q, i) + e * (ahead if e > 0 else back)
    if ev.kind == "mouth":                                       # into the side road, at its joined end
        L = q.line().length
        return (0.0 if e > 0 else L) + e * min(road.half + TURN, 0.45 * L)
    sm = _station(q, road.points[-1 if d > 0 else 0])
    L = q.line().length
    return min(max(sm + e * (road.half + TURN), 0.0), L)


# ------------------------------------------------------------------------------------------------ the line

def _lane(road, d: int, s0: float, s1: float, wide: float = R.KEEP) -> np.ndarray:
    n = max(int(math.ceil(abs(s1 - s0) / STEP)), 1)
    return road.place(np.linspace(s0, s1, n + 1), R.lane_offset(road, d, wide))


def _pose(road, d: int, s: float, wide: float = R.KEEP) -> tuple:
    """(place, unit direction) in the lane at a station."""
    P = road.place(np.array([s]), R.lane_offset(road, d, wide))[0]
    _xy, tg, _k = road.line().at(np.array([min(max(s, 0.0), road.line().length)]))
    return P, tg[0] / math.hypot(*tg[0]) * d


def _bezier(p0, h0, p1, h1, k: float = 0.4) -> np.ndarray:
    d = float(np.hypot(*(p1 - p0)))
    a, b = p0 + h0 * d * k, p1 - h1 * d * k
    u = np.linspace(0.0, 1.0, max(int(math.ceil(d / STEP)), 2) + 1)[:, None]
    return (1 - u) ** 3 * p0 + 3 * (1 - u) ** 2 * u * a + 3 * (1 - u) * u * u * b + u ** 3 * p1


def _through(j, p0, h0, p1, h1) -> np.ndarray:
    """Through a crossing: the widest arc that keeps ``CLEAR`` from its kerbs and, turning across the other lane, passes no further
    than ``PAST`` beyond the middle."""
    g, best = j._try(), None
    c = np.array(j.at, float)
    for r in (60.0, 45.0, 35.0, 28.0, 22.0, 18.0, 15.0, 13.0, 11.0, 9.5, 8.0, 7.0, 6.0):
        xy = bend(p0, h0, p1, h1, r)
        if g is None:
            return xy
        ins = np.minimum(np.hypot(*(xy - p0).T), np.hypot(*(xy - p1).T)) > 1.0       # (the ends lie on its edge)
        d, _e, _l = g.field(xy[ins, 0], xy[ins, 1])
        over = float(np.max(d)) + CLEAR if len(d) else 0.0
        for P, _h, _m in (g.look.decks if g.look is not None else ()):          # its raised islands
            over = max(over, CLEAR - _off(P, xy))
        X = _cross(p0, h0, p1, h1)
        if g.paths and X is not None and float((h1 - h0) @ (c - X)) < 0.0:
            over = max(over, r - (j.corner or 6.0) - 3.0)        # (round the near corner: not over the cycle path behind its island)
        if X is not None:                                        # beyond the middle, seen from where the two lanes meet
            v = c - X
            m = math.hypot(*v)
            if m > 1e-3 and float((h1 - h0) @ v) > 0.0:
                over = max(over, float(np.hypot(*(xy - X).T).min()) - m - PAST if m < 12.0 else -1.0)
        if over <= 0.0:
            return xy
        if best is None or over < best[0] - 0.05:
            best = (over, xy)
    return best[1]


def _off(P, xy) -> float:
    """How far a line of points stays from the closed outline ``P``, m (< 0: it runs over it)."""
    P = np.asarray(P, float)
    e = np.roll(P, -1, axis=0) - P
    v = xy[:, None] - P[None]
    u = np.clip((v * e).sum(-1) / np.maximum((e * e).sum(-1), 1e-12), 0.0, 1.0)
    gap = np.sqrt(((v - u[..., None] * e) ** 2).sum(-1)).min(1)
    from .road_look import inside
    return float(np.where(inside(P, xy[:, 0], xy[:, 1]), -gap, gap).min())


def _cross(p0, h0, p1, h1):
    """Where two lanes' lines meet, or None."""
    x = h0[0] * h1[1] - h0[1] * h1[0]
    if abs(x) < 0.15:
        return None
    w = p1 - p0
    return p0 + (w[0] * h1[1] - w[1] * h1[0]) / x * h0


def bend(p0, h0, p1, h1, most: float = math.inf) -> np.ndarray:
    """From one lane into another: straight, the widest arc that fits (``most`` = its largest radius), straight."""
    p0, h0, p1, h1 = (np.asarray(v, float) for v in (p0, h0, p1, h1))
    x = h0[0] * h1[1] - h0[1] * h1[0]
    turn = math.atan2(x, float(h0 @ h1))
    if abs(turn) < math.radians(8) or abs(turn) > math.radians(165):
        return _bezier(p0, h0, p1, h1)
    w = p1 - p0
    a = (w[0] * h1[1] - w[1] * h1[0]) / x                        # p0 + a h0 = p1 - b h1
    b = float((p1 - p0 - a * h0) @ h1)
    if a <= 0.2 or b <= 0.2:
        return _bezier(p0, h0, p1, h1)
    leg = min(a, b, most * math.tan(abs(turn) / 2))
    r = leg / math.tan(abs(turn) / 2)
    X = p0 + a * h0
    q0, q1 = X - leg * h0, X + leg * h1
    n = np.array([-h0[1], h0[0]]) * math.copysign(1.0, turn)
    c = q0 + r * n
    ang = np.linspace(0.0, turn, max(int(math.ceil(r * abs(turn) / STEP)), 2) + 1)
    v = -r * n
    arc = np.stack([c[0] + np.cos(ang) * v[0] - np.sin(ang) * v[1], c[1] + np.sin(ang) * v[0] + np.cos(ang) * v[1]], -1)
    return np.concatenate([_straight(p0, q0), arc, _straight(q1, p1)])


def _straight(a, b) -> np.ndarray:
    n = max(int(math.ceil(math.hypot(*(b - a)) / STEP)), 1)
    return a + np.linspace(0.0, 1.0, n + 1)[:, None] * (b - a)


def _round(j, p0, h0, p1, h1, right: bool) -> np.ndarray:
    """Round a roundabout's ring, the way the country drives."""
    c, r = np.array(j.at, float), float(j.radius) - 0.5 * float(j.ring)
    way = 1.0 if right else -1.0                                 # driving on the right: anticlockwise
    a0, a1 = (math.atan2(*(p - c)[::-1]) for p in (p0, p1))
    span = (way * (a1 - a0)) % (2 * math.pi)
    if span < math.radians(20):                                  # (back where it came from: all the way round)
        span += 2 * math.pi
    cut = min(SWING, 0.42 * span)
    b0, b1 = a0 + way * cut, a0 + way * (span - cut)

    def at(b):
        return c + r * np.array([math.cos(b), math.sin(b)]), way * np.array([-math.sin(b), math.cos(b)])
    (q0, g0), (q1, g1) = at(b0), at(b1)
    ang = np.linspace(b0, b1, max(int(math.ceil(r * abs(b1 - b0) / STEP)), 1) + 1)
    ring = c + r * np.stack([np.cos(ang), np.sin(ang)], -1)
    return np.concatenate([_bezier(p0, h0, q0, g0), ring, _bezier(q1, g1, p1, h1)])


def _words(h0, h1) -> str:
    a = math.degrees(math.atan2(h0[0] * h1[1] - h0[1] * h1[0], float(np.dot(h0, h1))))
    return "straight on" if abs(a) < 35 else "back" if abs(a) > 150 else "left" if a > 0 else "right"


def _exits(t, ev: _Event, road, d: int) -> list:
    _p, h0 = _pose(road, d, ev.s)
    out = []
    for q, e in ev.outs:
        p, h = _pose(q, e, _enter(t, ev, road, d, q, e))
        p = p + 3.0 * h
        jn = ev.what[0].id if ev.kind == "junction" else ""
        out.append(Exit(q.id, e, (float(p[0]), float(p[1])), math.atan2(h[1], h[0]), f"{_words(h0, h)} – {q.id}", jn))
    return out


def walk(t, route: dict) -> Way:
    """The route on the roads as they are now. ``route["wide"]`` = how wide the vehicle is (m): beside a cycle lane it keeps to the grey."""
    wide = float(route.get("wide") or R.KEEP)
    road, d = _road(t, route["road"]), 1 if int(route["dir"]) >= 0 else -1
    s = _station(road, route["from"])
    parts = []
    for rid, e in route.get("turns") or ():
        q, e = _road(t, rid), 1 if int(e) >= 0 else -1
        ev = next((v for v in _events(t, road, d, s) if any(a.id == q.id and b == e for a, b in v.outs)), None)
        if ev is None:
            raise ValueError(f"From '{road.id}' there is no way into '{q.id}' any more")
        s1 = _enter(t, ev, road, d, q, e)
        parts.append(_lane(road, d, s, ev.s, wide))
        (p0, h0), (p1, h1) = _pose(road, d, ev.s, wide), _pose(q, e, s1, wide)
        if ev.kind == "junction" and ev.what[0].kind == "roundabout":
            parts.append(_round(ev.what[0], p0, h0, p1, h1, road.drive != "left"))
        elif ev.kind == "junction":
            parts.append(_through(ev.what[0], p0, h0, p1, h1))
        else:
            parts.append(bend(p0, h0, p1, h1))
        road, d, s = q, e, s1
    evs = _events(t, road, d, s)
    exits, stop, ends, words = [], (road.line().length if d > 0 else 0.0), True, f"'{road.id}' ends here"
    for ev in evs:
        exits += _exits(t, ev, road, d)
        if ev.kind != "mouth":
            stop, ends = ev.s, False
            words = f"{J._word(ev.what[0])}: click the way it goes" if ev.kind == "junction" else f"at '{ev.what.id}': click left or right"
            break
    to = route.get("to")
    if to is not None:
        sq = _station(road, to)
        if d * (sq - s) > 1.0 and d * (stop - sq) > -1.0:
            stop = sq
    if d * (stop - s) > 1e-6:
        parts.append(_lane(road, d, s, stop, wide))
    if not parts:
        parts = [_lane(road, d, s, s, wide)]
    xy = np.concatenate(parts)
    keep = np.r_[True, np.sqrt((np.diff(xy, axis=0) ** 2).sum(1)) > 1e-4]
    xy = xy[keep]
    # a hair between two pieces is no step of its own
    if len(xy) > 2:
        far = np.sqrt((np.diff(xy, axis=0) ** 2).sum(1))
        xy = xy[np.r_[True, (far[:-1] > 0.05), True]]
    return Way(xy, exits, words, ends)


def points(way: Way, tol: float = TOL) -> tuple:
    """((n, 2) few points, the way it leaves the first one, … reaches the last one) for a drive along it."""
    from . import drive_fit
    xy = way.xy
    if len(xy) < 2 or way.length < 0.5:
        raise ValueError("There is no road left ahead of that place: start further back, or go the other way")
    d0, d1 = xy[1] - xy[0], xy[-1] - xy[-2]
    d0, d1 = d0 / math.hypot(*d0), d1 / math.hypot(*d1)
    K, _along = drive_fit.path_points(xy, d0, d1, tol)
    return xy[K], tuple(float(v) for v in d0), tuple(float(v) for v in d1)
