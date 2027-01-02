"""What stands round a lift, read from the scene (task 0852l): everything shown that the crane, its load or its rigging
can come near, as pieces with a name (``core/lifting_around``), and the names of what is there and was NOT looked at.

* A model's parts, props and a house: a piece each, as they stand (a placed collection: a piece per mesh in it).
* The app's surroundings (tag ``fr_env``): taken apart by material into the quay, the hull, the deck, each container …
* The Workshop and Outdoor tabs: walls, roofs, doors, yards by their part names; terrain and roads are ground; trees,
  bushes and boulders with their light shapes; grass and small stones are named as not looked at.
* ``Around.stands`` / ``under_crane``: which of it carries the load or the crane (``lifting_zones`` cuts it there).

Only what lies within the lift's box is read; a big mesh is cut there (the land behind the quay reaches kilometres).
"""

from __future__ import annotations

import hashlib

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting_around as A
from . import build, lifting, place_outline, swing

ENV_TAG = "fr_env"
WATER, PHOTO, SMALL_PLANTS = "the water", "the photo around it", "grass and small stones"
DRAWN, HIDDEN = "ropes, hoses and cables as the app draws them", "hidden parts"
OWN = "this crane's own parts and its hoist rope"
NOT_LOOKED = {"sea": WATER, "sea_cut": WATER, "photo_dome": PHOTO, "seabed": "the seabed", "stones": "the seabed",
              "soil": "the seabed"}
NOTHING = ("root", "spray", "fast_spray", "hull_foam", "sky")              # nothing one can hit
WORKSHOP = {"wall": "Hall wall", "node": "Hall wall", "flashings": "Hall wall", "trim": "Hall roof", "roof": "Hall roof",
            "solar": "Hall roof", "columns": "Hall columns", "steel": "Hall roof steel", "rails": "Hall rails",
            "opening": "Hall door or window", "mezzanine": "Mezzanine", "dock": "Loading dock", "steps": "Steps",
            "canopy": "Canopy", "lamps": "Hall lamps", "floor": A.GROUND, "markings": A.GROUND, "apron": A.GROUND,
            "yard": A.GROUND}
SMALL = ("grass", "stones")
MOST_PLANTS = 400                                             # plants looked at one by one (the nearest)


class Part(A.Piece):
    """A whole object: its triangles are worked out when they are asked for."""

    def __init__(self, name, verts, faces, family="", source="", own=False):
        self.name, self.verts, self.faces = name, verts, faces
        self.family, self.source, self.own = family, source, own
        self.level, self.slack = None, A.TOUCH
        self.lo, self.hi = verts.min(axis=0), verts.max(axis=0)
        self._tris = None

    @property
    def tris(self):
        if self._tris is None:
            self._tris = self.verts[self.faces]
        return self._tris

    @property
    def whole(self):
        return self.verts, self.faces


def arrays(p) -> tuple:
    """(corners, triangles) of a piece."""
    if isinstance(p, Part):
        return p.whole
    return p.tris.reshape(-1, 3), np.arange(len(p.tris) * 3).reshape(-1, 3)


def counts(ob) -> bool:
    """An object the app made for itself ("FR …") that stands in the scene as a thing: part of the clearance."""
    return any(ob.get(t) is not None for t in (ENV_TAG, "fr_prop", "fr_ws_part", "fr_terrain_tile", "fr_road", "fr_extra",
                                               "fr_scatter_layer")) \
        or ob.get(build.PROP_KIND) == "part" or ob.get("fr_house") == "part" or ob.get("fr_weather") == "mast"


def helper(ob) -> bool:
    """An object the app draws for itself (a rope on a drum, cable shapes, rain): not something that stands there."""
    return ob.name.startswith("FR ") and not counts(ob)


def shape_print(ob) -> bytes:
    """What the app made for ``ob`` this time (a wall moved along keeps its number of corners): its corners' digest."""
    role = ob.get(ENV_TAG)
    if role in NOT_LOOKED or role in NOTHING:
        return b""
    me = ob.data
    if place_outline.MOD in ob.modifiers:
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    return hashlib.blake2b(v.tobytes(), digest_size=8).digest()


