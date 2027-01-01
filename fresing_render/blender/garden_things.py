"""Things for gardens and yards in the scene (task 1015c). What there is and how it is asked for: ``core/garden_things``,
``tasks/1015/THINGS-API.md``.

**A shape is made once** (``_library``: a Normal and a Far mesh object, in no scene) however many things use it; colour and wear are
numbers on the thing that the materials read through the instance (``garden_looks.py``).

**One thing = one object** (``add``) with the modifier "FR garden thing": Normal or Far by its size in the picture. **Thousands = one
object** (``add_many``): a point per thing, the same choice per point; ``take_out`` makes one of them an object of its own. Nothing
runs in Python while playing or rendering. Close-up forms are made for a picture by task 0918's switch (``CLOSE_UP``)."""
from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix

from ..core import garden_things as core
from . import build, garden_looks as looks
from .idprops import store_array

TEXT = "fr_garden"                   # on one thing: its ask
MANY = "fr_gardens"                  # on an object of many: {"asks": […], "rows": [[ask, x, y, z, heading, tilt x, tilt y, size] …]}
SHAPE, LEVEL = "fr_garden_shape", "fr_garden_level"          # on a library object
COLLECTION = "FR Garden things"
GROUP, GROUP_MANY = "FR garden thing", "FR garden things"
LEVELS = {"AUTO": 0, "NEAR": 1, "FAR": 2, "CLOSE": 3}
VERSION = 1
FAR_FROM = 34.0                      # Far from this many times a thing's size (a 35 mm lens): ~50 points in a picture 1,920 wide
KNOWN: dict = {}                     # shape key -> names of its two objects (where to look first)


# ---------------------------------------------------------------------------------------------------------------------
# shapes
# ---------------------------------------------------------------------------------------------------------------------

def mesh(a: dict, level: str = "near", name: str = ""):
    """The shape of an ask as a mesh with its materials."""
    q = core.draw(a, level)
    me = build._new_mesh(name or f"FR {core.things()[a['thing']].label} {level}", q["V"], q["N"], q["T"])
    me.materials.clear()
    for n in q["names"]:
        me.materials.append(looks.material(n))
    me.polygons.foreach_set("material_index", q["mat"].astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(q["T"]), bool))
    for n, kind in (("g", "FLOAT_VECTOR"), ("edge", "FLOAT"), ("tone", "FLOAT")):
        me.attributes.new(n, kind, "POINT").data.foreach_set("vector" if n == "g" else "value", np.ascontiguousarray(q[n], np.float32).ravel())
    return me


def _library(a: dict) -> dict:
    """{"near": object, "far": object} of a shape, made once a project, in no scene."""
    key = core.shape_key(a)
    got = {k: bpy.data.objects.get(n) for k, n in KNOWN.get(key, {}).items()}
    if not got or any(o is None or o.get(SHAPE) != key or o.get(LEVEL) != k or o.type != "MESH" for k, o in got.items()):
        got = {o[LEVEL]: o for o in bpy.data.objects if o.get(SHAPE) == key and o.library is None}
    for k in ("near", "far"):
        if k not in got:
            me = mesh(a, k)
            me[SHAPE] = key
            o = bpy.data.objects.new(me.name, me)
            o[SHAPE], o[LEVEL] = key, k
            got[k] = o
    KNOWN[key] = {k: o.name for k, o in got.items()}
    return got


def shapes() -> list:
    return sorted({o[SHAPE] for o in bpy.data.objects if SHAPE in o and o.library is None})


def tidy() -> int:
    """Take shapes nothing uses out of the project. Returns how many."""
    used = set()
    for o in bpy.data.objects:
        if TEXT in o:
            used.add(core.shape_key(json.loads(o[TEXT])))
        elif MANY in o:
            used |= {core.shape_key(a) for a in json.loads(o[MANY])["asks"]}
    gone = [o for o in bpy.data.objects if SHAPE in o and o[SHAPE] not in used and o.library is None]
    n, meshes = len({o[SHAPE] for o in gone}), {o.data for o in gone}
    if gone:
        bpy.data.batch_remove(gone)
        bpy.data.batch_remove([m for m in meshes if m.users == 0])
    return n


