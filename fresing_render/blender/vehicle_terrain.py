"""Vehicles on the terrain and along its roads (task 0847d, study 0598 V6): the fine ground in the scene. The sums:
``core/terrain_marks.py`` (potholes, ruts, unevenness) and ``core/road_way.py`` (a way along the roads).

What a wheel feels (``feel`` – ``vehicle_ride.fine`` asks it)
    The terrain, its marks and its kinds' own unevenness every 10 cm (5 cm where a mark is), and nothing where a road's ribbon
    lies over it: there the ribbon itself counts.
What is drawn (``write``)
    One object per terrain tile ("FR ground fine x,y", in the terrain's collection) with the squares that need it, on exactly
    those heights; the tile's own squares there are hidden (``maker_roads.HIDERS``). A mark is always drawn, the unevenness
    only under the drives of vehicles on their wheels (``corridor``): it is laid at Build.
Kept true
    Everything here is worked out again from the terrain's stamps and the drives: emptied before a save, filled after it,
    after a load, and whenever the terrain writes a tile (``on_tiles``). A handler never makes or removes a datablock
    (CLAUDE.md 8, task 0682): new objects come only with a click (``new=True``).
"""

from __future__ import annotations

import json
import math
import time
import zlib

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import terrain_marks as G
from ..core import roads as R
from ..core import terrain as T
from ..core import vehicle_rig as V
from . import maker_roads as MR
from . import maker_terrain as MT

TAG = "fr_ground_fine"            # on a patch: its tile (tx, ty)
KEY = "fr_ground_fine_key"        # on a patch: what it was written from
SQUARE = "fr_square"              # face attribute: the tile's square a face lies in
PREFIX = "FR ground fine "
WET = (0.50, 0.46, 0.42)          # a hole's or a rut's floor is this much darker
STATS: dict = {}
_WAITING: dict = {}               # scene name -> tiles a running brush stroke changed: drawn at its end


# ------------------------------------------------------------------------------------------------ where a drive goes

def corridor(scene) -> G.Corridor:
    """The ground under every drive of a vehicle on its wheels."""
    from ..core import drive as D
    from ..core import vehicle_ride as VRI
    from . import drive, vehicle_ride
    from . import vehicle_rig as VR
    out = []
    for item in drive.items(scene):
        try:
            ob = drive.thing_of(scene, item)
            rig = vehicle_ride.vehicle_of(scene, ob) if ob is not None and item.ride == "LEAN" else None
            if rig is None:
                continue
            sp = VR.spec(rig)
            if VRI.why_not(sp):
                continue
            at = np.array([V.centre(d) for _i, _s, d in V.stations(sp)], float)
            half = max(abs(at[:, 1]).max() + 0.5, 1.0)
            base = float(np.ptp(at[:, 0]))
            for p in drive.read(item).pieces:
                if len(p.points) < 2:
                    continue
                cv = D.curve_of(p)
                n = max(int(cv.length / 0.5), 2)
                P = np.asarray(cv.point(np.linspace(0.0, cv.length, n + 1)), float)
                d = np.diff(P, axis=0)
                turn = np.diff(np.unwrap(np.arctan2(d[:, 1], d[:, 0])))
                r = 0.5 / max(float(np.abs(turn).max()) if len(turn) else 0.0, 1e-3)
                cut = min(base * base / (2.0 * max(r, base / 2, 0.5)), base)       # (the rear axle cuts the bends)
                more = base * d[[0, -1]] / np.maximum(np.linalg.norm(d[[0, -1]], axis=1, keepdims=True), 1e-9)
                P = np.concatenate([P[:1] - more[:1], P, P[-1:] + more[1:]])
                out.append((P, half + cut + G.Corridor.FADE + 0.2))
        except (ValueError, KeyError, IndexError, TypeError, AttributeError):   # a drive that has no way (yet)
            continue
    return G.Corridor(out)


# ------------------------------------------------------------------------------------------------ what a wheel feels

