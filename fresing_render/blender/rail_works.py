"""The bridges, tunnels, walls … of the railway tracks in the scene (task 0904g; note ``tasks/0904/WORKS-API.md``): one object per work in the tracks' own
collection, its mesh written by ``core/rail_work_shapes.build``. What a work is stands in the tracks' net (``rail_net.Work``); this module only draws.

A mesh is written again when its work, the tracks on it or the ground under it changed; it is emptied while a project is saved. ``rails.py`` calls ``update``,
``emptied``, ``ready``. Nothing runs while a film plays or renders."""

from __future__ import annotations

import hashlib
import time

import bpy
import numpy as np

from ..core import rail_work_shapes as SH
from ..core import rail_works as RW
from ..core import roads as R
from . import maker_terrain as MT
from . import rail_work_looks as WL

TAG = "fr_rail_work"             # on an object: the work's id
KEY = "fr_rail_work_key"
VERSION = 1
AGES = {"NEW": 0.05, "SLIGHT": 0.55, "WORN": 1.0}
WET = ("pond", "lake", "river")
TIMES: dict = {}


def objects(coll) -> dict:
    return {str(ob[TAG]): ob for ob in coll.objects if ob.get(TAG) is not None} if coll is not None else {}


def step(scene) -> float:
    t = MT.current(scene)
    return t.step if t is not None else 0.1


def sites(scene) -> list:
    from . import rails
    w = rails.worked(scene)
    return RW.sites(w, step(scene)) if w is not None else []


def site(scene, wid: str):
    return next((s for s in sites(scene) if s.id == wid), None)


def ground(scene):
    """``ground(x, y)``: the terrain's heights with everything in it; the floor without one."""
    t = MT.current(scene)
    if t is None:
        return lambda x, y: np.zeros(np.shape(x))
    return lambda x, y: np.asarray(t.height(np.asarray(x, float), np.asarray(y, float)), float)


def things(scene, s) -> list:
    """What a bridge passes over: roads, water, other tracks."""
    from . import rails
    out = RW.tracks_under(rails.worked(scene), s)
    t = MT.current(scene)
    if t is None:
        return out
    P, _d, _n = s.at(s.u)
    lo, hi = P[:, :2].min(0) - 15.0, P[:, :2].max(0) + 15.0
    for r in R.roads(t):
        x0, y0, x1, y1 = r.bounds()
        if x1 < lo[0] or x0 > hi[0] or y1 < lo[1] or y0 > hi[1]:
            continue
        q = np.arange(0.0, r.line().length + 0.5, 1.0)
        z = np.asarray(r.z_centre(q), float)
        rows = [r.place(q, o) for o in (-r.edge, -0.5 * r.edge, 0.0, 0.5 * r.edge, r.edge)]
        out.append(RW.Under(np.concatenate(rows), np.tile(z, 5), "road", RW.ROAD_FREE))
    wet, z = water(t, *_grid(s))
    if wet.any():
        X, Y = _grid(s)
        out.append(RW.Under(np.stack([X[wet], Y[wet]], 1), z[wet], "water", RW.WATER_FREE))
    return out


def _grid(s):
    u = np.arange(0.0, s.length + 0.5, 1.5)
    p, _d, n = s.at(u)
    l, r = s.edges(u)
    f = np.linspace(0.0, 1.0, 5)[:, None]
    y = (r - s.beside) + (l - r + 2 * s.beside) * f
    return (p[None, :, 0] + n[None, :, 0] * y).ravel(), (p[None, :, 1] + n[None, :, 1] * y).ravel()


def water(t, X, Y):
    """(where water stands, how high) at places."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    wet, z = np.zeros(X.shape, bool), np.zeros(X.shape)
    if t is not None and X.size:
        h = t.height(X, Y)
        for st in t.stamps:
            if st.KIND in WET:
                w = np.asarray(st.wet(X, Y, h), bool) if hasattr(st, "wet") else np.zeros(X.shape, bool)
                if st.KIND == "lake":
                    x0, y0, x1, y1 = st.bounds()
                    w = (h < st.level) & (X >= x0) & (X <= x1) & (Y >= y0) & (Y <= y1)
                z = np.where(w, st.surface(X, Y), z)
                wet |= w
    return wet, z


def busy(scene, tid: str):
    """``busy(x, y)`` for ``rail_works.extent``: water, a road, another track of the net at another height."""
    from . import rails
    t = MT.current(scene)
    w = rails.worked(scene)

    def at(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        out = np.zeros(x.shape, bool)
        if t is not None:
            for r in R.roads(t):
                _s, o, a, near = r.locate(x, y, far=r.edge + 2.0)
                out |= near & (np.abs(o) <= r.edge + 1.0) & (a <= 0.0)
            out |= _dug(t, x, y)
        me = w.tracks[tid]
        for i, o in w.tracks.items():
            if i == tid or "/" in i:
                continue
            m, off, past = o.line.locate(x, y, far=6.0)
            on = (past <= 0.0) & (np.abs(off) <= 3.0)
            if on.any():
                mm = me.line.locate(x[on], y[on])[0]
                out[on] |= np.abs(RW.level(o, m[on]) - RW.level(me, mm)) > 3.0
        return out
    return at


def _dug(t, x, y):
    """Where a pond or river is, whatever a dam does there now."""
    out = np.zeros(np.shape(x), bool)
    for st in t.stamps:
        if st.KIND in WET:
            if st.KIND == "lake":
                h = t._bilinear(t.base, x, y)
                x0, y0, x1, y1 = st.bounds()
                out |= (h < st.level) & (x >= x0) & (x <= x1) & (y >= y0) & (y <= y1)
            else:
                out |= np.asarray(st.wet(x, y, np.full(np.shape(x), -1e6)), bool)
    return out


# --------------------------------------------------------------------------------------------------------------------
# drawing

def _look_values(scene, s) -> dict:
    from . import rails
    try:
        age = AGES[rails.look(scene, s.track.id).age]
    except (KeyError, AttributeError):
        age = 0.55
    paint = WL.PAINTS.get(s.look, WL.PAINTS["green"])
    if s.kind.id == "stands":
        age = min(age, 0.4)
    if s.look == "new":
        age = 0.05
    return {WL.AGE: float(age), WL.RUST: 1.0 if s.look == "rust" else 0.12 + 0.35 * age, WL.PAINT: paint}


def wall_of(s) -> str:
    if s.look in WL.WALLS:
        return s.look
    return "stone" if s.kind.id == "truss" else "concrete"


def _dress(me, s) -> None:
    """The mesh's materials – before it is filled: taking them out sets every face to the first one."""
    want = WL.slots(wall_of(s))
    if list(me.materials) != want:
        me.materials.clear()
        for m in want:
            me.materials.append(m)


