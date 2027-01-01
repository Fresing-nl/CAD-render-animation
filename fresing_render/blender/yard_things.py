"""Things of quays, ports and industrial yards in the scene (task 1015d): one object each, or one object for thousands.

The shapes are ``core/yard_things/``'s, the materials ``yard_looks.py``'s. ``add`` makes an object of its own, a prop like the others
(``fr_prop`` = "YARD"): click, drag, turn, delete. ``add_many`` makes ONE object whose points are the things' places: every shape is one
mesh used as often as needed. Both show Normal or Far by how big a thing is in the active camera's picture; colour, wear and number are
numbers on the thing or its row, read by the materials. What was asked for stays on the object (``fr_yard_ask`` / ``fr_yard_rows``)."""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import yard_things as Y
from . import surroundings as sur
from . import yard_looks as looks
from .maker_scatter import _rebuild, _sock, _Tree, get_input, set_input

PROP = "YARD"                          # the value of ``fr_prop`` on one thing
ASK, ROWS, LEVEL = "fr_yard_ask", "fr_yard_rows", "fr_yard_level"
MODIFIER, GROUP, GROUP_MANY = "FR yard thing", "FR yard thing", "FR yard things"
VERSION = 1
MODES = {"AUTO": 0, "NEAR": 1, "FAR": 2, "CLOSE": 1}
PICTURE = 2560.0                       # points: the picture's width the levels are chosen for
SMALLEST = 34.0                        # points: smaller than this in the picture: Far
KEY = "fr_yard_key"


# ------------------------------------------------------------------------------------------------------------------ meshes


def _key(a: dict) -> str:
    return json.dumps(Y.shape_key(a))


def _mesh(a: dict, *levels) -> bpy.types.Mesh:
    """The mesh of an ask, shared by all that have the same shape. Two levels in one: ``fr_lod`` says which face is whose."""
    key = f"{_key(a)}|{'+'.join(levels)}|{VERSION}"
    kind = Y.things()[a["thing"]]
    stem = f"{kind.label} {levels[0]}"
    for name in _names(stem):                                      # (a stem's meshes follow each other: .001, .002 …)
        me = bpy.data.meshes.get(name)
        if me is None:
            break
        if me.get(KEY) == key:
            return me
    drawn = [Y.draw(a, lv) for lv in levels]
    me = bpy.data.meshes.new(stem)
    words = list(dict.fromkeys(w for m in drawn for w in m.looks))
    at = np.cumsum([0] + [len(m.verts) for m in drawn])
    cat = np.concatenate
    verts, sizes = cat([m.verts for m in drawn]), cat([m.sizes for m in drawn])
    loops = cat([m.loops + o for m, o in zip(drawn, at)])
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops.astype(np.int32))
    me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(sizes)[:-1]].astype(np.int32))
    me.polygons.foreach_set("material_index", cat([np.array([words.index(w) for w in m.looks], np.int32)[m.look] for m in drawn]))
    soft = cat([m.soft for m in drawn])
    me.polygons.foreach_set("use_smooth", soft)
    me.update(calc_edges=True)
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", cat([m.uv for m in drawn]).astype(np.float32).ravel())
    for name, kind_, dom, v in ((looks.EDGE, "FLOAT", "CORNER", cat([m.edge for m in drawn])), (looks.TONE, "FLOAT", "FACE", cat([m.tone for m in drawn])),
                                ("fr_lod", "INT", "FACE", cat([np.full(len(m.sizes), i + 1) for i, m in enumerate(drawn)]))):
        me.attributes.new(name, kind_, dom).data.foreach_set("value", v.astype(np.int32 if kind_ == "INT" else np.float32))
    _creases(me, soft, 50.0)
    for w in words:
        me.materials.append(looks.material(w))
    me[KEY] = key
    return me


def _creases(me, soft, angle: float) -> None:
    """A round face stays round over an edge up to ``angle``; the others are flat. (Blender's own function makes every face round.)"""
    n = len(me.polygons)
    nrm = np.empty(3 * n, np.float32)
    me.polygons.foreach_get("normal", nrm)
    nrm = nrm.reshape(-1, 3)
    size, edge = np.empty(n, np.int32), np.empty(len(me.loops), np.int32)
    me.polygons.foreach_get("loop_total", size)
    me.loops.foreach_get("edge_index", edge)
    face = np.repeat(np.arange(n), size)
    order = np.argsort(edge, kind="stable")
    e, f = edge[order], face[order]
    two = np.flatnonzero(e[1:] == e[:-1])
    a, b = f[two], f[two + 1]
    hard = np.einsum("ij,ij->i", nrm[a], nrm[b]) < math.cos(math.radians(angle))
    sharp = np.zeros(len(me.edges), bool)
    sharp[e[two[hard]]] = True
    me.edges.foreach_set("use_edge_sharp", sharp)