class Feel:
    """Heights of the terrain ``t`` for ``vehicle_ground.Fine.function``."""

    def __init__(self, t):
        self.t = t
        self.roads = [r for r in MR.drawn(t) if isinstance(r, R.Road)]
        self.hidden: dict = {}

    def every(self, box) -> int:
        """Points as fine as a mark needs, where one is."""
        (x0, y0), (x1, y1), _top = box
        for st in G.of(self.t):
            a = st.bounds()
            if a[0] <= x1 and a[2] >= x0 and a[1] <= y1 and a[3] >= y0:
                return 1
        return 2

    def __call__(self, x, y):
        t = self.t
        out = G.height(t, x, y)
        if t.outline is not None:
            out = np.where(t.inside(x, y), out, np.nan)
        if not self.roads:
            return out
        i = np.clip(np.floor(x / t.step), t.tiles[0] * T.TILE, t.tiles[2] * T.TILE - 1).astype(np.int64)
        j = np.clip(np.floor(y / t.step), t.tiles[1] * T.TILE, t.tiles[3] * T.TILE - 1).astype(np.int64)
        tx, ty = i // T.TILE, j // T.TILE
        for a, b in set(zip(tx.ravel().tolist(), ty.ravel().tolist())):
            if (a, b) not in self.hidden:
                m = R.hidden_faces(t, self.roads, a, b)
                self.hidden[a, b] = m if m.any() else None
            m = self.hidden[a, b]
            if m is not None:
                on = (tx == a) & (ty == b)
                out[on] = np.where(m[j[on] % T.TILE, i[on] % T.TILE], np.nan, out[on])
        return out


def feel(fine, t) -> None:
    """The terrain into the wheels' ground (``core/vehicle_ground.Fine``)."""
    f = Feel(t)
    fine.function(f, t.rect, every=f.every(fine.box()))


def grip(ground, x, y, z=None):
    """Share of a dry road's grip (0 … 1) at points; 1 where the terrain is not what it drives on (``z`` = the way's height)."""
    t = ground.terrain
    x, y = np.asarray(x, float), np.asarray(y, float)
    if t is None:
        return np.ones(x.shape)
    on = t.inside(x, y)
    if z is not None:
        on &= np.abs(t.height(x, y) - z) < 0.25
    return np.where(on, np.minimum(t.grip_at(x, y) / T.KINDS["asphalt"].grip, 1.0), 1.0)


# ------------------------------------------------------------------------------------------------ drawing it

def patches(scene) -> dict:
    """Tile -> its patch object."""
    coll = MT.collection(scene)
    return {tuple(int(v) for v in ob[TAG]): ob for ob in coll.objects if ob.get(TAG) is not None} if coll is not None else {}


def _hides(scene, t, tx, ty):
    """``maker_roads.HIDERS``: the squares a tile's patch draws – read from the patch itself, so they always agree."""
    ob = patches(scene).get((tx, ty))
    if ob is None or not len(ob.data.polygons):
        return None
    a = ob.data.attributes.get(SQUARE)
    if a is None:
        return None
    v = np.empty(len(a.data), np.int32)
    a.data.foreach_get("value", v)
    out = np.zeros(T.TILE * T.TILE, bool)
    out[v] = True
    return out.reshape(T.TILE, T.TILE)


def _key(t, tid, cor, tile) -> str:
    """What a patch is made from: the marks and the ways on its tile, the tile's heights and paint, its road's squares."""
    size = T.TILE * t.step
    x0, y0, x1, y1 = tid[0] * size, tid[1] * size, (tid[0] + 1) * size, (tid[1] + 1) * size

    def meets(b):
        return b[0] <= x1 and b[2] >= x0 and b[1] <= y1 and b[3] >= y0
    parts = [json.dumps(st.to_data(), sort_keys=True, default=str) for st in G.of(t) if meets(st.bounds())]
    c = zlib.crc32(json.dumps(parts).encode())
    for A, D, w in cor.ways:
        near = ((np.minimum(A, A + D) - w <= (x1, y1)) & (np.maximum(A, A + D) + w >= (x0, y0))).all(1)
        if near.any():
            c = zlib.crc32(np.round(np.c_[A[near], D[near]], 3).tobytes() + repr(round(w, 3)).encode(), c)
    win = t.tile_window(*tid)
    c = zlib.crc32(np.ascontiguousarray(t.h[win]).tobytes(), c)
    c = zlib.crc32(np.ascontiguousarray(t.shares[(slice(None), *win)]).tobytes(), c)
    roads = [r for r in MR.drawn(t) if isinstance(r, R.Road) and meets(r.bounds())]
    return f"1 {c:08x} {len(tile.data.materials)} " + " ".join(MR._key(t, r)[:12] for r in roads)