def _digest(scene, s, under, over) -> str:
    h = hashlib.blake2b(digest_size=12)
    h.update(repr((VERSION, SH.VERSION, s.work.kind, s.a, s.b, s.sides, s.look, s.deck, s.span, s.step, sorted((i, t.type.id, round(a, 3), round(b, 3)) for (i, a, b, _y), t in
                                                                                                 ((q, s.tracks[q[0]]) for q in s.lanes)))).encode())
    P, _d, n = s.at(s.u)
    for a in (P, s.left, s.right, s.z):
        h.update(np.round(a, 4).tobytes())
    for y in (-14.0, -7.0, -3.0, 0.0, 3.0, 7.0, 14.0):
        h.update(np.round(under(P[:, 0] + n[:, 0] * y, P[:, 1] + n[:, 1] * y), 2).tobytes())
    for q in over:
        if len(q.xy):
            h.update(repr((q.what, RW.crossed(s, [q]))).encode())
    return h.hexdigest()


def fill(me, d: dict) -> None:
    """A mesh written in place from ``rail_work_mesh.Mesh.data``."""
    from .rails import _attr
    me.clear_geometry()
    if not len(d["co"]):
        return
    me.vertices.add(len(d["co"]))
    me.vertices.foreach_set("co", np.asarray(d["co"], np.float32).ravel())
    me.loops.add(len(d["loops"]))
    me.loops.foreach_set("vertex_index", np.asarray(d["loops"], np.int32))
    me.polygons.add(len(d["counts"]))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(d["counts"])[:-1]]).astype(np.int32))
    me.polygons.foreach_set("material_index", np.asarray(d["mat"], np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set("use_smooth", np.asarray(d["smooth"], bool))
    _attr(me, WL.AT, "FLOAT_VECTOR").data.foreach_set("vector", np.asarray(d["at"], np.float32).ravel())
    _attr(me, WL.LOW, "FLOAT").data.foreach_set("value", np.asarray(d["low"], np.float32))


def update(scene, coll, new: bool = True, force: bool = False) -> int:
    """The works drawn again where something of theirs changed; how many meshes were written."""
    t0 = time.perf_counter()
    have = objects(coll)
    rows = sites(scene) if coll is not None else []
    n = 0
    under = ground(scene)
    for s in rows:
        ob = have.pop(s.id, None)
        if ob is None:
            if not new:
                continue
            ob = bpy.data.objects.new(f"FR {s.work.name or s.kind.name}", bpy.data.meshes.new("FR rail bridge"))
            ob[TAG] = s.id
            ob.hide_select = True
            coll.objects.link(ob)
        over = things(scene, s) if s.kind.group == "bridge" else []
        key = _digest(scene, s, under, over)
        if force or ob.get(KEY) != key or not len(ob.data.vertices):
            m = SH.build(s, under, over)
            d = m.data()
            at = np.round(s.at(np.array([0.5 * s.length]))[0][0])
            d["co"] = d["co"] - at
            if tuple(ob.location) != tuple(at):
                ob.location = at
            _dress(ob.data, s)
            fill(ob.data, d)
            ob[KEY] = key
            n += 1
        for k, v in _look_values(scene, s).items():
            was = ob.get(k)
            if was is None or (not np.allclose(list(was), v, atol=1e-6) if isinstance(v, tuple) else abs(was - v) > 1e-6):
                ob[k] = v
    if new and have:
        MT._remove_objects(list(have.values()))
    TIMES["update"] = time.perf_counter() - t0
    return n


def emptied(coll) -> None:
    for ob in objects(coll).values():
        if len(ob.data.vertices):
            ob.data.clear_geometry()


def mouths(scene) -> list:
    """The tunnels whose mouths need the ground opened (``maker_roads.holes``)."""
    return [s for s in sites(scene) if s.kind.id == "tunnel"]


