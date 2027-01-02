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
from ..core import ground_catch, units_text as ut
from ..core.words import plural
from . import build, hover, place

KEY = "fr_ground"                 # on the thing: {"mode", "off", "up", "lean", "at", "free", "hi", "on", "void", "in", "m"}
CLIMB = 1.0                       # m: how far above its lowest point it looks for ground first
DROP = 1.0                        # m: ground this far below its feet still is its own height
REAL_PARTS = 300                  # up to this many parts follow the mouse for real …
REAL_FILE = 8000                  # … in a file of at most this many objects (study 0756's measurements)
CHANGED = 0.002                   # m: ground that moved this much under it = "the ground under it changed"
STATS: dict = {}                  # the last drag's times (the PC check, the report)
NOT_GROUND_ENV = {"sea", "shore_net", "sea_cut", "hull_foam", "spray", "fast_spray", "photo_dome", "soil", "lights", "root"}
WORKSHOPS = ("fr_ws_doors", "fr_wcrane")      # the workshop's own doors and cranes: they go with their wall and rails
VEHICLES = ("forklift", "truck", "trailer", "van", "car", "excavator", "loader", "tractor", "trolley", "reach truck",
            "heftruck", "vrachtwagen", "aanhanger", "stapler", "lkw", "anhänger", "bagger")


# ----------------------------------------------------------------------------------------------- what moves

def name_of(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name)


def is_prop(ob) -> bool:
    # task 0836g: a vehicle of the app goes as a prop goes – not one on its own axles (0847b, a truck with its trailer): that is a machine
    return bool(ob.get("fr_prop") or (ob.get("fr_vehicle") and ob.get(build.PROP_KIND) not in build.MODEL_KINDS))


def _top_prop(ob):
    p = ob
    while p is not None:
        if is_prop(p):
            return p
        p = p.parent
    return None


def _hangs_on(ob, names) -> bool:
    """Is one of ``names`` above it (Blender's parents and the CAD tree)? Then it goes along by itself."""
    p = ob.parent
    for _ in range(200):
        if p is None:
            return False
        if p.name in names:
            return True
        if p.get(build.PROP_KIND) in build.MODEL_KINDS:
            q = build.logical_parent(p)
            while q is not None:
                if q.name in names:
                    return True
                q = build.logical_parent(q)
        p = p.parent
    return False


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
    fixed = [o for o in out if any(t in (build.model_root_of(o) or o) for t in WORKSHOPS)]
    out = [o for o in out if o not in fixed]
    # a subassembly under a machine that goes as a whole goes with it
    names = {o.name for o in out if place.is_root(o)}
    out = [o for o in out if place.is_root(o) or getattr(build.model_root_of(o), "name", "") not in names]
    gone = {o.name for o in out}
    props = [p for p in props if not _hangs_on(p, gone | {q.name for q in props if q is not p})]   # they go along
    held = [p for p in props if all(p.lock_location)]
    out += [p for p in props if p not in held]
    if not out:
        if fixed:
            return [], False, f"'{name_of(fixed[0])}' belongs to the workshop: move it in the Surroundings maker"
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
    maps = tree_maps.reading()                              # (asked for one thing after the other – task 0890f – one map is enough)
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


def _shapes(scene, obs, whose: list | None = None) -> list:
    """[(object, matrix, local lo, local hi, evaluated?)] of everything of the thing that has a shape and is shown.
    ``whose`` gets the thing's own object that carries each: one shape may be shared by many (a vehicle's wheels)."""
    from . import vehicles
    dg = bpy.context.evaluated_depsgraph_get()
    out, last = [], None
    for ob in obs:
        if whose is not None:
            whose += [last] * (len(out) - len(whose))
        last = ob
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
        got = vehicles.solid(ob)                                 # one of the app's vehicles: its shapes are instances (task 0884c)
        if got is not None:
            for c, M in got:
                if len(c.data.polygons):
                    lo, hi = hover._mesh_box(c.data)
                    out.append((c, ob.matrix_world @ Matrix(M.tolist()), lo, hi, False))
            continue
        if len(ob.modifiers):
            c = np.array([tuple(v) for v in ob.evaluated_get(dg).bound_box], dtype=np.float64)
            if len(c) and np.ptp(c, axis=0).max() > 0:
                out.append((ob, ob.matrix_world.copy(), c.min(axis=0), c.max(axis=0), True))
        elif len(ob.data.polygons):
            lo, hi = hover._mesh_box(ob.data)
            if "fr_vehicle" in ob:
                lo = np.array([lo[0], lo[1], 0.0])
            out.append((ob, ob.matrix_world.copy(), lo, hi, False))
    if whose is not None:
        whose += [last] * (len(out) - len(whose))
    return out