def _wanted(t, cor) -> set:
    size = T.TILE * t.step
    out = cor.tiles(t) if cor else set()
    for st in G.of(t):
        lo, hi = np.split(np.floor(st._boxes() / size).astype(np.int64), 2, axis=1)
        for a, b in set(zip(map(tuple, lo.tolist()), map(tuple, hi.tolist()))):
            out |= {(i, j) for i in range(a[0], b[0] + 1) for j in range(a[1], b[1] + 1)}
    return out & set(t.tile_ids())


def write(scene, ids=None, new: bool = True) -> int:
    """The patches of the tiles ``ids`` (None: all) as the terrain and the drives are now, and the squares under them hidden.
    Returns how many were written. ``new``: patches that are missing are made and empty ones taken away (only with a click)."""
    t = MT.current(scene)
    coll = MT.collection(scene)
    if t is None or coll is None:
        return 0
    t0 = time.perf_counter()
    have = patches(scene)
    if not have and not (new and (G.of(t) or len(scene.fresing.drives))):
        return 0
    cor = corridor(scene)
    want = _wanted(t, cor)
    tiles = MT._tile_map(coll)
    todo = [k for k in sorted(want | set(have)) if ids is None or k in ids]
    changed, gone, blank = [], [], None
    for tid in todo:
        ob, tile = have.get(tid), tiles.get(tid)
        if not MT._full(tile) or (ob is None and (not new or tid not in want)):
            continue
        key = _key(t, tid, cor, tile) if tid in want else ""
        if ob is not None and ob.get(KEY) == key and not (new and not key) and (len(ob.data.polygons) or ob.get("fr_ground_none") == key):
            continue
        near = [r for r in MR.drawn(t) if isinstance(r, R.Road) and _meets(t, r, tid)]
        p = G.patch(t, *tid, cor, R.hidden_faces(t, near, *tid) if near else None) if tid in want else None
        if ob is None:
            if p is None:
                continue
            blank = blank or MT._Blank(list(tile.data.materials))
            ob = _new(coll, t, tid, blank)
            if t.outline is not None:
                from . import place_outline
                if edge := tile.modifiers.get(place_outline.MOD):
                    place_outline._attach(ob, edge.node_group)
        _fill(ob, tile, p)
        ob[KEY] = key
        ob["fr_ground_none"] = key if p is None else ""
        changed.append(tid)
        if p is None and new:
            gone.append(ob)
    if blank is not None:
        blank.done()
    if gone:
        MT._remove_objects(gone)
    if changed:
        MR.holes(scene, changed, t)
    STATS.update(seconds=time.perf_counter() - t0, tiles=len(changed),
                 faces=sum(len(o.data.polygons) for o in patches(scene).values()))
    return len(changed)


def _meets(t, r, tid) -> bool:
    size = T.TILE * t.step
    return r.meets((tid[0] * size - 1.0, tid[1] * size - 1.0, (tid[0] + 1) * size + 1.0, (tid[1] + 1) * size + 1.0))


def _new(coll, t, tid, blank):
    name = f"{PREFIX}{tid[0]},{tid[1]}"
    ob = bpy.data.objects.new(name, blank.mesh(name))
    ob[TAG] = tid
    ob.location = (tid[0] * T.TILE * t.step, tid[1] * T.TILE * t.step, 0.0)
    ob.hide_select = True
    coll.objects.link(ob)
    return ob