def _placed(me, M) -> tuple:
    from . import clash
    v, t = clash._mesh_arrays(me)
    v = v.astype(np.float64) @ M[:3, :3].T + M[:3, 3]
    good = np.isfinite(v).all(axis=1)
    if not good.all():                                        # a broken corner would blind the whole check
        t = t[good[t].all(axis=1)]
        v = np.where(good[:, None], v, v[good][0] if good.any() else 0.0)
    if np.linalg.det(M[:3, :3]) < 0.0:                        # mirrored: its faces look inwards
        t = t[:, ::-1]
    return v, t


def _box(ob, M=None) -> tuple:
    M = ob.matrix_world if M is None else M
    c = np.array([M @ Vector(x) for x in ob.bound_box])
    if not np.isfinite(c).all():                              # a broken corner: looked at, wherever it is
        return np.full(3, -np.inf), np.full(3, np.inf)
    return c.min(axis=0), c.max(axis=0)


SHAPED = ("CURVE", "SURFACE", "FONT", "META", "CURVES")       # things that are no mesh and may have faces (a pipe)


def modified(ob) -> bool:
    """An object whose modifiers may draw more than its mesh (copies in a row, a mirrored half) – the app's own ("FR …")
    are told apart where they are read."""
    return any(m.show_viewport and not m.name.startswith("FR ") for m in ob.modifiers)