def _only_drawn(ob) -> bool:
    """Something the app only draws, a chain that ties a load down (task 0889d) or a flat sticker: no foot to stand on, no ground either."""
    if ob.get("fr_decal") or "fr_lamp_glow" in ob or "fr_support_tie" in ob or ob.display_type in ("WIRE", "BOUNDS"):
        return True
    return False


def _soft(ob) -> bool:
    """A hose, a cable, a chain the app bends: it hangs, nothing stands on it."""
    return any(m.type == "NODES" and m.name.startswith(("FR flex", "FR cable", "FR spool")) for m in ob.modifiers)


def _mesh_arrays(ob, evaluated: bool) -> tuple:
    if not evaluated:
        P = _points_of(ob.data)
        if "fr_vehicle" in ob:                      # the simple shape's wheels end a little above or under the road
            P = np.where((np.abs(P) < .05) & (np.arange(3) == 2), 0.0, P)
        return P, _tris_of(ob.data)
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
        for _ in self._make(scene, objs, False):
            pass

    def _make(self, scene, objs, idle):
        t0 = time.perf_counter()
        self.scene, self.objs = scene, list(objs)
        mine = members(scene, objs)
        self.names = set(mine)
        self.data = stored(objs[0]) if len(objs) == 1 else {}
        self.A = np.array(objs[0].matrix_world.translation, dtype=np.float64)
        self.U, self.up_known = _upright(objs[0], self.data)
        self.forward = _forward(objs[0], self.U)
        shapes = []
        objects = list(mine.values())
        chunk = 250 if idle else len(objects)
        for i in range(0, len(objects), chunk):
            yield
            shapes.extend(_shapes(scene, objects[i:i + chunk]))
        yield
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
        yield
        self.under, self.owners = yield from self._underside(M, idle)
        # what its body box really is: from the parts' boxes, its bottom from the points
        self.lo = np.array([*(c - h)[:, :2].min(axis=0), self.under.lo[2]])
        self.hi = (c + h).max(axis=0)
        self.centre = np.array([*self.under.centre, self.under.lo[2]])
        self.seconds = time.perf_counter() - t0
        got = stance_of(scene, self)
        self.found_mode, self.why = got
        if len(objs) == 1 and not idle:
            MODE[objs[0].name] = got
        self.mode = self.data.get("mode") or got[0]
        self.offset = float(self.data.get("off") or 0.0)

    def _underside(self, M, idle):
        ids = []
        for i, shape in enumerate(self.shapes):
            if idle and i % 500 == 0:
                yield
            mesh = shape[0].data
            ids.append((build.mesh_id(mesh) if mesh is not None else 0, len(getattr(mesh, "vertices", ()))))
        key = (tuple(sorted(o.name for o in self.objs)), len(self.shapes), tuple(ids),
               np.round(M, 5).tobytes() if len(M) < 20000 else np.round(M[::7], 5).tobytes())
        key = hash(key)
        reusable = not idle and not any(shape[4] for shape in self.shapes)
        got = _UNDER.get(key) if reusable else None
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
                if idle and len(read) % 100 == 0:
                    yield
                ob, _w, _lo, _hi, ev = self.shapes[i]
                k = None if ev else ob.data.session_uid
                arr = cache.get(k) if k is not None else None
                if arr is None:
                    arr = _mesh_arrays(ob, ev)
                    if k is not None:
                        cache[k] = arr
                co, tri = arr
                p = co @ M[i][:3, :3].T + M[i][:3, 3]
                if "fr_vehicle" in self.objs[0] and "fr_vehicle" not in ob:      # one put together from shapes: its tyres go up to 12 mm into the road (task 0888d)
                    p[np.abs(p[:, 2]) < .05, 2] = 0.0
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
        if idle:
            # Only detached NumPy arrays cross threads. No Blender calls or
            # references. Abandon the result if the scene changes meanwhile.
            from concurrent.futures import ThreadPoolExecutor
            pool = ThreadPoolExecutor(max_workers=1)
            future = pool.submit(G.underside, tris, own, box=(lo, hi))
            pool.shutdown(wait=False)
            while not future.done():
                yield
            u = future.result()
        else:
            u = G.underside(tris, own, box=(lo, hi))
        if not reusable:
            return u, own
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
    stood up again about the same heading, a subassembly of a machine that leans with that machine's lean; any other
    thing stands upright as it is."""
    U, known = _stood(ob, data)
    if not known and ob.get(build.PROP_KIND) in build.MODEL_KINDS and not place.is_root(ob):
        root = build.model_root_of(ob)
        if root is not None and root is not ob:
            return _stood(root, stored(root))
    return U, known


def _stood(ob, data) -> tuple:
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
        if ob.get("fr_vehicle") or kind == "TOOL_TROLLEY" or any(f" {w}" in words.replace("_", " ") for w in VEHICLES):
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
    if maker_terrain.is_tile(ob) or ob.get("fr_ground_fine") is not None:
        return False                                             # read from the terrain's own numbers
    role = ob.get("fr_env")
    if role is not None:
        return role not in NOT_GROUND_ENV
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        return not _soft(ob)
    if ob.get("fr_prop") or ob.get("fr_ws_part") or ob.get("fr_road") is not None or ob.get("fr_house") \
            or str(ob.get("fr_extra", "")).startswith(("bridge", "quay", "jetty", "footbridge")):
        return True
    if ob.name == world.FLOOR_NAME:
        return True
    if ob.get("fr_terrain_water") is not None or ob.get("fr_scatter_layer") is not None:
        return False
    # (what the app draws with its own nodes is no ground; Blender's "Smooth by Angle" is a NODES modifier too)
    return not (ob.name.startswith("FR ") or any(m.type == "NODES" and getattr(m.node_group, "name", "").startswith("FR ")
                                                 for m in ob.modifiers))


class _Solid:
    """One object the rays may meet: ``down(x, y, z, top)`` = its highest face looking up at or below z, or None
    (``top`` = its highest point). From above it the first face met is its top, whichever way the file drew it; from
    within its height the faces' own directions count – turned round when the object is drawn inside out."""
    __slots__ = ("ob", "cast", "mw", "mi", "dl", "nz", "row", "sign")

    def __init__(self, ob, mw, dg=None, bvh=None):
        self.ob = ob
        self.mw = mw
        self.mi = mw.inverted()
        d = self.mi.to_3x3() @ Vector((0.0, 0.0, -1.0))
        self.dl = d.normalized()
        self.nz = self.mi.to_3x3().transposed().row[2].copy()
        self.row = mw.row[2].copy()
        self.sign = 0                                             # 1 = faces look outwards, -1 = inside out, 0 = not known
        if bvh is not None:
            def cast(o, v):
                loc, n, i, _d = bvh.ray_cast(o, v)
                return loc is not None, loc, n, i
        else:
            def cast(o, v, ob=ob, dg=dg):
                return ob.ray_cast(o, v, depsgraph=dg)
        self.cast = cast

    def down(self, x, y, z, top):
        above = z >= top
        if not self.sign and not above:
            self.sense(x, y, top)
        o = self.mi @ Vector((x, y, z))
        for _ in range(24):
            hit, loc, n, _i = self.cast(o, self.dl)
            if not hit:
                return None
            r = self.row
            wz = r[0] * loc[0] + r[1] * loc[1] + r[2] * loc[2] + r[3]
            if above or n.dot(self.nz) * (self.sign or 1) > 1e-6:
                return wz
            o = self.mi @ Vector((x, y, wz - 1e-4))              # came out below a solid: look on under it
        return None

    def sense(self, x, y, top) -> None:
        """Do its faces look outwards? Asked of the first one met from above."""
        if not self.sign:
            hit, _loc, n, _i = self.cast(self.mi @ Vector((x, y, top + 0.01)), self.dl)
            if hit:
                self.sign = 1 if n.dot(self.nz) >= 0.0 else -1