def _colours(me, name: str) -> np.ndarray:
    a = np.empty(MT.TILE_POINTS * 4, np.float32)
    me.attributes[name].data.foreach_get("color", a)
    return a.reshape(T.TILE + 1, T.TILE + 1, 4)


def _fill(ob, tile, p) -> None:
    """A patch's mesh written in place: its points and faces, the tile's ground looks between the tile's points."""
    from . import ground_pieces
    me = ob.data
    me.clear_geometry()
    if p is None:
        return
    F = np.ascontiguousarray(p.faces.reshape(-1), dtype=np.int32)
    me.vertices.add(len(p.co))
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(p.co, np.float32).reshape(-1))
    me.loops.add(len(F))
    me.attributes[".corner_vert"].data.foreach_set("value", F)
    me.polygons.add(len(p.faces))
    me.polygons.foreach_set("loop_start", np.arange(0, len(F), 4, dtype=np.int32))
    slots = np.empty(len(tile.data.polygons), np.int32)
    tile.data.polygons.foreach_get("material_index", slots)
    me.polygons.foreach_set("material_index", slots[p.square])
    me.update(calc_edges=True)
    MT._attr(me, "custom_normal", "FLOAT_VECTOR").data.foreach_set("vector", np.ascontiguousarray(p.normal, np.float32).ravel())
    for name in (*MT.LEVELS, MT.VARY, MT.TINT):
        v = G.between(_colours(tile.data, name).astype(np.float64), p.at[:, 1], p.at[:, 0])
        if name == MT.TINT:
            v[:, :3] *= 1.0 - p.dark[:, None] * (1.0 - np.array(WET))
        MT._attr(me, name, "FLOAT_COLOR").data.foreach_set("color", np.ascontiguousarray(v, np.float32).ravel())
    for name, kind, v in ((SQUARE, "INT", p.square.astype(np.int32)),
                          (ground_pieces.FINE, "FLOAT", np.where(p.mid, 0.25, 1.0).astype(np.float32))):
        a = me.attributes.get(name) or me.attributes.new(name, kind, "FACE")
        a.data.foreach_set("value", v)
    me.update()


# ------------------------------------------------------------------------------------------------ kept true

