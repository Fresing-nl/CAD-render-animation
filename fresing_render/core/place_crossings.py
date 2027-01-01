"""A real place's crossings as the Outdoor tab's own (task 0863c). No Blender.

``core/real_place.py`` lets streets meet as T-joins and says where they meet (``Place.crossings``). ``build`` turns those
into the crossings and roundabouts of ``core/road_junctions.py`` – kerbs round the corners, stop lines, a country's look –
that the page can move and change one by one afterwards. ``road_junctions.add`` settles every road of the terrain at every
crossing (5 s each in a town); here each crossing is first tried by its shape alone (its arms, its neighbours, the roads
beside it: a few ms) and the roads' heights are worked out **once**, with the ground, at the end.

A crossing without room – two streets at too sharp an angle, the next crossing too near – stays the T-join it was, and
``Done.kept`` says where and why.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import road_junctions as J
from . import road_look as L
from . import roads as R
from . import terrain as T

NEAR = 2.5                # m: a point of the through road this near the crossing's middle is moved onto it
TRIES = 24                # crossings taken back one by one when the heights refuse them, then all


@dataclass
class Done:
    made: list = field(default_factory=list)      # the names of the crossings and roundabouts that stand
    kept: list = field(default_factory=list)      # ((x, y), why) of those that stayed a T-join
    small: int = 0                                # those without room for all of the country's look

    def words(self) -> str:
        n = len(self.kept)
        if not n:
            return ""
        return (f"{n} place{'' if n == 1 else 's'} where streets meet had no room for a crossing of {'its' if n == 1 else 'their'}"
                " own: the streets are joined there, without corners or stop lines")


class _Few:
    """Some of a terrain's stamps, for a check that looks at those alone."""

    def __init__(self, stamps):
        self.stamps = stamps


def _state(st) -> dict:
    return {k: v for k, v in vars(st).items() if k != "_t"}


def _box(road: R.Road) -> tuple:
    """The box round a road's middle line, kept with the line."""
    ln = road.line()
    got = ln.__dict__.get("_fr_box")
    if got is None:
        got = ln.__dict__["_fr_box"] = (*ln.xy.min(0).tolist(), *ln.xy.max(0).tolist())
    return got


def _onto(road: R.Road, at: tuple) -> None:
    """The through road has a point exactly on the crossing's middle."""
    if at in road.points:
        return
    pinned = {i for i, _z in road.pins}
    d = [(math.hypot(p[0] - at[0], p[1] - at[1]), i) for i, p in enumerate(road.points)
         if 0 < i < len(road.points) - 1 and i not in pinned]
    if d and min(d)[0] < NEAR:
        i = min(d)[1]
        road.points = road.points[:i] + (at,) + road.points[i + 1:]
    else:
        J._put_point(road, at)


def _end_on(road: R.Road, end: int, at: tuple) -> None:
    """A side road's end off its T-join, on the crossing's middle."""
    i = 0 if end == 0 else len(road.points) - 1
    pts, joins, ends = list(road.points), list(road.joins), list(road.ends)
    pts[i], joins[end], ends[end] = at, "", ()
    road.points, road.joins, road.ends = tuple(pts), tuple(joins), tuple(ends)
    road.pins = tuple((q, z) for q, z in road.pins if q != i)
    if not any(joins):
        road.tier = 0


def _stands(t: T.Terrain, j: J.Junction, rds: list) -> None:
    """The crossing can stand by its shape (``TerrainError`` when not)."""
    core = j.geo().core
    x, y = j.at
    few = [j]
    for st in t.stamps:
        if st is j or not isinstance(st, (R.Road, J.Junction)):
            continue
        if isinstance(st, J.Junction):
            if math.hypot(st.at[0] - x, st.at[1] - y) < core + st.geo().core + 1.0:
                few.append(st)
        else:
            a0, b0, a1, b1 = _box(st)
            if a0 - core - 12 < x < a1 + core + 12 and b0 - core - 12 < y < b1 + core + 12:
                few.append(st)
    J.check(_Few(few))
    for r in rds:
        J.nodes_of(t, r)


def _wants(country: str, kind: str, rds: list) -> list:
    """The settings to try, the richest first."""
    if not country:
        return [{}, {"corner": L.TIGHT}]
    want = L.settings(country, kind, rds)
    return [{**want, **{k: v for k, v in less.items() if k in want or k == "corner"}} for less in J.LESS]


