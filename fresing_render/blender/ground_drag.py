"""Drag anything over the ground (task 0797): the work behind ``ops_ground_drag.py``, without a window.

What moves (``what_moves``)
    The top of what is selected: a whole model, a prop, or a subassembly that is unlocked. The locks of an import stay as
    they are: for a locked part or subassembly the whole machine it is in is offered (``offered`` = True), and the machine
    goes with its locks on. The move itself is Place's (``place.move``): the CAD place, joints and axes go along, a
    built animation is taken off first, Build and a model update keep the place.

The ground (``Ground``)
    Everything shown that is not the thing itself and does not hang on it: the terrain (read from its numbers,
    ``core/terrain.py``), the surroundings' floors, quays and decks, a workshop, other machines and props. Left out: water,
    sky, plants, hoses, labels and what the app only draws. A point's ground is the highest face looking up at or below
    a start height; a point that starts inside a solid falls through it. The boxes are the click ray's
    (``hover.box_index``), so a step looks only at what lies under the thing.

Which level (``Drag.put``)
    First the thing's own height: from ``CLIMB`` above its lowest point downwards, so under a roof it stays under the
    roof and it walks up a kerb, a ramp or a slope. When less than half of its feet find ground there (over the quay's
    edge, inside a ship's side), the face the mouse points at counts; without one the next level below, then above.
    ``other_level`` (Page Up / Page Down) takes the next level by hand.

Upright or leaning
    ``core/ground_place.py`` puts it down. The choice is kept per thing in ONE custom property (``KEY``, JSON) with what is
    needed to stand it upright again and to see that the ground under it changed (``changed``): nothing moves by itself.
"""

from __future__ import annotations

import json
import math
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import ground_place as G
from ..core import site_move, units_text as ut
from ..core.words import plural
from . import build, hover, place

KEY = "fr_ground"                 # on the thing: {"mode", "off", "up", "lean", "at", "on", "m"}
CLIMB = 1.0                       # m: how far above its lowest point it looks for ground first
DROP = 1.0                        # m: ground this far below its feet still is its own height
REAL_PARTS = 300                  # up to this many parts follow the mouse for real …
REAL_FILE = 8000                  # … in a file of at most this many objects (study 0756's measurements)
CHANGED = 0.002                   # m: ground that moved this much under it = "the ground under it changed"
STATS: dict = {}                  # the last drag's times (the PC check, the report)
NOT_GROUND_ENV = {"sea", "sea_cut", "hull_foam", "spray", "photo_dome", "soil", "lights", "root"}
VEHICLES = ("forklift", "truck", "trailer", "van", "car", "excavator", "loader", "tractor", "trolley", "reach truck",
            "heftruck", "vrachtwagen", "aanhanger", "stapler", "lkw", "anhänger", "bagger")


# ----------------------------------------------------------------------------------------------- what moves