def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the patches on the written tiles; during a brush stroke only at its end."""
    from . import ops_maker_terrain as OMT
    if not ids or not patches(scene):
        return
    ids = {(int(i[0]), int(i[1])) for i in ids}
    if OMT._TOOL.get("stroking"):
        _WAITING.setdefault(scene.name, set()).update(ids)
        return
    write(scene, ids, new=False)


def stroke_end(scene) -> None:
    ids = _WAITING.pop(scene.name, None)
    if ids:
        write(scene, ids, new=False)


def change(scene, fn):
    """ONE change of the marks (``fn(t)``): the terrain, the roads' ribbons and the patches after it. A refusal is raised in
    words and changes nothing."""
    t = MT.current(scene)
    if t is None:
        raise T.TerrainError("There is no ground to mark: make the terrain first")
    out = fn(t)
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    write(scene)
    return out


def add_holes(scene, points, reach: float, size: float, depth: float, amount: float = 0.5, seed: int | None = None):
    """Potholes along a stroke (world x, y; metres); returns the stamp."""
    def fn(t):
        sid = G.free_id(t, "Potholes")
        n = seed if seed is not None else 1 + len(G.of(t))
        P = _inside(t, points)
        return t.add_stamp(G.Potholes(sid, G.holes_along(P, reach, size, depth, n, amount)))
    return change(scene, fn)


def add_ruts(scene, points, gauge: float, width: float, depth: float, seed: int | None = None):
    """Ruts along a stroke; ``gauge`` 0 = one track. Returns the stamp."""
    def fn(t):
        n = seed if seed is not None else 1 + len(G.of(t))
        pts = tuple((round(float(x), 3), round(float(y), 3)) for x, y in _inside(t, points))
        return t.add_stamp(G.Ruts(G.free_id(t, "Ruts"), pts, float(gauge), float(width), float(depth), n))
    return change(scene, fn)


def fill(scene, points, reach: float) -> int:
    """The marks under a stroke filled up again; returns how many."""
    return change(scene, lambda t: G.fill(t, points, reach))


def _inside(t, points) -> np.ndarray:
    P = np.asarray(points, float).reshape(-1, 2)
    P = P[t.inside(*P.T)]
    if not len(P):
        raise T.TerrainError("That is beside the terrain")
    from ..core import workshop_site as S
    hard = np.zeros(len(P), bool)
    for st in t.stamps:
        if st.KIND == "building" or (st.KIND == "yard" and st.slab):
            for poly in st.polys if st.KIND == "building" else [st.poly]:
                hard |= S._inside(P[:, 0], P[:, 1], poly)
    if hard.mean() > 0.5:
        raise T.TerrainError("There is a paved yard or a floor there: potholes and ruts go in the ground, a road or a gravel yard")
    return P


@persistent
def save_pre(*_args) -> None:
    full = [ob for _sc, coll in MT._terrains() for ob in coll.objects
            if ob.get(TAG) is not None and ob.data is not None and len(ob.data.vertices)]
    if not full or MT._blocked():                # (asked only when there is something: the question itself marks a newer project)
        return
    for ob in full:
        ob.data.clear_geometry()


def _refill() -> None:
    _WAITING.clear()
    for sc, _coll in MT._terrains():
        have = patches(sc)
        if any(not len(ob.data.vertices) and not (ob.get("fr_ground_none") and ob["fr_ground_none"] == ob.get(KEY))
               for ob in have.values()) and MT.current(sc) is not None:
            write(sc, set(have), new=False)


@persistent
def refill(*_args) -> None:
    """After a save, a load, an undo: patches that are empty are filled again, in place."""
    _refill()


_HANDLERS = (("save_pre", save_pre), ("save_post", refill), ("load_post", refill), ("undo_post", refill), ("redo_post", refill))


def register() -> None:
    from . import ops_maker_terrain as OMT
    if on_tiles not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(on_tiles)
    if stroke_end not in OMT.STROKE_END:
        OMT.STROKE_END.append(stroke_end)
    if _hides not in MR.HIDERS:
        MR.HIDERS.append(_hides)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    from . import ops_maker_terrain as OMT
    for lst, fn in ((MT.AFTER_UPDATE, on_tiles), (OMT.STROKE_END, stroke_end), (MR.HIDERS, _hides),
                    *((getattr(bpy.app.handlers, n), f) for n, f in _HANDLERS)):
        while fn in lst:
            lst.remove(fn)
    _WAITING.clear()


# ------------------------------------------------------------------------------------------------ water on the way

def ford(t, xy, z) -> tuple | None:
    """(greatest depth in metres, (x, y) there) of the water that wheels at ``xy`` (n, 2) standing at heights ``z`` go through, or
    None. Read from the terrain's ponds, lakes and rivers."""
    from ..core import water as W
    xy, z = np.asarray(xy, float).reshape(-1, 2), np.asarray(z, float).ravel()
    body = W.sync(t)
    best = None
    for b in body.bodies:
        r, c = b.win
        fi, fj = (xy[:, 0] - t.origin[0]) / t.step - c.start, (xy[:, 1] - t.origin[1]) / t.step - r.start
        i, j = np.round(fi).astype(np.int64), np.round(fj).astype(np.int64)
        on = (i >= 0) & (j >= 0) & (i < b.wet.shape[1]) & (j < b.wet.shape[0])
        if t.outline is not None:
            on &= t.inside(*xy.T)
        on[on] = b.wet[j[on], i[on]]
        if not on.any():
            continue
        d = np.where(on, b.surface[np.clip(j, 0, b.wet.shape[0] - 1), np.clip(i, 0, b.wet.shape[1] - 1)] - z, -math.inf)
        k = int(d.argmax())
        if d[k] > 0.005 and (best is None or d[k] > best[0]):
            best = (float(d[k]), (float(xy[k, 0]), float(xy[k, 1])))
    return best