# ---------------------------------------------------------------------------------------------------------------------
# which level is shown
# ---------------------------------------------------------------------------------------------------------------------

class _G:
    """A small builder for geometry nodes."""

    def __init__(self, name: str, sockets):
        ng = bpy.data.node_groups.get(name)
        self.ready = ng is not None and ng.get("fr_version") == VERSION
        self.ng = ng = ng or bpy.data.node_groups.new(name, "GeometryNodeTree")
        if self.ready:
            return
        have = {i.name for i in ng.interface.items_tree if getattr(i, "in_out", "") == "INPUT"}
        for n, kind in (("Geometry", "NodeSocketGeometry"), *sockets):
            if n not in have:
                ng.interface.new_socket(n, in_out="INPUT", socket_type=kind)
        if not any(getattr(i, "in_out", "") == "OUTPUT" for i in ng.interface.items_tree):
            ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        ng.nodes.clear()
        self.i = self.n("NodeGroupInput").outputs

    def n(self, kind, ins=None, **kw):
        nd = self.ng.nodes.new(kind)
        nd.location = (190 * (len(self.ng.nodes) % 8), -170 * (len(self.ng.nodes) // 8))
        for k, v in kw.items():
            setattr(nd, k, v)
        for k, v in (ins or {}).items():
            if hasattr(v, "node"):
                self.ng.links.new(v, nd.inputs[k])
            else:
                nd.inputs[k].default_value = v
        return nd

    def m(self, op, a, b=0.0):
        return self.n("ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]

    def named(self, name, kind="FLOAT"):
        return self.n("GeometryNodeInputNamedAttribute", {"Name": name}, data_type=kind).outputs[0]

    def far(self, place, size):
        """True where something ``size`` m large at ``place`` is seen from so far that Far will do, or ``Level`` says so."""
        cam = self.n("GeometryNodeInputActiveCamera").outputs[0]
        at = self.n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="RELATIVE").outputs["Location"]
        dist = self.n("ShaderNodeVectorMath", {0: at, 1: place}, operation="DISTANCE").outputs["Value"]
        proj = self.n("GeometryNodeCameraInfo", {"Camera": cam}).outputs["Projection Matrix"]
        px = self.m("ABSOLUTE", self.n("FunctionNodeSeparateMatrix", {0: proj}).outputs[0])
        seen = self.m("DIVIDE", self.m("MULTIPLY", dist, 2 * 35.0 / 36.0), self.m("MAXIMUM", px, 1e-3))          # as a 35 mm lens would see it
        auto = self.m("GREATER_THAN", seen, self.m("MULTIPLY", size, FAR_FROM))
        lv = self.i["Level"]
        own = self.m("GREATER_THAN", lv, .5)
        return self.m("ADD", self.m("MULTIPLY", own, self.n("ShaderNodeMath", {0: lv, 1: 2.0, 2: .1}, operation="COMPARE").outputs[0]),
                      self.m("MULTIPLY", self.m("SUBTRACT", 1.0, own), auto))

    def done(self, out):
        self.n("NodeGroupOutput", {0: out})
        self.ng["fr_version"] = VERSION
        return self.ng


def _group_one():
    q = _G(GROUP, (("Near", "NodeSocketObject"), ("Far", "NodeSocketObject"), ("Level", "NodeSocketInt"), ("Size", "NodeSocketFloat")))
    if q.ready:
        return q.ng
    near, far = (q.n("GeometryNodeObjectInfo", {"Object": q.i[k], "As Instance": True}, transform_space="ORIGINAL").outputs["Geometry"] for k in ("Near", "Far"))
    return q.done(q.n("GeometryNodeSwitch", {0: q.far((0.0, 0.0, 0.0), q.i["Size"]), 1: near, 2: far}, input_type="GEOMETRY").outputs[0])


def _group_many():
    q = _G(GROUP_MANY, (("Shapes", "NodeSocketCollection"), ("Level", "NodeSocketInt")))
    if q.ready:
        return q.ng
    pts = q.n("GeometryNodeMeshToPoints", {"Mesh": q.i["Geometry"]}).outputs[0]
    all_ = q.n("GeometryNodeCollectionInfo", {"Collection": q.i["Shapes"], "Separate Children": True, "Reset Children": True}, transform_space="ORIGINAL").outputs[0]
    far = q.far(q.n("GeometryNodeInputPosition").outputs[0], q.named("size"))
    k = q.n("GeometryNodeSwitch", {0: far, 1: q.named("near", "INT"), 2: q.named("far", "INT")}, input_type="INT").outputs[0]
    rot = q.n("FunctionNodeEulerToRotation", {0: q.named("turn", "FLOAT_VECTOR")}).outputs[0]
    s = q.named("scale")
    return q.done(q.n("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": all_, "Pick Instance": True, "Instance Index": k, "Rotation": rot, "Scale": s}).outputs[0])


def _slot(mod, name):
    it = next(i for i in mod.node_group.interface.items_tree if i.name == name and getattr(i, "in_out", "") == "INPUT")
    return getattr(mod.properties.inputs, it.identifier)


def _modifier(ob, group, **vals):
    mod = ob.modifiers.get(group.name) or ob.modifiers.new(group.name, "NODES")
    mod.node_group = group
    mod.show_expanded = False
    for k, v in vals.items():
        _slot(mod, k).value = v
    return mod


def set_level(ob, level: str = "AUTO") -> None:
    """Which form is drawn: "AUTO" by its size in the picture, or always "NEAR" or "FAR"; "CLOSE": Close-up, one thing only, for a picture
    without task 0918's switch (its mesh stays in the project until another level is chosen)."""
    mod = ob.modifiers.get(GROUP) or ob.modifiers.get(GROUP_MANY)
    if TEXT in ob:
        lib = _library(asked(ob))
        was = _slot(mod, "Near").value
        near = lib["near"]
        if level == "CLOSE":
            near = _close_object(asked(ob))
        _slot(mod, "Near").value = near
        if was is not None and was.get(LEVEL) == "close" and was != near and was.users <= 1:
            me = was.data
            bpy.data.objects.remove(was)
            if me.users == 0:
                bpy.data.meshes.remove(me)
    elif level == "CLOSE":
        raise ValueError("many things at once have no Close-up of their own: take_out the one in front")
    _slot(mod, "Level").value = 1 if level == "CLOSE" else LEVELS[level]
    ob.update_tag()


def _close_object(a):
    key = "close " + core.shape_key(a)
    for o in bpy.data.objects:
        if o.get(SHAPE) == key:
            return o
    me = mesh(a, "close")
    o = bpy.data.objects.new(me.name, me)
    o[SHAPE], o[LEVEL] = key, "close"
    return o


# ---------------------------------------------------------------------------------------------------------------------
# in the scene
# ---------------------------------------------------------------------------------------------------------------------

def _collection(scene):
    c = bpy.data.collections.get(COLLECTION)
    if c is None or c.library is not None:
        c = bpy.data.collections.new(COLLECTION)
    if c.name not in {q.name for q in scene.collection.children_recursive}:
        scene.collection.children.link(c)
    return c


def _numbers(a: dict) -> tuple:
    """(colour, (wear, its own chance, its form))."""
    return core.colour_of(a), (a["wear"], (a["number"] * .61803398875) % 1.0, 0.0)


def _reach(a: dict) -> float:
    i = core.info(a)
    return max(i.box[1][0] - i.box[0][0], i.box[1][1] - i.box[0][1], i.height)


def add(scene, a: dict, at=(0.0, 0.0, 0.0), heading: float = 0.0, name: str = "", tilt=(0.0, 0.0)):
    """One thing as an object of its own. ``heading`` and ``tilt`` in degrees."""
    ob = bpy.data.objects.new(name or core.things()[a["thing"]].label, _library(a)["near"].data)
    ob.location = at
    ob.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(heading))
    _dress(ob, a)
    _collection(scene).objects.link(ob)
    return ob