def _names(stem: str):
    yield stem
    k = 1
    while True:
        yield f"{stem}.{k:03d}"
        k += 1


def _numbers(a: dict) -> tuple:
    """(colour, wear, seed) as the materials read them."""
    return Y.colour_of(a), float(a.get("wear", .3)), (int(a.get("number", 0)) * 0.61803398875) % 1.0


# --------------------------------------------------------------------------------------------------------- Normal or Far


def _far(T, G, pos, tall):
    """True where a thing ``tall`` m big is small in the active camera's picture (or as "Mode" says)."""
    cam = T.camera(pos)
    points = T.math("DIVIDE", T.math("MULTIPLY", T.math("MULTIPLY", tall, T.math("ABSOLUTE", cam[3])), PICTURE / 2), T.math("MAXIMUM", cam[5], 0.01))
    small = T.boolean("AND", T.math("LESS_THAN", points, SMALLEST), cam[6])
    auto = T.boolean("AND", small, T.math("LESS_THAN", G["Mode"], 0.5))
    return T.boolean("OR", auto, T.math("GREATER_THAN", G["Mode"], 1.5))


def _group_one():
    """One thing: leaves out the faces of the level that is not shown."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == VERSION:
        return ng
    ng = _rebuild(GROUP)
    ng["fr_version"] = VERSION
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None), ("Mode", "NodeSocketInt", 0), ("Size", "NodeSocketFloat", 1.0)):
        _sock(ng, name, "INPUT", kind, default)
    _sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = _Tree(ng)
    G = T.n("NodeGroupInput").outputs
    out = T.n("NodeGroupOutput")
    here = T.out(T.n("GeometryNodeObjectInfo", {"Object": T.out(T.n("GeometryNodeSelfObject"))}, transform_space="ORIGINAL"), "Location")
    far = _far(T, G, here, G["Size"])
    want = T.math("ADD", 1.0, far)
    gone = T.boolean("NOT", T.math("COMPARE", T.attr("fr_lod", "INT"), want))
    cut = T.n("GeometryNodeDeleteGeometry", {"Geometry": G["Geometry"], "Selection": gone}, domain="FACE")
    T.L.new(T.out(cut), out.inputs[0])
    return ng


def _group_many():
    """Thousands: a point is a place, the shapes come from two collections no scene holds."""
    ng = bpy.data.node_groups.get(GROUP_MANY)
    if ng is not None and ng.get("fr_version") == VERSION:
        return ng
    ng = _rebuild(GROUP_MANY)
    ng["fr_version"] = VERSION
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None), ("Mode", "NodeSocketInt", 0), ("Normal", "NodeSocketCollection", None), ("Far", "NodeSocketCollection", None)):
        _sock(ng, name, "INPUT", kind, default)
    _sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = _Tree(ng)
    G = T.n("NodeGroupInput").outputs
    out = T.n("NodeGroupOutput")
    pos = T.out(T.n("GeometryNodeInputPosition"))
    me = T.n("GeometryNodeObjectInfo", {"Object": T.out(T.n("GeometryNodeSelfObject"))}, transform_space="ORIGINAL")
    there = T.out(T.n("FunctionNodeTransformPoint", {"Vector": pos, "Transform": T.out(me, "Transform")}))
    far = _far(T, G, there, T.attr("fr_yard_size", "FLOAT"))
    turn = T.out(T.n("ShaderNodeCombineXYZ", {"Z": T.attr("fr_yard_turn", "FLOAT")}))
    join = T.n("GeometryNodeJoinGeometry")
    for name, sel in (("Far", far), ("Normal", T.boolean("NOT", far))):
        ci = T.n("GeometryNodeCollectionInfo", {"Collection": G[name], "Separate Children": True, "Reset Children": True}, transform_space="ORIGINAL")
        iop = T.n("GeometryNodeInstanceOnPoints", {"Points": G["Geometry"], "Selection": sel, "Instance": ci.outputs[0], "Pick Instance": True,
                                                   "Instance Index": T.attr("fr_yard_shape", "INT"), "Rotation": T.out(T.n("FunctionNodeEulerToRotation", {0: turn}))})
        T.L.new(iop.outputs[0], join.inputs[0])
    T.L.new(join.outputs[0], out.inputs[0])
    return ng


def _set(mod, **values) -> None:
    for name, v in values.items():
        set_input(mod, name, v)


# ------------------------------------------------------------------------------------------------------------------ one thing


def _show(ob, a: dict) -> None:
    """The mesh, the numbers and the level of one thing as its ask and its level say."""
    level = ob.get(LEVEL, "AUTO")
    old = ob.data
    ob.data = _mesh(a, Y.CLOSE) if level == "CLOSE" else _mesh(a, Y.NEAR, Y.FAR)
    if old is not None and old is not ob.data and old.users == 0 and KEY in old:
        bpy.data.meshes.remove(old)
    ob[ASK] = json.dumps(a)
    colour, wear, seed = _numbers(a)
    ob[looks.COLOUR], ob[looks.WEAR], ob[looks.SEED] = colour, wear, seed
    ob.color = (*colour, 1.0)
    mod = ob.modifiers.get(MODIFIER) or ob.modifiers.new(MODIFIER, "NODES")
    mod.node_group = _group_one()
    lo, hi = Y.info(a).box
    _set(mod, Mode=MODES[level], Size=float(max(np.subtract(hi, lo))))
    ob.update_tag()


def add(scene, a: dict, at=(0.0, 0.0, 0.0), heading: float = 0.0):
    """One thing as an object of its own, a prop: click, drag, turn, delete, Shift+D."""
    ob = bpy.data.objects.new(Y.things()[a["thing"]].label, _mesh(a, Y.NEAR, Y.FAR))
    ob[sur.PROP_TAG] = PROP
    _show(ob, a)
    ob.location = at
    ob.rotation_euler = (0.0, 0.0, math.radians(heading))
    sur._collection(scene, sur.PROPS_COLLECTION).objects.link(ob)
    return ob


# ------------------------------------------------------------------------------------------------------------------ thousands


def _holders(name: str, shapes: list, level: str, uid: str) -> bpy.types.Collection:
    """A collection no scene holds, one object a shape. Collection Info takes them in the order of their names."""
    col = bpy.data.collections.new(f"{name} {level}")
    for i, a in enumerate(shapes):
        ob = bpy.data.objects.new(f"FRy {uid} {level} {i:05d}", _mesh(a, level))
        col.objects.link(ob)
    return col


def _drop(col) -> None:
    if col is None:
        return
    for ob in list(col.objects):
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.data.collections.remove(col)


def _fill(ob, rows: list, level: str) -> None:
    """Writes ``rows`` [(ask, (x, y, z), heading) …] into the object: its points and the shapes they use."""
    shapes, index = [], {}
    for a, _at, _h in rows:
        k = _key(a)
        if k not in index:
            index[k] = len(shapes)
            shapes.append(a)
    me = ob.data
    n = len(rows)
    me.clear_geometry()
    me.vertices.add(n)
    me.vertices.foreach_set("co", np.array([r[1] for r in rows], np.float32).ravel())
    size = [float(max(np.subtract(*reversed(Y.info(a).box)))) for a in shapes]
    own = [_numbers(r[0]) for r in rows]
    shape = np.array([index[_key(r[0])] for r in rows], np.int32)
    for name, kind, v in (("fr_yard_shape", "INT", shape), ("fr_yard_turn", "FLOAT", np.radians([r[2] for r in rows])), ("fr_yard_size", "FLOAT", np.array(size)[shape]),
                          (looks.WEAR, "FLOAT", np.array([o[1] for o in own])), (looks.SEED, "FLOAT", np.array([o[2] for o in own]))):
        me.attributes.new(name, kind, "POINT").data.foreach_set("value", v.astype(np.int32 if kind == "INT" else np.float32))
    c = np.ones((n, 4), np.float32)
    c[:, :3] = [o[0] for o in own]
    me.attributes.new(looks.COLOUR, "FLOAT_COLOR", "POINT").data.foreach_set("color", c.ravel())
    ob[ROWS] = json.dumps([[a, [round(float(x), 5) for x in at], round(float(h), 4)] for a, at, h in rows], separators=(",", ":"))
    ob[LEVEL] = level
    mod = ob.modifiers.get(MODIFIER) or ob.modifiers.new(MODIFIER, "NODES")
    old = [get_input(mod, k) for k in ("Normal", "Far")] if mod.node_group else []
    mod.node_group = _group_many()
    uid = f"{abs(hash((ob.name, n, len(bpy.data.objects)))) % 16 ** 6:06x}"
    _set(mod, Mode=MODES[level], Normal=_holders(ob.name, shapes, Y.CLOSE if level == "CLOSE" else Y.NEAR, uid), Far=_holders(ob.name, shapes, Y.FAR, uid))
    for col in old:
        if isinstance(col, bpy.types.Collection):
            _drop(col)
    ob.update_tag()


def add_many(scene, rows, name: str = "Yard things"):
    """One object for all ``rows`` [(ask, (x, y, z), heading) …]; still asked by row."""
    rows = [(dict(a), tuple(at), float(h)) for a, at, h in rows]
    if not rows:
        raise ValueError("No things to place")
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    ob["fr_yard_many"] = True
    sur._collection(scene, sur.PROPS_COLLECTION).objects.link(ob)
    _fill(ob, rows, "AUTO")
    return ob


def rows(ob) -> list:
    """What stands in an ``add_many`` object, row by row: (ask, (x, y, z), heading)."""
    return [(a, tuple(at), h) for a, at, h in json.loads(ob.get(ROWS, "[]"))]


def take_out(scene, ob, row: int):
    """A row becomes an object of its own; the rows after it move up one."""
    all_ = rows(ob)
    a, at, h = all_.pop(row)
    one = add(scene, a, tuple(ob.matrix_basis @ Vector(at)), h + math.degrees(ob.rotation_euler.z))
    if all_:
        _fill(ob, all_, ob.get(LEVEL, "AUTO"))
    else:
        remove(ob)
    return one


def remove(ob) -> None:
    """The object with everything only it used."""
    mod = ob.modifiers.get(MODIFIER)
    cols = [c for c in (get_input(mod, k) for k in ("Normal", "Far")) if c is not None] if mod is not None else []
    me = ob.data
    bpy.data.objects.remove(ob)
    if me is not None and me.users == 0:
        bpy.data.meshes.remove(me)
    for col in cols:
        _drop(col)


# ------------------------------------------------------------------------------------------------------------------ asked, changed


def is_thing(ob) -> bool:
    return ob is not None and ASK in ob.keys()


def asked(ob, row: int | None = None) -> dict:
    """What was asked for: of one thing, or of a row of many."""
    return json.loads(ob[ASK]) if row is None else rows(ob)[row][0]


def change(ob, row: int | None = None, **what) -> dict:
    """Another colour, wear, number, size or choice; returns the new ask. A wrong one raises and changes nothing."""
    old = asked(ob, row)
    want = {**{k: v for k, v in old.items() if k != "thing"}, **what}
    a = Y.ask(old["thing"], **want)
    if row is None:
        _show(ob, a)
    else:
        all_ = rows(ob)
        all_[row] = (a, *all_[row][1:])
        _fill(ob, all_, ob.get(LEVEL, "AUTO"))
    return a


def set_level(ob, level: str) -> None:
    """"AUTO" = by its size in the picture · "NEAR" · "FAR" · "CLOSE" = the form for a picture from close by."""
    if level not in MODES:
        raise ValueError(f"A level is one of {', '.join(MODES)}, not {level!r}")
    ob[LEVEL] = level
    if is_thing(ob):
        _show(ob, asked(ob))
    else:
        _fill(ob, rows(ob), level)


def things(scene) -> list:
    """Every object of this module in the scene: single things and objects of many."""
    return [ob for ob in scene.objects if ASK in ob.keys() or ROWS in ob.keys()]


def row_at(ob, matrix) -> int | None:
    """The row a click hit: ``matrix`` as ``scene.ray_cast`` gives it for an instance."""
    at = np.array([r[1] for r in rows(ob)], float).reshape(-1, 3)
    if not len(at):
        return None
    d = np.linalg.norm(at - np.array((ob.matrix_world.inverted() @ Matrix(matrix)).translation), axis=1)
    i = int(np.argmin(d))
    return i if d[i] < 0.01 else None


# ------------------------------------------------------------------------------------------------------------------ Close-up (task 0918)


def _recipe(a: dict) -> dict:
    """What a Close-up form is made from: no colour, wear or place, so equal shapes share one."""
    return {**a, "colour": "", "wear": 0.0, "number": a["number"] % max(1, Y.things()[a["thing"]].forms)}


def _make_close(recipe: dict, _have):
    me = _mesh(recipe, Y.CLOSE)
    out = me.copy()                                                # (the picture's own: taken out after it)
    if not me.users:
        bpy.data.meshes.remove(me)
    return out


def _one(ob, _near) -> list:
    a = asked(ob)
    return [_close.Thing("yard", _recipe(a), box=np.array(Y.info(a).box, float))]


def _of_many(ob, near) -> list:
    """The rows that come close, each a Close-up form of its own."""
    by, out = {}, []
    for a, at, h in rows(ob):
        by.setdefault(json.dumps(_recipe(a), sort_keys=True), []).append(np.array(Matrix.Translation(at) @ Matrix.Rotation(math.radians(h), 4, "Z")))
    for key, places in by.items():
        a = json.loads(key)
        box, M = np.array(Y.info(a).box, float), np.array(places)
        out += [_close.Thing("yards", a, M=m, box=box, instance=True) for hit, m in zip(near(M, box), M) if hit]
    return out


try:
    from . import close_up as _close
except ImportError:                                                # task 0918 is not in this version yet
    _close = None
CLOSE_UP = () if _close is None else (
    _close.Source("yard", _make_close, tag=ASK, things=_one, modifiers=(MODIFIER,)),
    _close.Source("yards", _make_close, tag=ROWS, things=_of_many, modifiers=(MODIFIER,), many=True))