def _take(t: T.Terrain, c, country: str) -> tuple:
    """One crossing by its shape: (junction, all of its look fitted) or ``TerrainError``."""
    at = tuple(map(float, c.at))
    if J.at_point(t, at) is not None:
        raise T.TerrainError("There is a crossing here already")
    rds = {}
    for rid, _e, _way in c.arms:
        r = t.stamp(rid)
        if not isinstance(r, R.Road):
            raise T.TerrainError(f"The road '{rid}' is not there")
        rds[r.id] = r
    was = [(r, _state(r)) for r in rds.values()]
    kind = "crossing"                                         # (a street that ends on a ring that stays a ring)
    j = J.Junction(at=at, kind=kind, id=J._name(t, kind))
    try:
        for rid, e, _way in c.arms:
            if e == -1:
                _onto(rds[rid], at)
        for rid, e, _way in c.arms:
            if e != -1:
                _end_on(rds[rid], e, at)
        j.on_ground(t)
        t.stamps.append(j)
        why = None
        for n, want in enumerate(_wants(country, kind, list(rds.values()))):
            try:
                J._set(j, want)
                T._checked(j)
                with t.still():
                    _stands(t, j, list(rds.values()))
                return j, n == 0
            except T.TerrainError as e:
                why = why or e
        raise why
    except T.TerrainError:
        _back(t, j, was)
        raise


def _rings(t: T.Terrain, crossings) -> list:
    """The map's roundabouts: [([the roads that make the ring], [their crossings])]. A map draws one as a ring of street
    with the other streets ending on it."""
    of = {}
    for c in crossings:
        if c.kind == "roundabout" and isinstance(t.stamp(c.through), R.Road):
            of.setdefault(c.through, []).append(c)
    ends = lambda r: {tuple(round(v, 1) for v in p) for p in (r.points[0], r.points[-1])}             # noqa: E731
    out, left = [], dict(of)
    while left:
        rid, cs = left.popitem()
        part, cs, grew = [t.stamp(rid)], list(cs), True
        while grew:
            grew = False
            for r in R.roads(t):
                if any(r is q for q in part) or any(r.joins) or not any(ends(r) & ends(q) for q in part):
                    continue
                if r.width != part[0].width or r.kind != part[0].kind:
                    continue
                part.append(r)
                cs += left.pop(r.id, [])
                grew = True
        out.append((part, cs))
    return out


def _circle(part: list) -> tuple | None:
    """(middle, the radius of its middle line) of a ring of roads, None when it is no circle."""
    P = np.vstack([r.line().xy for r in part])
    A = np.column_stack([2 * P, np.ones(len(P))])
    x, y, c = np.linalg.lstsq(A, (P * P).sum(1), rcond=None)[0]
    d = np.hypot(P[:, 0] - x, P[:, 1] - y)
    turn = np.sort(np.arctan2(P[:, 1] - y, P[:, 0] - x))
    gap = max(np.diff(turn).max(initial=0.0), turn[0] + 2 * math.pi - turn[-1])
    if gap > 0.6 or d.max() - d.min() > 0.35 * d.mean():
        return None
    return (round(float(x), 3), round(float(y), 3)), float(d.mean())