def _dress(ob, a: dict) -> None:
    lib = _library(a)
    ob.data = lib["near"].data
    ob[TEXT] = json.dumps(a)
    c, w = _numbers(a)
    store_array(ob, looks.COLOUR, c), store_array(ob, looks.WEAR, w)
    _modifier(ob, _group_one(), Near=lib["near"], Far=lib["far"], Size=_reach(a))
    ob.update_tag()


def asked(ob) -> dict:
    return json.loads(ob[TEXT])


def things(scene) -> list:
    """Every object of this module in the scene: single things and objects of many."""
    return [o for o in scene.objects if TEXT in o or MANY in o]


def change(ob, **other) -> dict:
    """Something else about one thing: a size, a choice, its colour or wear. Returns the new ask."""
    a = core.again(asked(ob), **other)
    _dress(ob, a)
    return a


def add_many(scene, rows, name: str = "Garden things"):
    """Many things as one object. A row: ``(ask, (x, y, z), heading)`` and, if wanted, ``(tilt x, tilt y)`` and a size factor; degrees."""
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    asks, place, out = [], {}, []
    for r in rows:
        a, at, heading, tilt, k = (*r, *((0.0, 0.0), 1.0)[len(r) - 3:])
        key = json.dumps(a, sort_keys=True)
        if key not in place:
            place[key] = len(asks)
            asks.append(a)
        out.append([place[key], *(round(float(x), 4) for x in (*at, heading, *tilt, k))])
    ob[MANY] = json.dumps({"asks": asks, "rows": out}, separators=(",", ":"))
    _write_many(ob)
    _collection(scene).objects.link(ob)
    return ob