def name_of(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def is_prop(ob) -> bool:
    return bool(ob.get("fr_prop"))


def _top_prop(ob):
    p = ob
    while p is not None:
        if is_prop(p):
            return p
        p = p.parent
    return None


def what_moves(context, offer: bool = True) -> tuple:
    """(objects, offered, why): what a drag takes – or [] and the reason in words. ``offered``: the whole machine of
    a selected part that is locked itself."""
    from . import lock
    scene = getattr(context, "scene", None)
    if scene is None or getattr(scene, "fresing", None) is None:
        return [], False, "No project is open"
    if lock.ON[0]:
        return [], False, lock.MESSAGE
    if context.mode != "OBJECT":
        return [], False, "Leave the edit mode first"
    props = []
    for ob in context.selected_objects:
        p = _top_prop(ob)
        if p is not None and p not in props:
            props.append(p)
    objs = place.movers(context)
    out, offered = [], False
    for ob in objs:
        if place.is_root(ob) or not place.locked(ob):
            top = ob
        elif offer:
            top, offered = build.model_root_of(ob) or ob, True
        else:
            continue
        if top not in out:
            out.append(top)
    # a subassembly under a machine that goes as a whole goes with it
    names = {o.name for o in out if place.is_root(o)}
    out = [o for o in out if place.is_root(o) or getattr(build.model_root_of(o), "name", "") not in names]
    held = [p for p in props if all(p.lock_location)]
    out += [p for p in props if p not in held]
    if not out:
        if held:
            return [], False, f"'{held[0].name}' is locked (Blender's own lock on its place)"
        if objs:
            return [], False, f"'{name_of(objs[0])}' is locked in place – select the whole machine, or unlock it"
        return [], False, "Select a machine, a subassembly or a prop first: click it in the view"
    return out, offered, ""


def members(scene, objs) -> dict:
    """{name: object} of everything that goes along: what is under the things in the CAD tree or in Blender. (The
    objects themselves: finding one by its name among 25,000 takes Blender 0.7 ms, 35 s for a whole ship.)"""
    from . import logic, tree_maps
    out = {o.name: o for o in objs}
    models = [o for o in objs if o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if models:
        tree = logic.cached_tree(scene)
        for o in models:
            out.update((d.name, d) for d in tree.descendants(o))
    maps = tree_maps.Maps()
    todo = list(out.values())
    while todo:
        o = todo.pop()
        for c in maps.children(o):
            if c.name not in out:
                out[c.name] = c
                todo.append(c)
    return out


# ------------------------------------------------------------------------------------------- the thing's shape

_UNDER: dict = {}                 # key -> Underside (the last few)


def _tris_of(me) -> np.ndarray:
    """(t, 3) vertex numbers of a mesh's triangles."""
    n = len(me.polygons)
    if len(me.loops) == 3 * n:
        idx = np.empty(3 * n, dtype=np.int32)
        me.loops.foreach_get("vertex_index", idx)
        return idx.reshape(-1, 3)
    me.calc_loop_triangles()
    idx = np.empty(3 * len(me.loop_triangles), dtype=np.int32)
    me.loop_triangles.foreach_get("vertices", idx)
    return idx.reshape(-1, 3)


def _points_of(me) -> np.ndarray:
    co = np.empty(3 * len(me.vertices), dtype=np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3).astype(np.float64)


def _shapes(scene, obs) -> list:
    """[(object, matrix, local lo, local hi, evaluated?)] of everything of the thing that has a shape and is shown."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob in obs:
        if ob.type == "EMPTY" and ob.instance_type == "COLLECTION" and ob.instance_collection is not None:
            if ob.visible_get():
                off = Matrix.Translation(-ob.instance_collection.instance_offset)
                for c in ob.instance_collection.all_objects:
                    if c.type == "MESH" and c.data is not None and len(c.data.polygons):
                        lo, hi = hover._mesh_box(c.data)
                        out.append((c, ob.matrix_world @ off @ c.matrix_world, lo, hi, False))
            continue
        if ob.type != "MESH" or ob.data is None or not ob.visible_get() or _only_drawn(ob):
            continue
        if len(ob.modifiers):
            c = np.array([tuple(v) for v in ob.evaluated_get(dg).bound_box], dtype=np.float64)
            if len(c) and np.ptp(c, axis=0).max() > 0:
                out.append((ob, ob.matrix_world.copy(), c.min(axis=0), c.max(axis=0), True))
        elif len(ob.data.polygons):
            lo, hi = hover._mesh_box(ob.data)
            out.append((ob, ob.matrix_world.copy(), lo, hi, False))
    return out


def _only_drawn(ob) -> bool:
    """Something the app only draws or a flat sticker: no foot to stand on, no ground either."""
    if ob.get("fr_decal") or ob.display_type in ("WIRE", "BOUNDS"):
        return True
    return False


def _soft(ob) -> bool:
    """A hose, a cable, a chain the app bends: it hangs, nothing stands on it."""
    return any(m.type == "NODES" and m.name.startswith(("FR flex", "FR cable", "FR spool")) for m in ob.modifiers)


def _mesh_arrays(ob, evaluated: bool) -> tuple:
    if not evaluated:
        return _points_of(ob.data), _tris_of(ob.data)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        return _points_of(me), _tris_of(me)
    finally:
        ev.to_mesh_clear()


class Thing:
    """What is dragged: its members, how it stands upright, its underside in body coordinates (``core/ground_place``).
    ``U`` turns it upright from how it stands now, about ``A`` (its own origin)."""

    def __init__(self, scene, objs):
        t0 = time.perf_counter()
        self.scene, self.objs = scene, list(objs)
        mine = members(scene, objs)
        self.names = set(mine)
        self.data = stored(objs[0]) if len(objs) == 1 else {}
        self.A = np.array(objs[0].matrix_world.translation, dtype=np.float64)
        self.U, self.up_known = _upright(objs[0], self.data)
        self.forward = _forward(objs[0], self.U)
        shapes = _shapes(scene, mine.values())
        soft = [s for s in shapes if not _soft(s[0])]
        shapes = soft or shapes
        if not shapes:
            raise RuntimeError(f"'{name_of(objs[0])}' shows no part to stand on: show it first")
        self.shapes = shapes
        W = np.array([s[1] for s in shapes], dtype=np.float64)
        lo, hi = np.array([s[2] for s in shapes]), np.array([s[3] for s in shapes])
        B = np.eye(4)
        B[:3, :3], B[:3, 3] = self.U, -self.U @ self.A
        self.B = B                                               # world (as it stands now) -> body
        M = B @ W
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        c = np.einsum("nij,nj->ni", M[:, :3, :3], mid) + M[:, :3, 3]
        h = np.einsum("nij,nj->ni", np.abs(M[:, :3, :3]), half)
        self.boxes = (c - h, c + h)
        self.under, self.owners = self._underside(M)
        # what its body box really is: from the parts' boxes, its bottom from the points
        self.lo = np.array([*(c - h)[:, :2].min(axis=0), self.under.lo[2]])
        self.hi = (c + h).max(axis=0)
        self.centre = np.array([*self.under.centre, self.under.lo[2]])
        self.seconds = time.perf_counter() - t0
        got = stance_of(scene, self)
        self.found_mode, self.why = got
        if len(objs) == 1:
            MODE[objs[0].name] = got
        self.mode = self.data.get("mode") or got[0]
        self.offset = float(self.data.get("off") or 0.0)

    def _underside(self, M) -> tuple:
        key = (tuple(sorted(o.name for o in self.objs)), len(self.shapes),
               tuple((getattr(s[0].data, "session_uid", 0), len(getattr(s[0].data, "vertices", ())))
                     for s in self.shapes),
               np.round(M, 5).tobytes() if len(M) < 20000 else np.round(M[::7], 5).tobytes())
        key = hash(key)
        got = _UNDER.get(key)
        if got is not None:
            return got
        zl, zh = self.boxes[0][:, 2], self.boxes[1]
        band = G.band_of(self.boxes[0].min(axis=0), zh.max(axis=0))
        limit = float(zl.min()) + band
        read: dict = {}
        cache: dict = {}
        for _ in range(4):
            for i in np.nonzero(zl <= limit)[0].tolist():
                if i in read:
                    continue
                ob, _w, _lo, _hi, ev = self.shapes[i]
                k = None if ev else ob.data.session_uid
                arr = cache.get(k) if k is not None else None
                if arr is None:
                    arr = _mesh_arrays(ob, ev)
                    if k is not None:
                        cache[k] = arr
                co, tri = arr
                p = co @ M[i][:3, :3].T + M[i][:3, 3]
                near = p[:, 2][tri].min(axis=1) <= limit if len(tri) else np.zeros(0, bool)
                read[i] = p[tri[near]]
            low = min((float(t[:, :, 2].min()) for t in read.values() if len(t)), default=None)
            if low is not None and low + band <= limit + 1e-9:
                break
            limit = (low if low is not None else limit) + band
        ids = [i for i in read if len(read[i])]
        if not ids:
            raise RuntimeError(f"'{name_of(self.objs[0])}' has no faces to stand on")
        tris = np.concatenate([read[i] for i in ids])
        own = np.repeat(np.array(ids), [len(read[i]) for i in ids])
        lo, hi = self.boxes[0].min(axis=0), self.boxes[1].max(axis=0)
        lo[2] = tris[:, :, 2].min()                               # (the boxes of turned parts reach lower than they do)
        u = G.underside(tris, own, box=(lo, hi))
        if len(_UNDER) > 3:
            _UNDER.pop(next(iter(_UNDER)))
        _UNDER[key] = (u, own)
        return u, own

    # ---- places ----
    def now(self) -> tuple:
        """(x, y, bottom) of its middle as it stands now."""
        c = np.linalg.inv(self.B) @ np.array([*self.centre, 1.0])
        return float(c[0]), float(c[1]), float(c[2])

    def delta(self, st: G.Stand) -> Matrix:
        """The world move that brings it from where it stands now to ``st``."""
        return Matrix((st.matrix @ self.B).tolist())


def _rot(m) -> np.ndarray:
    r = np.array(m.to_3x3(), dtype=np.float64)
    n = np.linalg.norm(r, axis=0)
    r = r / np.where(n > 1e-12, n, 1.0)
    return r


def _upright(ob, data) -> tuple:
    """(the 3x3 world turn that stands ``ob`` upright from how it is now, known?). A thing the last drag leant is
    stood up again about the same heading; any other thing stands upright as it is."""
    up, lean = data.get("up"), float(data.get("lean") or 0.0)
    if not up or lean < 1e-3:
        return np.eye(3), False
    n = _rot(ob.matrix_world) @ np.array(up, dtype=np.float64)
    L = np.linalg.norm(n)
    if not L > 1e-9:
        return np.eye(3), False
    n = n / L
    now = math.degrees(math.acos(max(-1.0, min(1.0, float(n[2])))))
    if abs(now - lean) > 0.1:                                    # turned by hand since: that is its own place now
        return np.eye(3), False
    f = _axis_like(ob, up)
    lean_m = G.tilt(-n[0] / n[2], -n[1] / n[2], (f[0], f[1]))
    return lean_m.T, True


def _axis_like(ob, up) -> np.ndarray:
    """The world direction (now) of the thing's own axis that lies flattest when it stands upright: its heading."""
    a = np.abs(np.asarray(up, dtype=np.float64))
    return _rot(ob.matrix_world)[:, int(np.argmin(np.round(a, 3)))]


def _forward(ob, U) -> tuple:
    r = U @ _rot(ob.matrix_world)
    k = int(np.argmin(np.round(np.abs(r[2]), 3)))
    f = r[:, k]
    return (float(f[0]), float(f[1])) if math.hypot(f[0], f[1]) > 1e-6 else (1.0, 0.0)


# ------------------------------------------------------------------------------------------ wheels or not

def _round_face(ob, M, zlo: float):
    """(height of the axis over ``zlo``, radius) of the round face about a lying axis that reaches lowest, or None."""
    me = ob.data
    if me is None or "fr_axes" not in me or "fr_axis_faces" not in me:
        return None
    from ..core import axis_radii
    faces, axes = list(me["fr_axis_faces"]), list(me["fr_axes"])
    own = axis_radii.of_mesh(me)
    best = None
    s = float(np.linalg.norm(M[:3, 0]))
    for k in range(0, len(faces), 3):
        idx = faces[k + 2]
        a = axes[idx * 7: idx * 7 + 7]
        if len(a) < 7:
            continue
        d = M[:3, :3] @ np.array(a[3:6])
        d = d / (np.linalg.norm(d) or 1.0)
        if abs(d[2]) > 0.05:
            continue
        r = abs(axis_radii.radius_of(axes, own, k // 3, idx)) * s
        z = float((M[:3, :3] @ np.array(a[0:3]) + M[:3, 3])[2]) - zlo
        if r > 0 and (best is None or abs(z - r) < abs(best[0] - best[1])):
            best = (z, r)
    return best


def stance_of(scene, thing) -> tuple:
    """(mode, why): does this thing follow the ground by itself? From the parts its feet belong to."""
    ob = thing.objs[0]
    if len(thing.objs) > 1:
        return G.UPRIGHT, "several things at once stay upright"
    if is_prop(ob):
        kind = str(ob.get("fr_prop"))
        words = f" {name_of(ob).lower()} "
        if kind == "TOOL_TROLLEY" or any(f" {w}" in words.replace("_", " ") for w in VEHICLES):
            return G.stance((), on_wheels=True)
        return G.UPRIGHT, "nothing says it has wheels or tracks"
    u = thing.under
    own = u.owner[u.feet]
    feet = []
    for i in sorted({int(k) for k in own if k >= 0}):
        part, _w, _lo, _hi, _ev = thing.shapes[i]
        M = thing.B @ np.array(thing.shapes[i][1], dtype=np.float64)
        rf = _round_face(part, M, float(u.lo[2]))
        mid = (thing.boxes[0][i] + thing.boxes[1][i]) / 2
        names = [name_of(part)]
        p = build.logical_parent(part)
        if p is not None and not place.is_root(p):
            names.append(name_of(p))
        name = next((n for n in names if G.rolls_by_name(n)), names[0])
        feet.append(G.Foot(name, any(m.name.startswith("FR track") for m in part.modifiers), (mid[0], mid[1]),
                           *(rf or (None, None))))
    return G.stance(feet)


# ------------------------------------------------------------------------------------------------ the ground

def _is_ground(ob) -> bool:
    if _only_drawn(ob):
        return False
    from . import maker_terrain, world
    if maker_terrain.is_tile(ob):
        return False                                             # read from the terrain's own numbers
    role = ob.get("fr_env")
    if role is not None:
        return role not in NOT_GROUND_ENV
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        return not _soft(ob)
    if ob.get("fr_prop") or ob.get("fr_ws_part") or ob.get("fr_road") is not None or ob.get("fr_house"):
        return True
    if ob.name == world.FLOOR_NAME:
        return True
    if ob.get("fr_terrain_water") is not None or ob.get("fr_scatter_layer") is not None:
        return False
    return not (ob.name.startswith("FR ") or any(m.type == "NODES" for m in ob.modifiers))


class _Solid:
    """One object the rays may meet: ``down(x, y, z)`` = its highest face looking up at or below z, or None."""
    __slots__ = ("ob", "cast", "mw", "mi", "dl", "scale", "nz", "ox", "row")

    def __init__(self, ob, mw, dg=None, bvh=None):
        self.ob = ob
        self.mw = mw
        self.mi = mw.inverted()
        d = self.mi.to_3x3() @ Vector((0.0, 0.0, -1.0))
        self.dl = d.normalized()
        self.nz = self.mi.to_3x3().transposed().row[2].copy()
        self.row = mw.row[2].copy()
        if bvh is not None:
            def cast(o, v):
                loc, n, i, _d = bvh.ray_cast(o, v)
                return loc is not None, loc, n, i
        else:
            def cast(o, v, ob=ob, dg=dg):
                return ob.ray_cast(o, v, depsgraph=dg)
        self.cast = cast

    def down(self, x, y, z, up_only=True):
        o = self.mi @ Vector((x, y, z))
        for _ in range(24):
            hit, loc, n, _i = self.cast(o, self.dl)
            if not hit:
                return None
            r = self.row
            wz = r[0] * loc[0] + r[1] * loc[1] + r[2] * loc[2] + r[3]
            if n.dot(self.nz) > 1e-6:
                return wz
            o = self.mi @ Vector((x, y, wz - 1e-4))              # came out below a solid: look on under it
        return None


_BVH: dict = {}


def _bvh(me):
    k = (me.session_uid, len(me.polygons))
    if k not in _BVH:
        from mathutils.bvhtree import BVHTree
        if len(_BVH) > 60:
            _BVH.clear()
        _BVH[k] = BVHTree.FromPolygons([tuple(p) for p in _points_of(me)], _tris_of(me).tolist(), all_triangles=True)
    return _BVH[k]


class Ground:
    """What a thing (``skip`` = its members' names) can stand on, for one moment of the scene."""

    def __init__(self, scene, skip=(), only=None):
        t0 = time.perf_counter()
        from . import maker_terrain
        self.scene = scene
        self.dg = bpy.context.evaluated_depsgraph_get()
        self.terrain = maker_terrain.current(scene)
        if self.terrain is not None and not any(o.visible_get() for o in maker_terrain.tiles(scene)):
            self.terrain = None
        self.floor = float(place.floor_z(scene))
        objs, lo, hi = [], [], []
        if only is None:
            idx = hover.box_index(scene, self.dg, build_now=True)
            if idx is not None:
                keep = [i for i, o in enumerate(idx.objs) if o.name not in skip and _is_ground(o)]
                objs = [(idx.objs[i], None) for i in keep]
                lo, hi = [idx.boxes.lo[keep]], [idx.boxes.hi[keep]]
            pool = scene.objects if len(scene.objects) < 3000 else _props(scene)
        else:
            pool = [o for o in (scene.objects.get(n) for n in only) if o is not None and o.name not in skip]
            for o in pool:
                if o.type == "MESH" and o.visible_get() and _is_ground(o):
                    c = np.array([tuple(o.matrix_world @ Vector(v)) for v in o.bound_box])
                    objs.append((o, None))
                    lo.append(c.min(axis=0)[None] - 1e-5)
                    hi.append(c.max(axis=0)[None] + 1e-5)
        for ob in pool:                                            # a library prop: its collection's shapes
            if ob.type != "EMPTY" or ob.instance_type != "COLLECTION" or ob.instance_collection is None:
                continue
            if ob.name in skip or not ob.visible_get() or not is_prop(ob):
                continue
            off = Matrix.Translation(-ob.instance_collection.instance_offset)
            for c in ob.instance_collection.all_objects:
                if c.type != "MESH" or not len(c.data.polygons):
                    continue
                M = ob.matrix_world @ off @ c.matrix_world
                a, b = hover._mesh_box(c.data)
                k = np.array([tuple(M @ Vector((x, y, z))) for x in (a[0], b[0]) for y in (a[1], b[1])
                              for z in (a[2], b[2])])
                objs.append((ob, (c.data, M)))
                lo.append(k.min(axis=0)[None])
                hi.append(k.max(axis=0)[None])
        self.objs = objs
        self.lo = np.concatenate(lo) if len(objs) else np.zeros((0, 3))
        self.hi = np.concatenate(hi) if len(objs) else np.zeros((0, 3))
        self.solids: dict = {}
        self.rays = 0
        self.seconds = time.perf_counter() - t0

    def solid(self, i) -> _Solid:
        s = self.solids.get(i)
        if s is None:
            ob, inst = self.objs[i]
            s = (_Solid(ob, ob.matrix_world.copy(), dg=self.dg) if inst is None
                 else _Solid(ob, inst[1], bvh=_bvh(inst[0])))
            self.solids[i] = s
        return s

    def under(self, xy, start: float) -> tuple:
        """(heights, who) of points (n, 2): the ground at or below ``start`` – the terrain always counts, also above it.
        ``who`` = the number of the object, -1 the terrain, -2 nothing (the height is then the floor's)."""
        xy = np.asarray(xy, dtype=np.float64).reshape(-1, 2)
        n = len(xy)
        z, who = np.full(n, -np.inf), np.full(n, -2, dtype=np.int64)
        if self.terrain is not None and n:
            x0, y0, x1, y1 = self.terrain.rect
            inside = (xy[:, 0] >= x0) & (xy[:, 0] <= x1) & (xy[:, 1] >= y0) & (xy[:, 1] <= y1)
            if inside.any():
                z[inside] = self.terrain.height(xy[inside, 0], xy[inside, 1])
                who[inside] = -1
        if len(self.lo) and n:
            a, b = xy.min(axis=0), xy.max(axis=0)
            cand = np.nonzero((self.lo[:, 0] <= b[0]) & (self.hi[:, 0] >= a[0]) & (self.lo[:, 1] <= b[1])
                              & (self.hi[:, 1] >= a[1]) & (self.lo[:, 2] <= start))[0]
            if len(cand):
                cand = cand[np.argsort(-np.minimum(self.hi[cand, 2], start), kind="stable")]
                lo, hi = self.lo[cand], self.hi[cand]
                for k in range(len(cand)):
                    top = min(hi[k, 2], start)
                    on = np.nonzero((xy[:, 0] >= lo[k, 0]) & (xy[:, 0] <= hi[k, 0]) & (xy[:, 1] >= lo[k, 1])
                                    & (xy[:, 1] <= hi[k, 1]) & (z < top))[0]
                    if not len(on):
                        continue
                    s = self.solid(int(cand[k]))
                    from_z = min(start, float(hi[k, 2]) + 0.01)
                    self.rays += len(on)
                    for i in on.tolist():
                        got = s.down(xy[i, 0], xy[i, 1], from_z)
                        if got is not None and got > z[i] and got <= start + 1e-6:
                            z[i], who[i] = got, int(cand[k])
        none = who == -2
        z[none] = min(self.floor, start)
        return z, who

    def levels(self, x: float, y: float) -> list:
        """[(height, who)] of every face looking up at one spot, the lowest first."""
        out = []
        if self.terrain is not None:
            _z, w = self.under([[x, y]], -1e9)
            if w[0] == -1:
                out.append((float(_z[0]), -1))
        k = np.nonzero((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 1] <= y) & (self.hi[:, 1] >= y))[0]
        for i in k.tolist():
            top = float(self.hi[i, 2]) + 0.01
            s = self.solid(i)
            for _ in range(60):
                got = s.down(x, y, top)
                if got is None:
                    break
                out.append((got, i))
                top = got - 1e-3
        if not out:
            out.append((self.floor, -2))
        out.sort()
        return out

    def ray(self, origin, direction, far: float = 5000.0) -> float | None:
        """The height of the first thing the mouse's ray meets (the dragged thing left out), or None."""
        o, d = np.asarray(origin, dtype=np.float64), np.asarray(direction, dtype=np.float64)
        d = d / (np.linalg.norm(d) or 1.0)
        best, z = far, None
        if self.terrain is not None:
            p = self.terrain.ray(o, d, far)
            if p is not None:
                best, z = float((np.array(p) - o) @ d), float(p[2])
        if len(self.lo):
            with np.errstate(divide="ignore", invalid="ignore"):
                a, b = (self.lo - o) / d, (self.hi - o) / d
            still = np.abs(d) < 1e-12
            out = ((o < self.lo) | (o > self.hi)) & still
            a, b = np.where(still, -np.inf, a), np.where(still, np.inf, b)
            t0, t1 = np.minimum(a, b).max(axis=1), np.maximum(a, b).min(axis=1)
            k = np.nonzero((t1 >= np.maximum(t0, 0.0)) & ~out.any(axis=1))[0]
            for i in k[np.argsort(t0[k], kind="stable")].tolist():
                if t0[i] > best:
                    break
                s = self.solid(i)
                m3 = s.mi.to_3x3()
                hit, loc, _n, _i = s.cast(s.mi @ Vector(o), (m3 @ Vector(d)).normalized())
                if hit:
                    p = s.mw @ loc
                    t = float((np.array(p) - o) @ d)
                    if 0.0 <= t < best:
                        best, z = t, float(p.z)
        return z

    def name(self, who: int) -> str:
        if who == -1:
            return "the terrain"
        if who < 0:
            return "at the floor's height, nothing is there"
        return ground_name(self.objs[who][0])

    def bumps(self, who, box) -> np.ndarray | None:
        """Corners (n, 3) of the objects ``who`` inside the world box (lo, hi): what can stick up between two rays."""
        out = []
        for i in who:
            if i < 0:
                continue
            ob, inst = self.objs[i]
            me, M = (inst if inst is not None else (ob.data, ob.matrix_world))
            if (inst is None and len(ob.modifiers)) or len(me.vertices) > 400_000:
                continue
            m = np.array(M, dtype=np.float64)
            p = _points_of(me) @ m[:3, :3].T + m[:3, 3]
            k = ((p >= box[0]) & (p <= box[1])).all(axis=1)
            if k.any():
                out.append(p[k])
        return np.concatenate(out) if out else None


def _props(scene) -> list:
    from . import surroundings
    return surroundings.props(scene)


def ground_name(ob) -> str:
    """What a ground is called: "the quay", "the workshop's floor", "'Test mill'"."""
    role = ob.get("fr_env")
    if role is not None:
        from . import surroundings
        root = surroundings.root_object()
        kind = str(root.get("fr_kind")) if root is not None else ""
        if role in ("seabed", "stones"):
            return "the seabed"
        try:
            from ..core import surroundings as S
            return f"the {S.KIND[kind].label[0].lower()}{S.KIND[kind].label[1:]}" if kind in S.KIND else "the floor"
        except (AttributeError, KeyError, IndexError):
            return "the floor"
    if ob.get("fr_ws_part"):
        return "the workshop"
    if ob.get("fr_road") is not None:
        return "the road"
    if ob.get("fr_prop"):
        return f"'{ob.name}'"
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        root = build.model_root_of(ob)
        return f"'{name_of(root)}'" if root is not None else f"'{name_of(ob)}'"
    from . import world
    return "the floor" if ob.name == world.FLOOR_NAME else f"'{ob.name}'"


# ---------------------------------------------------------------------------------------- what it catches on

def edges_of(scene, skip, near, reach: float = 40.0) -> list:
    """What a thing can line up with: the sides of other machines and props, the workshop's walls."""
    out = []

    def rect(ob, lo, hi, M, owner):
        c = [M @ Vector((x, y, lo[2])) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
        p = [(v.x, v.y) for v in c]
        if min(math.hypot(q[0] - near[0], q[1] - near[1]) for q in p) > reach + math.hypot(hi[0] - lo[0], hi[1] - lo[1]):
            return
        area = sum(p[i][0] * p[(i + 1) % 4][1] - p[(i + 1) % 4][0] * p[i][1] for i in range(4))
        if area < 0:
            p.reverse()
        for a, b, n in site_move.rect_faces(p):
            out.append(site_move.Edge(a, b, n, owner, "wall"))
    from . import props_place
    for ob in _props(scene)[:200]:
        if ob.name in skip or not ob.visible_get():
            continue
        box = props_place._box(ob)
        if box is not None:
            rect(ob, box[0], box[1], ob.matrix_world, f"'{ob.name}'")
    roots = [r for r in build.model_roots(scene) if r.name not in skip]
    for r in roots[:40]:
        got = _model_box(scene, r)
        if got is not None:
            rect(r, got[0], got[1], r.matrix_world, f"'{name_of(r)}'")
    try:
        from . import maker_workshop
        from ..core import workshop_site as S
        ws = maker_workshop.get(scene)
        for b in S.buildings(ws) if ws is not None else ():
            for poly in b.polys:
                for a, bb, n in site_move._faces(poly, -b.wall_half):       # the walls' inner sides, looking inwards
                    out.append(site_move.Edge(a, bb, (-n[0], -n[1]), f"the {b.name}'s wall", "wall"))
    except Exception as exc:  # noqa: BLE001 - no walls to catch on: the drag goes on
        STATS["walls"] = str(exc)
    return out


_MODEL_BOX: dict = {}


def _model_box(scene, root):
    """(lo, hi) of a model in its root's own frame, from its shown parts' boxes."""
    from . import logic
    parts = [d for d in logic.cached_tree(scene).descendants(root) if d.type == "MESH" and d.data is not None]
    key = (root.name, len(parts))
    inv = np.array(root.matrix_world.inverted_safe())
    got = _MODEL_BOX.get(key)
    if got is not None and got[0] == hover._B["gen"]:
        return got[1]
    vis = [p for p in parts if not p.hide_viewport and len(p.data.vertices)]
    if not vis:
        return None
    M = inv @ np.array([p.matrix_world for p in vis], dtype=np.float64)
    b = [hover._mesh_box(p.data) for p in vis]
    lo, hi = np.array([x[0] for x in b]), np.array([x[1] for x in b])
    c = np.einsum("nij,nj->ni", M[:, :3, :3], (lo + hi) / 2) + M[:, :3, 3]
    h = np.einsum("nij,nj->ni", np.abs(M[:, :3, :3]), (hi - lo) / 2)
    box = ((c - h).min(axis=0), (c + h).max(axis=0))
    _MODEL_BOX[key] = (hover._B["gen"], box)
    return box


# --------------------------------------------------------------------------------------------------- the drag

class Drag:
    """One drag, from the press to the release. Nothing of the project changes before ``release`` (a small thing is
    shown moving for real with its own matrices put back by ``cancel`` / ``release``)."""

    def __init__(self, scene, objs, real: bool | None = None):
        from . import animation
        t0 = time.perf_counter()
        self.scene = scene
        self.thing = Thing(scene, objs)
        self.ground = Ground(scene, self.thing.names)
        x, y, z = self.thing.now()
        self.x0, self.y0, self.z0 = x, y, z
        self.x, self.y, self.turn = x, y, 0.0
        self.level = z - self.thing.offset
        self.mode, self.offset = self.thing.mode, self.thing.offset
        self.edges = edges_of(scene, self.thing.names, (x, y))      # (now: the first mouse step is a step like the others)
        self.placed = site_move.Placed(0.0, 0.0, 0.0)
        self.stand: G.Stand | None = None
        self.on = ""
        self.grab = None                                          # body coordinates of the point the mouse holds
        if real is None:
            o = self.thing.objs
            real = (len(self.thing.names) <= REAL_PARTS and len(scene.objects) <= REAL_FILE
                    and not animation.has_keys(scene) and all(p.parent is None for p in o)
                    and not (len(scene.fresing.flex) or len(scene.fresing.cables)))
        self.real = real
        self.start = {o.name: o.matrix_basis.copy() for o in self.thing.objs}
        self.times: list = []
        self.start_s = time.perf_counter() - t0
        STATS.clear()
        STATS.update(start_s=self.start_s, thing_s=self.thing.seconds, ground_s=self.ground.seconds, real=real,
                     parts=len(self.thing.names), objects=len(scene.objects))

    # ---- the mouse ----
    def take_hold(self, point) -> None:
        """The world point of the thing the mouse pressed on: it stays under the mouse."""
        p = self.thing.B @ np.array([*point, 1.0])
        self.grab = p[:3] - self.thing.centre

    def aim(self, origin, direction, view_dir=None) -> tuple:
        """(x, y) of the thing's middle so the held point lies under the mouse ray – on a level plane at its height;
        looking level (a front or side view), on the upright plane that faces the view."""
        o, d = np.asarray(origin, dtype=float), np.asarray(direction, dtype=float)
        d = d / np.linalg.norm(d)
        st = self.stand
        R = st.matrix[:3, :3] if st is not None else G.turn_z(self.turn)
        g = R @ self.grab if self.grab is not None else np.zeros(3)
        z = (self.level + self.offset) + g[2]
        flat = np.asarray(view_dir if view_dir is not None else d, dtype=float)
        if abs(flat[2]) < 0.08:                                    # a level view: along the picture only
            n = np.array([flat[0], flat[1], 0.0])
            n /= np.linalg.norm(n)
            den = float(d @ n)
            if abs(den) < 1e-6:
                return self.x, self.y
            p = o + d * (float((np.array([self.x, self.y, z]) + [g[0], g[1], 0] - o) @ n) / den)
            return float(p[0] - g[0]), float(p[1] - g[1])
        t = (z - o[2]) / d[2] if abs(d[2]) > 1e-9 else -1.0
        if t <= 0 or t > 5000.0:
            return self.x, self.y                                  # over the horizon: it stays where it is
        p = o + d * t
        return float(p[0] - g[0]), float(p[1] - g[1])

    # ---- putting it there ----
    def _feet(self, x, y) -> np.ndarray:
        u = self.thing.under
        p = (u.pts[u.feet] - self.thing.centre) @ G.turn_z(self.turn).T
        return p[:, :2] + [x, y]

    def _start(self, x, y, pointed=None) -> float:
        """The height the rays start from at (x, y): which level it stands on (the module's text)."""
        feet = self._feet(x, y)
        own = self.level + CLIMB
        z, who = self.ground.under(feet, own)
        drop = max(DROP, 0.3 * self.thing.under.size)
        good = (who != -2) & (z >= self.level - drop)
        if good.mean() >= 0.5:
            return own
        if callable(pointed):
            pointed = pointed()                                    # the mouse's ray: only looked for when it is needed
        if pointed is not None:
            _z, w = self.ground.under(feet, float(pointed) + CLIMB)
            if ((w != -2) & (np.abs(_z - pointed) <= drop)).mean() >= 0.5:
                return float(pointed) + CLIMB
        if abs(self.ground.floor - self.level) <= drop and (good | (who == -2)).mean() >= 0.5:
            return own                                             # over nothing, at the floor's height: a floor too
        if (who != -2).mean() >= 0.5:
            return own
        above = [h for h, w in self.ground.levels(x, y) if h > own and w != -2]
        if above:
            return above[0] + 0.1
        return own

    def put(self, x: float, y: float, turn: float | None = None, snap: bool = False, radius: float = 0.3,
            pointed: float | None = None, fine: bool = False) -> G.Stand:
        """Stand it at (x, y): one mouse step. ``pointed`` = the height of the face under the mouse, if any."""
        t0 = time.perf_counter()
        if turn is not None:
            self.turn = float(turn)
        self.placed = site_move.Placed(x - self.x0, y - self.y0, self.turn)
        if snap:
            self._catch(radius)
            x, y = self.x0 + self.placed.dx, self.y0 + self.placed.dy
        start = self._start(x, y, pointed)
        self._stand(x, y, start, fine)
        self.times.append(time.perf_counter() - t0)
        if self.real and not fine:
            self._show()
        return self.stand

    def _stand(self, x, y, start, fine=False) -> None:
        got: dict = {}

        def ground(p):
            z, who = self.ground.under(p, start)
            got["z"], got["who"], got["p"] = z, who, p
            return z
        bumps = None
        if fine:
            c = self.thing.centre[:2]                             # as far as any corner of it can reach, however turned
            far = float(np.linalg.norm(np.maximum(np.abs(self.thing.lo[:2] - c), np.abs(self.thing.hi[:2] - c)))) + 0.1
            box = np.array([x - far, y - far, -1e9]), np.array([x + far, y + far, start])
            _z, who = self.ground.under(self._feet(x, y), start)
            bumps = self.ground.bumps(sorted({int(w) for w in who}), box)
        st = G.settle(self.thing.under, x, y, self.turn, ground, self.mode, self.offset, fine=fine,
                      forward=self.thing.forward, bumps=bumps)
        self.x, self.y, self.stand = x, y, st
        self.level = float((st.matrix @ np.array([*self.thing.centre, 1.0]))[2]) - self.offset
        w = got["who"]
        real = w[w != -2]
        self.who = sorted({int(i) for i in w})
        self.on = self.ground.name(int(np.bincount(real + 2).argmax()) - 2) if len(real) else self.ground.name(-2)
        self.open = float((w == -2).mean())

    def _catch(self, radius) -> None:
        if self.edges is None:
            self.edges = edges_of(self.scene, self.thing.names, (self.x0, self.y0))
        T = G.turn_z(self.turn)
        lo, hi, c = self.thing.lo, self.thing.hi, self.thing.centre
        # its own box along its heading
        f = np.array([*self.thing.forward, 0.0])
        s = np.array([-f[1], f[0], 0.0])
        o = self.thing.under.outline - c[:2]
        a, b = o @ f[:2], o @ s[:2]
        if not len(o):
            a, b = np.array([lo[0], hi[0]]) - c[0], np.array([lo[1], hi[1]]) - c[1]
        at = np.array([self.x0 + self.placed.dx, self.y0 + self.placed.dy])
        cor = [tuple((T @ (f * p + s * q))[:2] + at) for p, q in ((a.min(), b.min()), (a.max(), b.min()),
                                                                  (a.max(), b.max()), (a.min(), b.max()))]
        F, S_ = T @ f, T @ s
        near = [e for e in self.edges if _near(e, at, 30.0)]
        site_move.catch(self.placed, site_move.rect_faces(cor), near, ((F[0], F[1]), (S_[0], S_[1])), radius)

    def again(self) -> G.Stand:
        """The same spot with another choice (upright / leaning, the height, the turn)."""
        return self.put(self.x, self.y)

    def other_level(self, up: bool) -> bool:
        """Page Up / Page Down: the next face above or below its middle. False: there is none."""
        feet = self._feet(self.x, self.y)
        c = feet.mean(axis=0)
        hs = sorted({round(h, 3) for p in (c, *feet[:4]) for h, _w in self.ground.levels(float(p[0]), float(p[1]))})
        hs = [h for h in hs if (h > self.level + 0.05 if up else h < self.level - 0.05)]
        if not hs:
            return False
        h = hs[0] if up else hs[-1]
        self._stand(self.x, self.y, h + 0.02)
        if self.real:
            self._show()
        return True

    # ---- showing, ending ----
    def _show(self) -> None:
        D = self.thing.delta(self.stand)
        for o in self.thing.objs:
            o.matrix_basis = self._world0(o, D)
            o.update_tag(refresh={"OBJECT"})

    def _world0(self, o, D):
        P = Matrix.Identity(4) if o.parent is None else o.parent.matrix_world @ o.matrix_parent_inverse
        return P.inverted() @ D @ P @ self.start[o.name]

    def put_back(self) -> None:
        if self.real:
            for o in self.thing.objs:
                o.matrix_basis = self.start[o.name]
            bpy.context.view_layer.update()

    def release(self) -> str:
        """Let go: it stands there, looked at closely, and stays (Place's rules). Returns Place's note."""
        t0 = time.perf_counter()
        self.put_back()
        note = ""
        if place._take_build_off(self.scene):
            note = "The built animation was taken off: Build again"
            bpy.context.view_layer.update()
            x, y, turn, level, mode, offset = self.x, self.y, self.turn, self.level, self.mode, self.offset
            self.thing = Thing(self.scene, self.thing.objs)       # it may stand in another pose now
            self.ground = Ground(self.scene, self.thing.names)
            self.x, self.y, self.turn, self.level, self.mode, self.offset = x, y, turn, level, mode, offset
        start = min(self.level + CLIMB, self._start(self.x, self.y))
        self._stand(self.x, self.y, start, fine=True)
        D = self.thing.delta(self.stand)
        move(self.scene, self.thing.objs, D)
        if len(self.thing.objs) == 1:
            keep(self)
        STATS["release_s"] = time.perf_counter() - t0
        if self.times:
            STATS.update(steps=len(self.times), step_ms=1000 * float(np.median(self.times)),
                         step_worst_ms=1000 * max(self.times))
        return note

    def words(self) -> str:
        st = self.stand
        if st is None:
            return ""
        t = G.said(st, lambda v: ut.mm(v, 0), self.on)
        if self.offset:
            t += f" · {ut.mm(abs(self.offset), 0)} {'above' if self.offset > 0 else 'below'} it"
        if 0.02 < self.open < 1.0:
            t += " · part of it hangs over nothing"
        return t


def _near(e, p, reach) -> bool:
    ax, ay = e.a
    dx, dy = e.b[0] - ax, e.b[1] - ay
    L2 = dx * dx + dy * dy
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2)) if L2 > 0 else 0.0
    return math.hypot(ax + t * dx - p[0], ay + t * dy - p[1]) <= reach


def move(scene, objs, D: Matrix) -> None:
    """The move of a release: models and subassemblies by Place's rules, props by their own matrix."""
    models = [o for o in objs if o.get(build.PROP_KIND) in build.MODEL_KINDS]
    if models:
        place.move(scene, models, D)
    for o in objs:
        if o not in models:
            o.matrix_world = D @ o.matrix_world
    bpy.context.view_layer.update()
    scene.fresing.bounds_valid = False


# ------------------------------------------------------------------------------------- what a thing remembers

def stored(ob) -> dict:
    try:
        d = json.loads(ob.get(KEY) or "{}")
        return d if isinstance(d, dict) else {}
    except (TypeError, ValueError):
        return {}


def _store(ob, d: dict) -> None:
    d = {k: v for k, v in d.items() if v not in (None, "", 0, 0.0, [], {})}
    if d:
        ob[KEY] = json.dumps(d, separators=(",", ":"))
    elif KEY in ob:
        del ob[KEY]
    _CHECK.pop(ob.name, None)


def keep(drag: Drag) -> None:
    """Remember how the thing stands (called after the move)."""
    ob, st, th = drag.thing.objs[0], drag.stand, drag.thing
    d = dict(th.data)
    d["mode"] = d.get("mode") if drag.mode == drag.thing.mode else drag.mode
    d["off"] = round(drag.offset, 6)
    r = _rot(ob.matrix_world)
    up_world = st.matrix[:3, 2]                                    # the body's upright, as it leans now
    d["up"] = [round(float(v), 9) for v in r.T @ up_world] if st.leans > 1e-3 else None
    d["lean"] = round(st.leans, 6) if st.leans > 1e-3 else None
    p = np.unique(np.round(st.points, 3), axis=0)
    if len(p) > 12:
        p = p[np.unique(np.linspace(0, len(p) - 1, 12).astype(int))]
    d["at"] = [[round(float(v), 5) for v in q] for q in p]
    d["on"] = sorted({_key_of(drag.ground, i) for i in drag.who if i != -2})[:20]
    d["m"] = [round(float(v), 6) for row in ob.matrix_world for v in row]
    _store(ob, d)


def _key_of(ground, i) -> str:
    return "" if i == -1 else ground.objs[i][0].name               # "" = the terrain


def set_mode(ob, mode: str) -> None:
    d = stored(ob)
    d["mode"] = mode
    _store(ob, d)


def carry_over(ob_old, ob_new) -> None:
    """A model update: the choice, the height and where it stands go to the new object."""
    if KEY in ob_old and ob_old is not ob_new:
        ob_new[KEY] = ob_old[KEY]


def set_height(scene, ob, metres: float) -> None:
    """"Height above it" in Place: kept for the thing; one that stands on the ground already moves at once."""
    d = stored(ob)
    d["off"] = round(float(metres), 6)
    _store(ob, d)
    if d.get("at"):
        stand_again(scene, [ob])


def forget() -> None:
    """Another project: nothing remembered about the last one."""
    for c in (_CHECK, _UNDER, _BVH, _MODEL_BOX, MODE):
        c.clear()


MODE: dict = {}                   # object name -> (upright or leaning by itself, why): what Place shows before a choice


def find_mode(scene, ob) -> str:
    """Whether ``ob`` follows the ground by itself, looked at once (a quiet moment, never while drawing)."""
    if ob.name not in MODE:
        try:
            t = Thing(scene, [ob])
            MODE[ob.name] = (t.found_mode, t.why)
        except RuntimeError as exc:
            MODE[ob.name] = (G.UPRIGHT, str(exc))
    return MODE[ob.name][0]


_CHECK: dict = {}                 # object name -> (hover's generation, changed?)


def changed(scene, ob, look: bool = False) -> bool:
    """Has the ground under ``ob`` changed since it was put there? The answer of the last look; ``look`` = look now
    (the idle timer, tests). A thing moved since by other means has no answer: False."""
    got = _CHECK.get(ob.name)
    if not look:
        return bool(got and got[1])
    d = stored(ob)
    res = False
    if d.get("at") and d.get("m"):
        m = np.array(d["m"], dtype=float).reshape(4, 4)
        if np.abs(np.array(ob.matrix_world) - m).max() < 1e-3 * max(1.0, np.abs(m[:3, 3]).max() / 100.0):
            res = _look(scene, ob, d)
    _CHECK[ob.name] = (hover._B["gen"], res)
    return res


def _look(scene, ob, d) -> bool:
    names = [n for n in d.get("on", ()) if n]
    if any(scene.objects.get(n) is None for n in names):
        return True                                                # what it stood on is gone
    skip = members(scene, [ob])
    small = len(scene.objects) < 3000
    g = Ground(scene, skip, only=None if small else names)
    if "" in d.get("on", ()) and g.terrain is None:
        return True
    p = np.array(d["at"], dtype=float)
    z, _who = g.under(p[:, :2], float(p[:, 2].max()) + 0.5)
    return bool(np.abs(z - p[:, 2]).max() > CHANGED)


def stand_again(scene, objs) -> tuple:
    """Stand things on the ground under them where they are: (moved up by m, words, note)."""
    dr = Drag(scene, objs, real=False)
    z = dr.z0
    dr.put(dr.x, dr.y)
    note = dr.release()
    x = dr.thing.centre
    new = float((dr.stand.matrix @ np.array([*x, 1.0]))[2])
    return new - z, dr.words(), note


# ------------------------------------------------------------------------------ cables to something that stays

def ties(scene, names) -> list:
    """Sentences for hoses and cables with one end on the thing and one on something that stays."""
    out = []
    f = scene.fresing

    def go(ob):
        return ob is not None and ob.name in names
    for it in getattr(f, "flex", ()):
        ends = [e for e in (it.a_part, it.b_part) if e is not None]
        if len(ends) == 2 and go(ends[0]) != go(ends[1]):
            stays = ends[1] if go(ends[0]) else ends[0]
            out.append(f"'{it.name}' also hangs on '{name_of(stays)}', which stays: it is drawn anew between the two")
    for it in getattr(f, "cables", ()):
        on = [c.carrier or c.part for c in it.contacts if (c.carrier or c.part) is not None]
        if on and any(go(o) for o in on) and not all(go(o) for o in on):
            stays = next(o for o in on if not go(o))
            out.append(f"The cable '{it.name}' also runs over '{name_of(stays)}', which stays: check it")
    return out


def tie_words(rows) -> str:
    if not rows:
        return ""
    return rows[0] if len(rows) == 1 else f"{plural(len(rows), 'hose or cable', 'hoses and cables')} also hang on " \
                                          "something that stays: check them"


def drag_to(scene, objs, x: float, y: float, mode: str = "", turn: float = 0.0) -> Drag:
    """One drag without a mouse – taken hold of, put with its middle at (x, y), let go (tour, PC check, pictures)."""
    dr = Drag(scene, list(objs))
    if mode:
        dr.mode = mode
    dr.put(float(x), float(y), float(turn))
    dr.release()
    return dr


def set_up_test(scene) -> dict:
    """The tour's and the PC check's scene: the test crane dragged off its pad onto the hillside, where it leans with
    the ground, and an IBC tank beside it that stays upright. -> {name: its Drag}."""
    from . import build, maker_terrain, surroundings
    maker_terrain.set_up_test(scene)
    crane = build.model_roots(scene)[0]
    tank = surroundings.add_prop(scene, "IBC")
    bpy.context.view_layer.update()
    return {"crane": drag_to(scene, [crane], -28.0, -28.0, G.FOLLOW), "tank": drag_to(scene, [tank], -28.0, -31.5,
                                                                                     G.UPRIGHT)}


def test_camera(scene, name: str):
    """A camera low beside the hillside of ``set_up_test``, looking across the slope: the crane's lean and the gap under
    the tank show."""
    from . import cameras, maker_terrain
    t = maker_terrain.current(scene)
    x, y, e = np.array([-27.0, -29.0, -28.0, -28.0]), np.array([-28.0, -28.0, -27.0, -29.0]), -29.5
    h = t.height(x, y)
    up = Vector((h[0] - h[1], h[2] - h[3], 0.0)).normalized()     # uphill
    look = Vector((-28.0, e, float(h.mean()) + 0.8))
    side = Vector((-up.y, up.x, 0.0))
    side = side if side.y < 0 else -side                           # from the tank's side
    at = look + side * 13.0
    at.z = float(t.height(np.array([at.x]), np.array([at.y]))[0]) + 3.0
    cam = cameras.add_camera(scene, "FRONT", 35.0, name)
    cam.matrix_world = Matrix.LocRotScale(at, (look - at).to_track_quat("-Z", "Y"), None)
    return cam


def stands(scene, ob) -> tuple:
    """(deepest sink, smallest gap) in metres of ``ob`` where it stands now: the undersides of its shown parts, a point
    at every corner and every 50 mm, against the ground straight above or below (the tour's and the PC check's own
    look, not the drag's numbers)."""
    names = members(scene, [ob])
    P, T, n = [], [], 0
    for o in names.values():
        if o.type == "MESH" and len(o.data.vertices) and not o.hide_render:
            m = np.array(o.matrix_world)
            P.append(_points_of(o.data) @ m[:3, :3].T + m[:3, 3])
            T.append(_tris_of(o.data) + n)
            n += len(P[-1])
    p, t = np.concatenate(P), np.concatenate(T)
    low = p[:, 2].min()
    q = p[t[p[t, 2].min(axis=1) < low + 0.6]]                    # (k, 3 corners, 3)
    size = np.linalg.norm(q - np.roll(q, 1, axis=1), axis=2).max(axis=1)
    pts = [q.reshape(-1, 3)]
    for tri, big in zip(q[size > 0.05], size[size > 0.05], strict=True):
        k = min(120, int(big / 0.05) + 1)
        a, b = np.meshgrid(np.arange(k + 1) / k, np.arange(k + 1) / k)
        a, b = a[a + b <= 1.0 + 1e-9], b[a + b <= 1.0 + 1e-9]
        pts.append(tri[0] + a[:, None] * (tri[1] - tri[0]) + b[:, None] * (tri[2] - tri[0]))
    p = np.concatenate(pts)
    z, who = Ground(scene, names).under(p[:, :2], float(low) + 3.0)
    d = (p[:, 2] - z)[who != -2]
    return float(max(0.0, -d.min())), float(d.min())