def _take_ring(t: T.Terrain, part: list, cs: list, country: str) -> tuple:
    """A roundabout in the place of the map's ring: the streets that ended on the ring end on its middle."""
    got = _circle(part)
    if got is None:
        raise T.TerrainError("The map's ring is no circle")
    at, mid = got
    names = {r.id for r in part}
    arms = {}
    for c in cs:
        for rid, e, _way in c.arms:
            if e == -1:
                continue
            if (rid, e) in arms or rid in names or not isinstance(t.stamp(rid), R.Road):
                raise T.TerrainError("A street of the ring joins the ring")
            arms[rid, e] = t.stamp(rid)
    if len({rid for rid, _e in arms}) < len(arms) or any(
            set(r.joins) & names and (r.id, k) not in arms for r in R.roads(t) for k in (0, 1) if r.joins[k] in names):
        raise T.TerrainError("A street starts and ends on the ring")
    order = list(t.stamps)
    was = [(r, _state(r)) for r in arms.values()]
    ring = min(max(part[0].width, J.RING_MIN), 9.0)
    radius = min(max(mid + 0.5 * part[0].width, J.RADIUS_MIN, ring + J.ISLAND_MIN + 1.0), J.RADIUS_MAX)
    j = J.Junction(at=at, kind="roundabout", id=J._name(t, "roundabout"))
    try:
        t.stamps[:] = [st for st in t.stamps if not any(st is r for r in part)]
        for (_rid, e), r in arms.items():
            i = 0 if e == 0 else len(r.points) - 1
            while len(r.points) > 2:                          # its last points on the way round the ring make way
                n = 1 if i == 0 else len(r.points) - 2
                if math.hypot(r.points[n][0] - at[0], r.points[n][1] - at[1]) > radius + 6.0:
                    break
                r.pins = tuple((q - (q > n), z) for q, z in r.pins if q != n)
                r.points = r.points[:n] + r.points[n + 1:]
                i = 0 if e == 0 else len(r.points) - 1
            _end_on(r, e, at)
        j.on_ground(t)
        t.stamps.append(j)
        j.ring, j.radius = round(ring, 2), round(radius, 2)
        why = None
        for n, want in enumerate(_wants(country, "roundabout", list(arms.values()))):
            for grow in (0.0, 2.0, 5.0, 8.0):                  # (narrow between its arms: a little larger)
                try:
                    j.radius = round(min(radius + grow, J.RADIUS_MAX), 2)
                    J._set(j, want)
                    T._checked(j)
                    with t.still():
                        _stands(t, j, list(arms.values()))
                    return j, n == 0
                except T.TerrainError as e:
                    why = why or e
        raise why
    except T.TerrainError:
        t.stamps[:] = order
        for r, d in was:
            vars(r).update(d)
        raise


def _back(t: T.Terrain, j, was: list) -> None:
    t.stamps[:] = [st for st in t.stamps if st is not j]
    for r, d in was:
        vars(r).update(d)


def _heights(t: T.Terrain) -> None:
    """Every road's heights with its crossings, then the ones still joined to a road, in the order they hang together."""
    J.settle(t)
    for r in sorted(R.roads(t), key=lambda r: r.tier):
        if not any(r.joins):
            continue
        s = R._with_joins(t, R._settings(r), strict=False)
        R._set(r, s)
        R._settle_road(t, r, r.follow)


def build(t: T.Terrain, crossings, country: str = "", stop=None) -> Done:
    """Make the place's crossings on its terrain, in one change of the ground. ``stop()`` is asked between crossings: when
    it answers True the terrain is as it was and ``None`` comes back."""
    if country and country not in L.COUNTRIES:
        raise T.TerrainError(f"There is no look for the country '{country}'")
    todo = sorted(crossings, key=lambda c: (-len(c.arms), c.at))
    left: list = []
    for n in range(TRIES + 1):
        done = Done(kept=list(left))
        skip = {at for at, _why in left}
        try:
            with R._change(t):
                for r in R.roads(t):
                    settings = L.road_settings(country, r)
                    if getattr(r, "_world_markings", False):   # a deliberate choice, including "none"
                        settings.pop("markings", None)
                    for k, v in settings.items():
                        setattr(r, k, v)
                stands, on_ring = {}, set()
                for part, cs in _rings(t, todo):
                    at = _circle(part)
                    if at is None or at[0] in skip:
                        continue
                    try:
                        j, whole = _take_ring(t, part, cs, country)
                    except T.TerrainError as e:
                        done.kept.append((at[0], str(e)))
                        continue
                    stands[j.id] = at[0]
                    on_ring |= {id(c) for c in cs}
                    done.made.append(j.id)
                    done.small += not whole
                for c in todo:
                    if id(c) in on_ring:
                        continue
                    if stop is not None and stop():
                        raise _Stopped
                    at = tuple(map(float, c.at))
                    if at in skip:
                        continue
                    try:
                        j, whole = _take(t, c, country)
                    except T.TerrainError as e:
                        done.kept.append((at, str(e)))
                        continue
                    stands[j.id] = at
                    done.made.append(j.id)
                    done.small += not whole
                _heights(t)
            return done
        except _Stopped:
            return None
        except T.TerrainError as e:                       # the heights refused one: it stays a T-join, the others stand
            named = [i for i in re.findall(r"'([^']+)'", str(e)) if i in stands]
            if n + 1 >= TRIES or not named:
                named = list(stands)
            left += [(stands[i], str(e)) for i in named[:1] if n + 1 < TRIES] or [(at, str(e)) for at in stands.values()]
    return done


class _Stopped(Exception):
    pass