def rows(ob) -> list:
    """The rows of an object of many, as ``add_many`` takes them."""
    q = json.loads(ob[MANY])
    return [(q["asks"][r[0]], tuple(r[1:4]), r[4], (r[5], r[6]), r[7]) for r in q["rows"]]


def _write_many(ob) -> None:
    q = json.loads(ob[MANY])
    asks, R = q["asks"], np.array(q["rows"], float).reshape(-1, 8)
    libs = [_library(a) for a in asks]
    name = f"FR shapes of {ob.name}"
    mod = ob.modifiers.get(GROUP_MANY)
    coll = _slot(mod, "Shapes").value if mod is not None and mod.node_group is not None else None
    coll = coll or bpy.data.collections.new(name)
    want = {o for lib in libs for o in lib.values()}
    for o in [o for o in coll.objects if o not in want]:
        coll.objects.unlink(o)
    have = set(coll.objects)
    for o in want - have:
        coll.objects.link(o)
    order = {n: i for i, n in enumerate(sorted((o.name for o in want), key=lambda n: n.encode()))}               # the nodes sort them by name
    k = R[:, 0].astype(int)
    nums = [_numbers(a) for a in asks]
    size = np.array([_reach(a) for a in asks] or [0.0])
    me = bpy.data.meshes.new(ob.data.name)
    me.from_pydata(R[:, 1:4].tolist(), [], [])

    def put(n, kind, v):
        if len(R):
            me.attributes.new(n, kind, "POINT").data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.ascontiguousarray(v).ravel())
    near, far = (np.array([order[lib[lv].name] for lib in libs] or [0], np.int32) for lv in ("near", "far"))
    put("near", "INT", near[k]), put("far", "INT", far[k])
    put("turn", "FLOAT_VECTOR", np.radians(np.stack([R[:, 5], R[:, 6], R[:, 4]], 1)).astype(np.float32))
    put("scale", "FLOAT", R[:, 7].astype(np.float32)), put("size", "FLOAT", (size[k] * R[:, 7]).astype(np.float32))
    put(looks.COLOUR, "FLOAT_VECTOR", np.array([n[0] for n in nums] or [(0, 0, 0)], np.float32)[k])
    put(looks.WEAR, "FLOAT_VECTOR", np.array([n[1] for n in nums] or [(0, 0, 0)], np.float32)[k])
    old, ob.data = ob.data, me
    n = old.name
    if old.users == 0:
        bpy.data.meshes.remove(old)
        me.name = n
    _modifier(ob, _group_many(), Shapes=coll)
    ob.update_tag()