_BVH: dict = {}


def _bvh(me):
    k = (build.mesh_id(me), len(me.polygons))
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
        skip = set(skip) | {c.part.name for c in scene.fresing.cables       # (task 0870b: a machine that lays cables drives on
                            if c.a_kind == "GROUND" and c.part is not None}     # the ground they lie on, not over them)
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
        if only is None:                                           # the app's own vehicles: shapes shown by instances (task 0884c)
            from . import vehicles
            for v in vehicles.vehicles(scene):
                obs = [o for o in vehicles._own_objects(v) if o.name not in skip and o.visible_get()]
                for c, W, a, b, _ev in _shapes(scene, obs) if obs else ():
                    k = np.array([tuple(W @ Vector((x, y, z))) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
                    objs.append((v, (c.data, W)))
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

    def under(self, xy, start) -> tuple:
        """(heights, who) of points (n, 2): the ground at or below ``start`` (one height, or one per point) – the
        terrain always counts, also above it.
        ``who`` = the number of the object, -1 the terrain, -2 nothing (the height is then the floor's)."""
        xy = np.asarray(xy, dtype=np.float64).reshape(-1, 2)
        n = len(xy)
        start = np.broadcast_to(np.asarray(start, dtype=np.float64), (n,))
        high = float(start.max()) if n else 0.0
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
                              & (self.hi[:, 1] >= a[1]) & (self.lo[:, 2] <= high))[0]
            if len(cand):
                cand = cand[np.argsort(-np.minimum(self.hi[cand, 2], high), kind="stable")]
                lo, hi = self.lo[cand], self.hi[cand]
                for k in range(len(cand)):
                    top = np.minimum(hi[k, 2], start)
                    on = np.nonzero((xy[:, 0] >= lo[k, 0]) & (xy[:, 0] <= hi[k, 0]) & (xy[:, 1] >= lo[k, 1])
                                    & (xy[:, 1] <= hi[k, 1]) & (z < top))[0]
                    if not len(on):
                        continue
                    s = self.solid(int(cand[k]))
                    h = float(hi[k, 2]) + 0.01
                    self.rays += len(on)
                    for i in on.tolist():
                        got = s.down(xy[i, 0], xy[i, 1], min(start[i], h), h)
                        if got is not None and got > z[i] and got <= start[i] + 1e-6:
                            z[i], who[i] = got, int(cand[k])
        none = who == -2
        z[none] = np.minimum(self.floor, start[none])
        return z, who

    def buried(self, p) -> np.ndarray:
        """Per point (n, 3): the top of the solid it lies inside, -inf when it lies in none (a floor made so much higher
        that the thing stands in it from its feet to its top)."""
        out = np.full(len(p), -np.inf)
        for i in np.nonzero((self.lo[:, 2] < p[:, 2].max()) & (self.hi[:, 2] > p[:, 2].min()))[0].tolist() \
                if len(self.lo) and len(p) else ():
            a, b = self.lo[i], self.hi[i]
            for k in np.nonzero(((p > a) & (p < b)).all(axis=1))[0].tolist():
                s, h = self.solid(i), float(b[2]) + 0.01
                s.sense(p[k, 0], p[k, 1], h)
                o = s.mi @ Vector(p[k])
                hit, _loc, n, _i = s.cast(o, s.dl)
                up, loc, _n, _i = s.cast(o, -s.dl)
                if hit and up and n.dot(s.nz) * (s.sign or 1) < -1e-6:
                    out[k] = max(out[k], float((s.mw @ loc).z))
        return out

    def levels(self, x: float, y: float) -> list:
        """[(height, who)] of every face looking up at one spot, the lowest first."""
        out = []
        if self.terrain is not None:
            _z, w = self.under([[x, y]], -1e9)
            if w[0] == -1:
                out.append((float(_z[0]), -1))
        k = np.nonzero((self.lo[:, 0] <= x) & (self.hi[:, 0] >= x) & (self.lo[:, 1] <= y) & (self.hi[:, 1] >= y))[0]
        for i in k.tolist():
            h = top = float(self.hi[i, 2]) + 0.01
            s = self.solid(i)
            for _ in range(60):
                got = s.down(x, y, top, h)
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
        far += float(np.linalg.norm(o))                    # (a flat view starts its rays as far up as it sees)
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

    def steep(self, lo, hi, start: float) -> bool:
        """Is there something in this world rectangle that goes on above ``start`` (a ramp, a quay with a building)?"""
        return bool(len(self.lo) and ((self.lo[:, 0] <= hi[0]) & (self.hi[:, 0] >= lo[0]) & (self.lo[:, 1] <= hi[1])
                                      & (self.hi[:, 1] >= lo[1]) & (self.lo[:, 2] <= start)
                                      & (self.hi[:, 2] > start)).any())

    def bumps(self, who, box, start) -> np.ndarray | None:
        """Corners (n, 3) of the ground inside the world rectangle ``box`` ((x, y), (x, y)), below ``start`` (a function
        of points): what can stick up between two rays. The objects the rays met (``who``), and every other one there
        that is wholly below – a stone no ray came down on."""
        lo, hi = box
        out, points = [], 0
        if -1 in who:
            t = self.terrain
            w = t.window(lo[0], lo[1], hi[0], hi[1], 1)
            if w is not None and (w[0].stop - w[0].start) * (w[1].stop - w[1].start) < 400_000:
                X, Y = t.grid(w)
                out.append(np.column_stack([X.ravel(), Y.ravel(), t.height(X.ravel(), Y.ravel())]))
        if len(self.lo):
            k = np.nonzero((self.lo[:, 0] <= hi[0]) & (self.hi[:, 0] >= lo[0]) & (self.lo[:, 1] <= hi[1])
                           & (self.hi[:, 1] >= lo[1]))[0]
            met = np.isin(k, who)
            low = self.hi[k, 2] <= start(np.clip((lo + hi) / 2, self.lo[k, :2], self.hi[k, :2]))
            k = k[met | low]
            for i in k[np.lexsort((-self.hi[k, 2], ~np.isin(k, who)))].tolist():
                ob, inst = self.objs[i]
                me, M = (inst if inst is not None else (ob.data, ob.matrix_world))
                if points > 3_000_000 or len(me.vertices) > 400_000:
                    continue
                p = _mesh_arrays(ob, True)[0] if inst is None and len(ob.modifiers) else _points_of(me)
                points += len(p)
                m = np.array(M, dtype=np.float64)
                p = p @ m[:3, :3].T + m[:3, 3]
                p = p[((p[:, :2] >= lo) & (p[:, :2] <= hi)).all(axis=1)]
                p = p[p[:, 2] <= start(p[:, :2])] if len(p) else p
                if len(p):
                    out.append(p)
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
    if ob.get("fr_extra") is not None:
        return f"the {str(ob['fr_extra']).rstrip(' 0123456789')}"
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
        for a, b, n in ground_catch.faces(p):
            out.append(ground_catch.Edge(a, b, n, owner, "wall"))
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
                for a, bb, n in ground_catch.faces(poly, -b.wall_half):       # the walls' inner sides, looking inwards
                    out.append(ground_catch.Edge(a, bb, (-n[0], -n[1]), f"the {b.name}'s wall", "wall"))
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

_READY = {}  # One selected machine. Never reuse the ground, contact, snap edges or mouse state.


def _prepare_key(scene, root):
    from . import logic
    dg = bpy.context.evaluated_depsgraph_get()
    return (hover._key(scene, dg), logic._TREE["gen"], root.session_uid, root.get(KEY), scene.frame_current,
            tuple(map(tuple, root.matrix_world)))


def prepare(scene, root):
    """Idle steps for a selected whole machine. Check the generation before resuming *any* Blender reads."""
    from . import logic
    _READY.clear()
    key = _prepare_key(scene, root)
    if not key[0]:
        return
    if not logic.tree_kept():
        tree = logic.Tree.__new__(logic.Tree)
        for _ in tree.grow(scene):
            yield
            if key != _prepare_key(scene, root):
                return
        logic.keep_tree(scene, tree)
    thing = Thing.__new__(Thing)
    for _ in thing._make(scene, [root], True):
        yield
        if key != _prepare_key(scene, root):
            return
    # Ground reuses the ordinary click index. A change drops it in hover.stale.
    for _ in hover.warm_boxes(scene, bpy.context.evaluated_depsgraph_get(), key[0]):
        yield
        if key != _prepare_key(scene, root):
            return
    if key == _prepare_key(scene, root):
        MODE[root.name] = (thing.found_mode, thing.why)
        _READY.update(key=key, thing=thing)


class Drag:
    """One drag, from the press to the release. Nothing of the project changes before ``release`` (a small thing is
    shown moving for real with its own matrices put back by ``cancel`` / ``release``)."""

    def __init__(self, scene, objs, real: bool | None = None):
        from . import animation
        t0 = time.perf_counter()
        self.scene = scene
        prepared = bool(_READY and len(objs) == 1 and _READY["key"] == _prepare_key(scene, objs[0]))
        self.thing = _READY["thing"] if prepared else Thing(scene, objs)
        _READY.clear()
        self.ground = Ground(scene, self.thing.names)
        x, y, z = self.thing.now()
        self.x0, self.y0, self.z0 = x, y, z
        self.x, self.y, self.turn = x, y, 0.0
        self.level = z - self.thing.offset
        self.mode, self.offset = self.thing.mode, self.thing.offset
        self.edges = edges_of(scene, self.thing.names, (x, y))      # (now: the first mouse step is a step like the others)
        self.placed = ground_catch.Placed(0.0, 0.0, 0.0)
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
        STATS.update(start_s=self.start_s, prepared=prepared, thing_s=self.thing.seconds, ground_s=self.ground.seconds, real=real,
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
        self.placed = ground_catch.Placed(x - self.x0, y - self.y0, self.turn)
        if snap:
            self._catch(radius)
            x, y = self.x0 + self.placed.dx, self.y0 + self.placed.dy
        start = self._start(x, y, pointed)
        self._stand(x, y, start, fine)
        self.times.append(time.perf_counter() - t0)
        if self.real and not fine:
            self._show()
        return self.stand

    def _climb(self, x, y, start: float):
        """The height the rays start from at each point, as a function of points (n, 2). Beside its middle the ground may
        be higher than ``start`` (the uphill end of a long machine on a ramp): walked outwards from the middle in eight
        directions, step by step, never more than ``CLIMB`` up at a time."""
        c = self.thing.centre[:2]
        a, b = self.thing.lo[:2] - c, self.thing.hi[:2] - c
        far = float(np.linalg.norm(np.maximum(np.abs(a), np.abs(b))))
        here = np.array([x, y])
        if far < 1.5 or not self.ground.steep(here - far, here + far, start):
            return lambda p: np.full(len(p), start)
        T = G.turn_z(self.turn)[:2, :2]
        d = np.array([(i, j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j], dtype=np.float64)
        n = max(1, int(math.ceil(far / 2.0)))
        ends = np.where(d > 0, b, np.where(d < 0, a, 0.0))        # to the corners and the middles of its box
        h = np.full(8, start - CLIMB)
        P, H = [here[None]], [np.array([start - CLIMB])]
        for k in range(1, n + 1):
            p = (ends * (k / n)) @ T.T + here
            z, who = self.ground.under(p, h + CLIMB)
            h = np.where(who == -2, h, z)
            P.append(p)
            H.append(h)
        P, H = np.concatenate(P), np.concatenate(H)

        def top(q):
            q = np.asarray(q, dtype=np.float64).reshape(-1, 2)
            out = np.empty(len(q))
            for i in range(0, len(q), 20_000):
                e = ((q[i:i + 20_000, None] - P[None]) ** 2).sum(axis=2)
                out[i:i + 20_000] = H[e.argmin(axis=1)]
            return np.maximum(out + CLIMB, start)
        return top

    def _stand(self, x, y, start, fine=False) -> None:
        got: dict = {}
        top = self._climb(x, y, start)

        def ground(p):
            z, who = self.ground.under(p, top(p))
            got["z"], got["who"], got["p"] = z, who, p
            return z
        bumps = None
        if fine:
            c = self.thing.centre[:2]                             # as far as any corner of it can reach, however turned
            far = float(np.linalg.norm(np.maximum(np.abs(self.thing.lo[:2] - c), np.abs(self.thing.hi[:2] - c)))) + 0.1
            here = np.array([x, y])
            _z, who = self.ground.under(self._feet(x, y), top(self._feet(x, y)))
            bumps = self.ground.bumps(sorted({int(w) for w in who}), (here - far, here + far), top)
        st = G.settle(self.thing.under, x, y, self.turn, ground, self.mode, self.offset, fine=fine,
                      forward=self.thing.forward, bumps=bumps)
        self.top = top
        self.x, self.y, self.stand = x, y, st
        self.level = float((st.matrix @ np.array([*self.thing.centre, 1.0]))[2]) - self.offset
        w = got["who"]
        real = w[w != -2]
        self.who = sorted({int(i) for i in w})
        self.on = self.ground.name(self._on(st, real))
        self.open = float((w == -2).mean())

    def _on(self, st, real) -> int:
        """Which object it stands on: the one most of its contacts touch (another may lie under most of it)."""
        if not len(real):
            return -2
        if len(self.who) > 1 or st.gap > G.FLAT:
            p = _spread(st.points, 8)
            z, who = _heights(self.ground, p, np.asarray(self.top(p[:, :2])))
            off = np.minimum(np.abs(z - p[:, 2]), np.abs(z - p[:, 2] + self.offset))
            touched = who[off < 0.005]
            if len(touched):
                real = touched
        return int(np.bincount(real + 2).argmax()) - 2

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
        ground_catch.catch(self.placed, ground_catch.faces(cor), near, ((F[0], F[1]), (S_[0], S_[1])), radius)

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
        P = place._pw(o)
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
        ups = {o.name: _rot(o.matrix_world).T @ _upright(o, stored(o))[0].T @ np.array([0.0, 0.0, 1.0])
               for o in self.thing.objs}
        before = _Before(self.scene, self.thing.objs)
        try:
            move(self.scene, self.thing.objs, D)
            keep(self, ups)
        except Exception:
            before.put_back()                                      # never half a move
            raise
        from . import maker_site
        maker_site.machine_left(self.scene)                        # (the ground under a building it left or came into)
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


class _Before:
    """The places a release writes, as they were: an error in the middle of it puts every one back."""

    def __init__(self, scene, objs):
        self.scene = scene
        self.names = [o.name for o in scene.objects]
        self.basis = np.empty(16 * len(self.names), dtype=np.float32)
        scene.objects.foreach_get("matrix_basis", self.basis)
        self.props: dict = {}
        parts = any(o.get(build.PROP_KIND) in build.MODEL_KINDS and not place.is_root(o) for o in objs)
        for o in scene.objects if parts else objs:               # (a whole model or a prop: its own object only)
            self.props[o.name] = {k: _plain(o.get(k)) for k in (KEY, build.PROP_CAD_BASIS, build.PROP_REST_BASIS,
                                                                place.FILE, place.FRAME_FROM)}

    def put_back(self) -> None:
        obs = {o.name: o for o in self.scene.objects}
        for n, old in self.props.items():
            for k, v in old.items() if n in obs else ():
                now = _plain(obs[n].get(k))
                if now == v:
                    continue
                if v is None:
                    del obs[n][k]
                else:
                    obs[n][k] = v
        for i, n in enumerate(self.names):
            ob = obs.get(n)
            if ob is None:
                continue
            m = self.basis[16 * i:16 * i + 16].reshape(4, 4).T
            if np.abs(np.array(ob.matrix_basis, dtype=np.float32) - m).max() > 0.0:
                ob.matrix_basis = Matrix(m.tolist())
        place._after(self.scene)


def _plain(v):
    return list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v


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
    from . import floor_ways
    floor_ways.touch(scene)                      # task 0866c: a prop put on the seabed too (a release, never a mouse move)


# ------------------------------------------------------------------------------------- what a thing remembers

def _numbers(v, n: int) -> bool:
    return isinstance(v, list) and len(v) == n and all(isinstance(x, (int, float)) and math.isfinite(x)
                                                       and abs(x) < 1e7 for x in v)


#: key -> is this what the app writes there? Anything else (a file changed by hand, another program) counts as nothing
_FITS = {
    "mode": lambda v: v in (G.UPRIGHT, G.FOLLOW),
    "off": lambda v: _numbers([v], 1) and abs(v) <= 1000.0,
    "up": lambda v: _numbers(v, 3) and max(map(abs, v)) > 1e-6,
    "lean": lambda v: _numbers([v], 1) and 0.0 <= v <= 180.0,
    "at": lambda v: isinstance(v, list) and all(_numbers(q, 3) for q in v),
    "free": lambda v: isinstance(v, list) and all(_numbers(q, 3) for q in v),
    "hi": lambda v: _numbers([v], 1) and 0.0 < v <= 100.0,
    "on": lambda v: isinstance(v, list) and all(isinstance(q, str) for q in v),
    "void": lambda v: isinstance(v, (bool, int)),
    "in": lambda v: isinstance(v, (bool, int)),
    "m": lambda v: _numbers(v, 16),
}


def stored(ob) -> dict:
    try:
        d = json.loads(ob.get(KEY) or "{}")
    except (TypeError, ValueError):
        return {}
    return {k: v for k, v in d.items() if k in _FITS and _FITS[k](v)} if isinstance(d, dict) else {}


def _store(ob, d: dict) -> None:
    d = {k: v for k, v in d.items() if v not in (None, "", 0, 0.0, [], {})}
    if d:
        ob[KEY] = json.dumps(d, separators=(",", ":"))
    elif KEY in ob:
        del ob[KEY]
    _CHECK.pop(ob.name, None)


def keep(drag: Drag, ups: dict) -> None:
    """Remember how each thing stands (called after the move). ``ups`` = which way of each one is up when it stands
    upright, in its own coordinates."""
    objs = drag.thing.objs
    for ob in objs:
        d = stored(ob)
        up = ups[ob.name]
        n = _rot(ob.matrix_world) @ up
        lean = math.degrees(math.acos(max(-1.0, min(1.0, float(n[2] / np.linalg.norm(n))))))
        if len(objs) == 1:
            lean = drag.stand.leans
        d["up"] = [round(float(v), 9) for v in up] if lean > 1e-3 else None
        d["lean"] = round(lean, 6) if lean > 1e-3 else None
        for k in ("at", "free", "hi", "on", "void", "in", "m"):
            d[k] = None
        if len(objs) == 1:
            if drag.mode != drag.thing.mode:
                d["mode"] = drag.mode
            d["off"] = round(drag.offset, 6)
            d.update(_seen_now(drag, ob))
            d["m"] = [round(float(v), 6) for row in ob.matrix_world for v in row]
        _store(ob, d)


def _spread(p, n: int) -> np.ndarray:
    """At most ``n`` of the points, far from each other (the outermost first)."""
    if len(p) <= n:
        return p
    q = p[:, :2]
    pick = [int(np.linalg.norm(q - q.mean(axis=0), axis=1).argmax())]
    d = np.linalg.norm(q - q[pick[0]], axis=1)
    while len(pick) < n:
        pick.append(int(d.argmax()))
        d = np.minimum(d, np.linalg.norm(q - q[pick[-1]], axis=1))
    return p[pick]


def _seen_now(drag, ob) -> dict:
    """What ``changed`` compares with later: the ground at the spots it touches ("at"), its own underside where it hangs
    free ("free"), from how high above them it is looked at ("hi"), what it stands on ("on"; "void": also on nothing at
    the floor's height)."""
    st, th, g = drag.stand, drag.thing, drag.ground
    p = st.points[np.unique(np.round(st.points, 3), axis=0, return_index=True)[1]]
    p = _spread(p, 12)
    if not len(p):
        return {}
    near, who = g.under(p[:, :2], drag.top(p[:, :2]))
    # looked at from the thing's own height, so ground that came up a lot is seen – unless something is over there now
    hi = float(np.clip(th.hi[2] - th.lo[2], 0.5, 20.0))
    q = th.under.pts @ st.matrix[:3, :3].T + st.matrix[:3, 3]
    q = _spread(q, 24)
    top = float(p[:, 2].max())
    z, _w = g.under(p[:, :2], top + hi)
    f, _w = g.under(q[:, :2], np.maximum(top, q[:, 2] - drag.offset) + hi)
    if np.abs(z - near).max() > CHANGED or (f > q[:, 2] + CHANGED).any():
        hi = 0.5
        z = near
        f, _w = g.under(q[:, :2], np.maximum(top, q[:, 2] - drag.offset) + hi)
    q = q[f <= q[:, 2] + CHANGED]
    return {"at": [[round(float(a), 6), round(float(b), 6), round(float(c), 6)] for (a, b, _c), c in zip(p, z,
                                                                                                         strict=True)],
            "in": bool((g.buried(p + [0.0, 0.0, 0.05]) > -np.inf).mean() >= 0.5),
            "free": [[round(float(v), 4) for v in a] for a in q], "hi": round(hi, 3),
            "on": sorted({_key_of(g, int(i)) for i in who if i != -2})[:20], "void": bool((who == -2).any())}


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


def stands_there(ob, d=None) -> bool:
    """Is ``ob`` still where the last drag put it? (Ask it with the sea at rest.)"""
    d = stored(ob) if d is None else d
    if not (d.get("at") and d.get("m")):
        return False
    m = np.array(d["m"], dtype=float).reshape(4, 4)
    return bool(np.abs(np.array(ob.matrix_world) - m).max() < 1e-3 * max(1.0, np.abs(m[:3, 3]).max() / 100.0))


def set_height(scene, ob, metres: float) -> None:
    """"Height above it" in Place: kept for the thing; one that stands on the ground already moves at once."""
    from . import vessel_motion
    with vessel_motion.at_rest(scene):
        d = stored(ob)
        was, there = float(d.get("off") or 0.0), stands_there(ob, d)
        d["off"] = round(float(metres), 6)
        _store(ob, d)
        if there:
            stand_again(scene, [ob], was=was)


def forget() -> None:
    """Another project: nothing remembered about the last one."""
    for c in (_CHECK, _UNDER, _BVH, _MODEL_BOX, MODE, _READY):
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
    res = stands_there(ob, d) and _look(scene, ob, d)
    _CHECK[ob.name] = (hover._B["gen"], res)
    return res


def _heights(g, p, start) -> np.ndarray:
    """(5, n) the ground at each point and 1 mm beside it on four sides: a spot on an edge is on both sides of it."""
    q = np.concatenate([p[:, :2] + s for s in ((0, 0), (1e-3, 0), (-1e-3, 0), (0, 1e-3), (0, -1e-3))])
    z, who = g.under(q, np.tile(start, 5))
    return z.reshape(5, -1), who.reshape(5, -1)


def _look(scene, ob, d) -> bool:
    names = [n for n in d.get("on", ()) if n]
    skip = members(scene, [ob])
    whole = len(scene.objects) < 3000 or any(scene.objects.get(n) is None for n in names)       # (renamed or gone)
    g = Ground(scene, skip, only=None if whole else names)
    p = np.array(d["at"], dtype=float)
    hi = float(d.get("hi") or 0.5)
    top = float(p[:, 2].max())
    z, who = _heights(g, p, np.full(len(p), top + hi))
    if (np.abs(z - p[:, 2]).min(axis=0) > CHANGED).any():
        return True
    if not d.get("void") and (who == -2).all(axis=0).any():
        return True                                                # what it stood on is gone, the floor is as high
    if d.get("free"):
        q = np.array(d["free"], dtype=float)
        z, _who = _heights(g, q, np.maximum(top, q[:, 2] - float(d.get("off") or 0.0)) + hi)
        if (z.min(axis=0) > q[:, 2] + CHANGED).any():             # the ground came up into it
            return True
    return not d.get("in") and bool((g.buried(p + [0.0, 0.0, 0.05]) > -np.inf).mean() >= 0.5)


def stand_again(scene, objs, was: float | None = None) -> tuple:
    """Stand things on the ground under them where they are: (moved up by m, words, note). ``was`` = the height above the
    ground it has now, when another one was just chosen."""
    from . import vessel_motion
    with vessel_motion.at_rest(scene):                            # on a moving ship: where it stands on a still sea
        dr = Drag(scene, objs, real=False)
        z = dr.z0
        if was is not None:
            dr.level = z - was
        d = dr.thing.data
        if stands_there(objs[0], d):                              # the ground may have come up a lot, round its feet
            p, q = np.array(d["at"], dtype=float), np.array(d.get("free") or d["at"], dtype=float)
            top, hi = float(p[:, 2].max()), float(d.get("hi") or 0.5)
            off = dr.thing.offset if was is None else was
            up, who = dr.ground.under(np.concatenate([p, q])[:, :2],
                                      np.concatenate([np.full(len(p), top), np.maximum(top, q[:, 2] - off)]) + hi)
            if (who != -2).any():
                dr.level = max(dr.level, float(up[who != -2].max()))
            deep = dr.ground.buried(p + [0.0, 0.0, 0.05])
            if not d.get("in") and (deep > -np.inf).mean() >= 0.5:
                dr.level = max(dr.level, float(deep.max()))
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
