"""Drive along a road, in the project (task 0847d): the route of ``core/road_way.py`` as a drive of ``drive.py``.

The route lies in the drive's ``extra["road"]`` with the points that were made from it (``"made"``). When a road or a crossing
changes, ``follow`` (in ``maker_terrain.AFTER_UPDATE``) lays the path on the roads again – speeds and stops along it keep their
share of the way. A path whose points were dragged by hand is the user's own: the route is let go, the path stays.
"""

from __future__ import annotations

import json

import numpy as np

from ..core import drive as D
from ..core import road_way as W

KEY = "road"
SAID: dict = {}                     # drive name -> why it no longer follows its road (the panel says it)


def terrain(scene):
    from . import maker_terrain
    return maker_terrain.current(scene)


def route_of(drive) -> dict | None:
    r = drive.extra.get(KEY)
    return r if isinstance(r, dict) and r.get("road") and r.get("from") else None


def _kind(t, route) -> str:
    return getattr(t.stamp(str(route["road"])), "kind", "")


def _made(P) -> list:
    return [[round(float(a), 3), round(float(b), 3)] for a, b in np.asarray(P, float)[:, :2]]


def own(drive) -> bool:
    """Its points are still those of the road (nobody dragged one)."""
    r = route_of(drive)
    run = [p for p in drive.pieces if p.kind == "drive"]
    if r is None or len(run) != 1 or run[0].closed or run[0].reverse:
        return False
    a, b = np.asarray(r.get("made") or np.zeros((0, 2)), float).reshape(-1, 2), np.asarray(run[0].points, float)
    return a.shape == b.shape and bool(np.abs(a - b).max() < 2e-3)


def laid(t, drive, route: dict) -> D.Drive:
    """A copy of ``drive`` with its path on the roads as they are; its speeds and headings at the same share of the way."""
    P, d0, d1 = W.points(W.walk(t, route))
    new = D.from_data(json.loads(json.dumps(D.to_data(drive))))
    p = next(q for q in new.pieces if q.kind == "drive")
    keys = [(k, getattr(p, k)) for k in ("speed_keys", "heading_keys") if getattr(p, k) is not None]
    old = D.curve_of(p) if keys else None
    p.points, p.start_dir, p.end_dir, p.samples = P, d0, d1, None
    p.speed_keys = p.heading_keys = None
    if keys:
        cv = D.curve_of(p)
        for name, k in keys:
            k = np.array(k, float)
            k[:, 0] = cv.s_to_at(np.asarray(old.at_to_s(k[:, 0]), float) / max(old.length, 1e-9) * cv.length)
            setattr(p, name, k)
    new.extra[KEY] = dict(route, made=_made(P))
    D.check(new)
    return new


ROAD_SPEED = {"lane": 25 / 3.6, "yard": 15 / 3.6, "track": 15 / 3.6, "farm": 12 / 3.6}     # m/s of a new drive; else 30 km/h


def kind_of(scene, ob) -> tuple:
    """(kind, preset) of what drives: what it says itself, else by its wheels – three axles or a long one is a truck."""
    from ..core import vehicle_rig as V
    from . import drive as DR
    from . import vehicle_rig
    if DR.says_kind(scene, ob):
        return DR.says_kind(scene, ob), ""
    rig = next((r for r in vehicle_rig.rigs(scene) if r.top == ob and vehicle_rig.is_made(r)), None)
    if rig is None:
        return "glide", ""
    at = np.array([V.centre(d) for _i, _s, d in V.stations(vehicle_rig.spec(rig))], float)
    n = len({i for i, _s, _d in V.stations(vehicle_rig.spec(rig))})
    if n == 2 and float(np.ptp(at[:, 0])) < 3.3:
        return "car", "Car"
    return "truck", {2: "Truck, two axles", 3: "Truck, three axles"}.get(n, "Truck, four axles")


def wide_of(scene, ob) -> float:
    """How wide it is where it stands on the road, m: over its tyres and a little; a machine without wheels by its parts."""
    from ..core import vehicle_rig as V
    from . import logic
    from . import vehicle_rig
    rig = next((r for r in vehicle_rig.rigs(scene) if r.top == ob and vehicle_rig.is_made(r)), None)
    if rig is not None:
        at = [V.centre(d)[1] for _i, _s, d in V.stations(vehicle_rig.spec(rig))]
        return round(float(np.ptp(at)) + 0.45, 2)                # (the tyres' own width, and mirrors)
    M = np.linalg.inv(np.array(logic.world(ob), float))
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for q in [ob, *logic.descendants(ob)]:
        if q.type == "MESH":
            P = np.c_[np.array([tuple(c) for c in q.bound_box], float), np.ones(8)] @ (M @ np.array(logic.world(q), float)).T
            lo, hi = np.minimum(lo, P[:, :3].min(0)), np.maximum(hi, P[:, :3].max(0))
    return round(float(min((hi - lo)[:2])), 2) if np.isfinite(lo).all() else 0.0