def take_out(scene, ob, row: int):
    """One row of an object of many becomes an object of its own, where it stands. The row is gone from the many."""
    q = json.loads(ob[MANY])
    a, at, heading, tilt, k = rows(ob)[row]
    one = add(scene, a, at, heading, tilt=tilt)
    one.scale = (k, k, k)
    one.matrix_world = ob.matrix_basis @ one.matrix_basis if ob.parent is None else ob.matrix_world @ one.matrix_basis
    del q["rows"][row]
    used = sorted({r[0] for r in q["rows"]})
    q["asks"] = [q["asks"][i] for i in used]
    for r in q["rows"]:
        r[0] = used.index(r[0])
    ob[MANY] = json.dumps(q, separators=(",", ":"))
    _write_many(ob)
    return one


def row_at(ob, matrix) -> int | None:
    """The row a click hit: ``matrix`` as ``scene.ray_cast`` gives it for an instance."""
    R = np.array(json.loads(ob[MANY])["rows"], float).reshape(-1, 8)
    if not len(R):
        return None
    at = np.array((ob.matrix_world.inverted() @ Matrix(matrix)).translation)
    d = np.linalg.norm(R[:, 1:4] - at, axis=1)
    i = int(np.argmin(d))
    return i if d[i] < .01 else None


def place_of(row) -> Matrix:
    """A row's place in the frame of its object."""
    _a, at, heading, tilt, k = row
    return Matrix.LocRotScale(at, Euler((math.radians(tilt[0]), math.radians(tilt[1]), math.radians(heading))), (k, k, k))


def remove(*obs) -> None:
    """Take things out, and the shapes nothing else uses."""
    colls = [_slot(o.modifiers[GROUP_MANY], "Shapes").value for o in obs if MANY in o and GROUP_MANY in o.modifiers]
    data = {o.data for o in obs if MANY in o}
    bpy.data.batch_remove(list(obs))
    bpy.data.batch_remove([c for c in colls if c is not None] + [d for d in data if d.users == 0])
    tidy()


# ---------------------------------------------------------------------------------------------------------------------
# Close-up (task 0918): forms made for a picture and taken out after it
# ---------------------------------------------------------------------------------------------------------------------

def _recipe(a: dict) -> dict:
    """What the form is made from: nothing of colour, wear or place, so equal shapes share one."""
    return {**a, "colour": "", "wear": 0.0, "number": a["number"] % core.things()[a["thing"]].forms}


def _make_close(recipe: dict, _have):
    return mesh(recipe, "close", "close-up")


def _box(a):
    return np.array(core.info(a).box, float)


def _one(ob, _near) -> list:
    a = asked(ob)
    return [_close.Thing("garden", _recipe(a), box=_box(a))]


def _of_many(ob, near) -> list:
    """The rows that come close, each a Close-up form of its own."""
    out, by = [], {}
    for r in rows(ob):
        by.setdefault(json.dumps(_recipe(r[0]), sort_keys=True), []).append(r)
    for key, rs in by.items():
        a = json.loads(key)
        M = np.array([np.array(place_of(r)) for r in rs])
        for hit, m in zip(near(M, _box(a)), M):
            if hit:
                out.append(_close.Thing("gardens", a, M=m, box=_box(a), instance=True))
    return out


try:
    from . import close_up as _close
except ImportError:                                           # task 0918 is not in this version yet
    _close = None
CLOSE_UP = () if _close is None else (
    _close.Source("garden", _make_close, tag=TEXT, things=_one, modifiers=(GROUP,)),
    _close.Source("gardens", _make_close, tag=MANY, things=_of_many, modifiers=(GROUP_MANY,), many=True))