class Around:
    """Everything round the lift: ``pieces``, ``unseen`` (names), ``box`` (x, y low and high of what was read)."""

    def __init__(self, scene, objects, centre, far: float, hidden=()):
        """``objects``: what may count (``lifting_zones.obstacle_objects``); only within ``far`` of ``centre``;
        ``hidden``: the parts that are there and not shown."""
        from . import surroundings
        self.centre, self.far = np.asarray(centre, float)[:2], float(far)
        self.box = (self.centre - far, self.centre + far)
        self.pieces, self.unseen = [], []
        self._dg = None
        self.upright = swing.Still(scene)                     # task 0803b: another crane's load, as it hangs still
        root = surroundings.root_object()
        self.kind = str(root.get("fr_kind", "")) if root is not None else ""
        env, own = [], []
        for ob in objects:
            if ob.type == "EMPTY":
                own += self._instances(ob)
            elif ob.get("fr_scatter_layer") is not None:
                own += self._plants(scene, ob)
            elif self._near(*_box(ob, Matrix(self.upright(ob).tolist()))):
                if ob.get(ENV_TAG) is not None:
                    env += self._surroundings(ob)
                else:
                    own += self._object(ob)
        from . import logic
        if any(self._near(*_box(ob, logic.world(ob))) for ob in hidden):
            self._not(HIDDEN)
        self.pieces = A.merged(env + own)
        A.numbered(self.pieces)

    # -- reading -------------------------------------------------------------------------------------------------------
    def _not(self, name: str) -> None:
        if name not in self.unseen:
            self.unseen.append(name)

    def _near(self, lo, hi) -> bool:
        p = np.clip(self.centre, lo[:2], hi[:2])
        return float(np.linalg.norm(p - self.centre)) <= self.far

    def _surroundings(self, ob) -> list:
        role = str(ob[ENV_TAG])
        if role in NOT_LOOKED:
            self._not(NOT_LOOKED[role])
        if role in NOT_LOOKED or role in NOTHING or not len(ob.data.polygons):
            return []
        me = ob.data
        v, t = _placed(me, np.array(ob.matrix_world))
        slot = np.zeros(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", slot)
        face = np.zeros(len(t), np.int32)
        me.loop_triangles.foreach_get("polygon_index", face)
        names = [m.name if m is not None else "" for m in me.materials] or [""]
        words = np.array([A.word_of(self.kind, role, n) for n in names], object)
        tris, which = A.crop_with(v[t], np.clip(slot[face], 0, len(names) - 1), *self.box)
        return A.split(tris, words[which], ob.name)

    def _object(self, ob) -> list:
        name = str(ob.get(build.PROP_NAME, ob.name))
        ws = ob.get("fr_ws_part")
        ground = ""
        if ws is not None:
            word = str(ws).split()
            name = WORKSHOP.get(word[0], "Hall") if word else "Hall"
            ground = A.GROUND if name == A.GROUND else ""
            name = name if ground or len(word) < 2 else f"{name} {word[1]}"
        elif ob.get("fr_terrain_tile") is not None or ob.get("fr_road") is not None:
            ground = A.GROUND
        elif ob.get("fr_weather") == "mast":
            name = "Light mast"
        if any(m.name.startswith(("FR flex", "FR cable", "FR spool")) for m in ob.modifiers):
            self._not(DRAWN)                                  # looked at where the CAD has it
        if ground:
            me = ob.data
            if place_outline.MOD in ob.modifiers:
                self._dg = self._dg or bpy.context.evaluated_depsgraph_get()
                me = ob.evaluated_get(self._dg).data
                if not len(me.polygons):
                    return []
            v, t = _placed(me, np.array(ob.matrix_world))
            x = A.crop(v[t], *self.box)
            return [A.Piece(ground, x, "ground", ob.name, True)] if len(x) else []
        own = ob.name.startswith("FR ") and ws is not None
        if (own and len(ob.modifiers)) or ob.type != "MESH" or modified(ob) or place_outline.MOD in ob.modifiers:   # a roller door's curtain, a row of copies
            self._dg = self._dg or bpy.context.evaluated_depsgraph_get()
            ev = ob.evaluated_get(self._dg)
            me = ev.to_mesh()
            if me is None:
                self._not(f"{name} (no faces)")
                return []
            try:
                v, t = _placed(me, self.upright(ob))
            finally:
                ev.to_mesh_clear()
        else:
            v, t = _placed(ob.data, self.upright(ob))
        if own and len(t) and (np.any(v[:, :2].min(axis=0) < self.box[0]) or np.any(v[:, :2].max(axis=0) > self.box[1])):
            x = A.crop(v[t], *self.box)                       # a hall's roof runs on far past the lift
            return [A.Piece(name, x, _family(ob), ob.name)] if len(x) else []
        return [Part(name, v, t, _family(ob), ob.name)] if len(t) else []

    def _instances(self, ob) -> list:
        """A placed collection (a prop from the asset library)."""
        out = []
        off = ob.matrix_world @ Matrix.Translation(-ob.instance_collection.instance_offset)
        for c in ob.instance_collection.all_objects:
            if c.type != "MESH" or c.data is None or not len(c.data.polygons):
                continue
            M = off @ c.matrix_world
            if self._near(*_box(c, M)):
                v, t = _placed(c.data, np.array(M))
                out.append(Part(str(ob.get(build.PROP_NAME, ob.name)), v, t, ob.name, ob.name))
        return out

    def _plants(self, scene, ob) -> list:
        from . import maker_scatter as MS
        kind = _layer_kind(scene, ob)
        me = ob.data
        if kind in SMALL or me.attributes.get("fr_yaw") is None:
            if len(me.vertices) or kind == "grass":
                self._not(SMALL_PLANTS)
            return []
        n = len(me.vertices)
        if not n:
            return []
        p = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", p)
        W = np.array(ob.matrix_world)
        p = p.reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3]
        mod = ob.modifiers.get(MS.MOD)
        coll = MS.get_input(mod, "Light") if mod is not None else None
        shapes = sorted((o for o in coll.objects if o.type == "MESH"), key=lambda o: o.name) if coll is not None else []
        if not shapes:
            self._not(f"plants ({ob.name})")
            return []
        whole = bool(MS.get_input(mod, "Whole collection", False))
        meshes = [_placed(o.data, np.array(o.matrix_world) if whole else np.eye(4)) for o in shapes]
        big = max(float(np.abs(v).max()) for v, _t in meshes if len(v))

        def read(name, width=1):
            a = me.attributes.get(name)
            x = np.ones(n * width) if a is None else np.empty(n * width, np.int32 if name == "fr_var" else np.float32)
            if a is not None:
                a.data.foreach_get("vector" if width == 3 else "value", x)
            return x.reshape(-1, 3) if width == 3 else x
        scale, wide = read("fr_scale"), read("fr_scale") * read("fr_wide")
        d = np.linalg.norm(p[:, :2] - self.centre, axis=1) - big * np.maximum(np.abs(wide), np.abs(scale))
        near = np.flatnonzero(d <= self.far)
        if len(near) > MOST_PLANTS:
            near = near[np.argsort(d[near])[:MOST_PLANTS]]
            self._not(f"plants beyond the nearest {MOST_PLANTS}")
        yaw, var, up = read("fr_yaw"), read("fr_var").astype(int), read("fr_up", 3)
        word = {"broadleaf": "Tree", "conifer": "Tree", "bush": "Bush", "boulder": "Boulder"}.get(kind, "Plant")
        out = []
        for i in near:
            R = np.array(Vector((0, 0, 1)).rotation_difference(Vector(up[i])).to_matrix()
                         @ Matrix.Rotation(float(yaw[i]), 3, "Z"))
            S = np.array([wide[i], abs(wide[i]), scale[i]])
            for v, t in (meshes if whole else [meshes[int(var[i]) % len(meshes)]]):
                if len(t):
                    out.append(Part(word, (v * S) @ R.T + p[i], t, f"{ob.name} {i}", ob.name, True))
        return out

    # -- what carries --------------------------------------------------------------------------------------------------
    def touched(self, i: int, points) -> bool:
        """The load (``points`` of its surface) rests on piece ``i``: a point of it lies on a face that looks up."""
        from mathutils.bvhtree import BVHTree
        p = self.pieces[i]
        v, t = arrays(p)
        near = np.all((points >= p.lo - A.TOUCH) & (points <= p.hi + A.TOUCH), axis=1)
        if not near.any():
            return False
        o = p.lo
        tree = BVHTree.FromPolygons((v - o).tolist(), t.tolist())
        rests = False
        for q in points[near] - o:
            co, nrm, _k, d = tree.find_nearest(Vector(q), 1.0)
            if co is None:
                continue
            below = (Vector(q) - co).dot(nrm) < -Z_FACING * d
            if below and d > A.DEEP:
                return False                                  # it sticks in it: a collision
            rests = rests or (d <= A.TOUCH and nrm.z > 0.3)
        return rests

    def stands(self, box, points) -> tuple:
        """``core.lifting_around.stands`` of a load or a crane with this box and these surface points."""
        lo, hi = np.asarray(box[0]), np.asarray(box[1])
        near = {i for i, p in enumerate(self.pieces) if p.family != "ground" and not (p.own and p.family == "ship")
                and np.all(p.hi >= lo - A.TOUCH) and np.all(p.lo <= hi + A.TOUCH)
                and np.all(p.hi[:2] - hi[:2] <= A.BIG) and np.all(lo[:2] - p.lo[:2] <= A.BIG)}
        return A.stands(self.pieces, box, {i for i in near if self.touched(i, points)})

    def under_crane(self, base: float, lo, hi) -> tuple:
        """What the crane stands on (its standing parts reach from ``lo`` to ``hi``, their foot at ``base``): (the
        numbers of its mats and blocks, {number: level} of floors)."""
        small, floors = set(), {}
        for i, p in enumerate(self.pieces):
            if p.family == "ground" or (p.own and p.family == "ship") or p.lo[2] > base + UP:
                continue
            z = A.top_under(p, lo, hi)
            if z is None or z > base + UP:
                continue
            if np.any(lo - p.lo[:2] > A.BIG) or np.any(p.hi[:2] - hi > A.BIG):
                floors[i] = z
            elif p.hi[2] <= base + UP:
                small.add(i)
        return small, floors


UP = 0.05                                                     # m: a support's top lies at most this far above the foot
Z_FACING = 0.999                                              # core/lifting_zones.FACING: straight below a face


def _family(ob) -> str:
    """The model an object belongs to (its topmost parent)."""
    top = ob
    while top.parent is not None:
        top = top.parent
    return top.name


def _layer_kind(scene, ob) -> str:
    from . import maker_scatter as MS
    ly = next((x for x in MS.layers(scene) if x.id == ob["fr_scatter_layer"]), None)
    return ly.kind if ly is not None else ""