def add(scene, ob, route: dict):
    """A new drive for ``ob`` along the route. ValueError / RuntimeError in words when it cannot be."""
    from . import drive as DR
    t = terrain(scene)
    if t is None:
        raise ValueError("There is no terrain with roads in this project")
    route = dict(route, wide=route.get("wide") or wide_of(scene, ob))
    P, _d0, _d1 = W.points(W.walk(t, route))
    z = float(t.height(P[:1, 0], P[:1, 1])[0])
    kind, preset = kind_of(scene, ob)
    item = DR.add(scene, ob, P, z, kind, preset)
    if kind != "glide":
        item.speed = ROAD_SPEED.get(_kind(t, route), 30 / 3.6)
    try:
        DR.write(scene, item, laid(t, DR.read(item), route))
    except (ValueError, RuntimeError):
        DR.remove(scene, item)
        raise
    return item


def follow(scene, _ids=None) -> list:
    """The roads changed: every drive along one laid again. Returns the names of those that changed."""
    from . import drive as DR
    its = [it for it in DR.items(scene) if f'"{KEY}"' in it.data]
    if not its:
        return []
    t, out = terrain(scene), []
    for it in its:
        try:
            drive = DR.read(it)
        except ValueError:
            continue
        route = route_of(drive)
        if route is None or t is None:
            continue
        if not own(drive):                                       # dragged by hand: it is the user's own path now
            drive = D.from_data(D.to_data(drive))
            drive.extra.pop(KEY, None)
            DR.write(scene, it, drive)
            continue
        try:
            new = laid(t, drive, {k: v for k, v in route.items() if k != "made"})
            SAID.pop(it.name, None)
        except ValueError as exc:
            SAID[it.name] = str(exc)
            continue
        a, b = np.asarray(route["made"], float), np.asarray(new.extra[KEY]["made"], float)
        if a.shape == b.shape and np.abs(a - b).max() < 2e-3:
            continue
        new.extra["z"] = round(float(t.height(b[:1, 0], b[:1, 1])[0]), 4)
        DR.write(scene, it, new)
        out.append(it.name)
    return out


def put_bumps(scene, at) -> list:
    """A speed bump on every lane of the road at a place, square to it and lying on its surface. ValueError beside a road."""
    from mathutils import Matrix
    from ..core import roads as R
    from . import surroundings
    t = terrain(scene)
    got = W.road_at(t, float(at[0]), float(at[1]), 0.3) if t is not None else None
    if got is None:
        raise ValueError("There is no road there: right click on a road")
    r, s, _o = got
    if r.kind == R.MOTORWAY:                                     # leave the central reserve and hard shoulders clear
        lanes = [R.lane_offset(r, sign * i) for sign in (-1, 1) for i in range(1, r.lanes // 2 + 1)]
    else:                                                       # the bumps extend over cycle strips too
        lanes = [(i + 0.5) * r.width / r.lanes - r.half for i in range(r.lanes)]
    _xy, tg, _k = r.line().at(np.array([s]))
    ahead = np.array([*tg[0], 0.0]) / np.hypot(*tg[0])
    left = np.array([-ahead[1], ahead[0], 0.0])
    out = []
    for o in lanes:
        p = r.place(np.array([s]), o)[0]

        def z(u, v):
            q = p + ahead[:2] * u + left[:2] * v
            return float(r.section(np.array([s + u]), np.array([o + v]))[0]) if r.surface == "ribbon" else \
                float(t.height(q[:1], q[1:2])[0])
        a = ahead + (0.0, 0.0, (z(0.5, 0.0) - z(-0.5, 0.0)))
        b = left + (0.0, 0.0, (z(0.0, 0.5) - z(0.0, -0.5)))
        up = np.cross(a, b)
        up /= np.linalg.norm(up)
        a /= np.linalg.norm(a)
        side = np.cross(a, up)                                  # its long side lies across the road
        ob = surroundings.add_prop(scene, "SPEED_BUMP")
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = side, a, up, (p[0], p[1], z(0.0, 0.0))
        ob.matrix_world = Matrix(M.tolist())
        out.append(ob)
    return out


def words(item) -> str:
    """What the panel says about it: "In its lane of 'Street 1' – follows the road"."""
    from . import drive as DR
    try:
        drive = DR.read(item)
    except ValueError:
        return ""
    r = route_of(drive)
    if r is None or not own(drive):
        return ""
    if item.name in SAID:
        return f"{SAID[item.name]}: the path stays as it was"
    n = len(r.get("turns") or ())
    return f"In its lane from '{r['road']}'" + (f" to '{r['turns'][-1][0]}'" if n else "") + ": moves with the road"


def register() -> None:
    from . import maker_terrain as MT
    if follow not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(follow)


def unregister() -> None:
    from . import maker_terrain as MT
    while follow in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.remove(follow)
    SAID.clear()
