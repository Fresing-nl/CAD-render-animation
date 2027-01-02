"""What stands beside and hangs above the scene's railway tracks: overhead line, third rail (task 0904f); signals, boards, platforms, fences …
(0904f2: ``rail_side.py`` chooses them, here they are drawn with the rest). How others use it:
``tasks/0904/BESIDE-API.md``. The numbers: ``core/rail_wire.py``, ``core/rail_wire_parts.py``; the shapes: ``core/rail_beside_shapes.py``.

- **Saved are only choices**: one text (``CHOICES`` on this module's collection) with ``rail_wire.Wire`` and ``core/rail_side.Side``. Everything else is made again
  from the tracks: when they change (``rails.FOLLOW``), after loading, undo and a save, which empties every mesh here.
- **Two objects per square of 512 m** (tag ``TAG``): the places of parts as points, the wires as lines. One node group each puts the
  parts there – plain ones further away, nothing where the camera does not look – and gives the wires their thickness. The 3D view
  shows plain parts and lines. Nothing runs in Python while a film plays or renders.
- **Three collections of shapes** (tag ``SHAPES``): the finest (a camera a few metres away), detailed, plain – each part once for the
  whole project (``rail_beside_shapes.LEVELS``)."""

import hashlib
import json
import math
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import rail_beside_shapes as BS
from ..core import rail_side as SD
from ..core import rail_side_parts as SP
from ..core import rail_side_shapes as SS
from ..core import rail_wire as RW
from ..core import rail_wire_parts as WP
from ..core import rail_wire_types as WT
from . import maker_scatter as MS
from . import maker_terrain as MT
from . import rail_beside_looks as BL
from . import rail_looks as RL
from . import rail_side as SB
from . import rails as R

COLL, COLL_TAG = "FR beside the rails", "fr_rail_beside"
CHOICES = "fr_rail_beside_set"        # on the collection: {"wire": {…}} as JSON
KEY = "fr_rail_beside_key"            # what was drawn, and what a mesh was written from
TAG = "fr_rail_beside_of"             # on an object: "parts|x|y" / "wires|x|y" / "lamps|x|y" / "platform|id"
SHAPES = "fr_rail_beside_shape"       # on a shape and its collection: the level
PLACES, WIRES, LAMPS = "FR line places", "FR line wires", "FR line lamps"
GROUP_VERSION = 3
CELL = 512.0
REACH = 14.0                          # m a part reaches round its place
RING = 60.0                           # m round the camera where things are there though it does not see them: their shadows
THIN = 1.3e-4                         # half a wire is never thinner than so much of its distance (0.3 points in a 1,280 wide picture) …
FATTER = 6.0                          # … but at most so many times its own
GONE = 31000.0                        # a rod or wire is left out from so many times its thickness on (it would be 0.08 points)
TIMES: dict = {}
_DONE: dict = {}                      # what was worked out last: the line and what stands beside it, each by its tracks and choices


# ---------------------------------------------------------------------------------------------------- finding things

def collection(scene):
    for parent in [c for c in (MT.collection(scene),) if c is not None] + [scene.collection]:
        for c in parent.children:
            if c.get(COLL_TAG):
                return c
    return None


def _make_coll(scene):
    c, home = collection(scene), MT.collection(scene) or scene.collection
    if c is None:
        # Undo must keep the link to the parent. Reuse an empty collection from remove().
        c = next((child for child in home.children if child.get(COLL_TAG) == 0 and not child.objects and child.users == 1), None)
        if c is None:
            c = bpy.data.collections.new(COLL)
            home.children.link(c)
        c[COLL_TAG] = 1
    elif c.name not in home.children:                      # a terrain was made after the tracks: they went into it, so does this
        scene.collection.children.unlink(c)
        home.children.link(c)
    return c


def _objects(coll) -> dict:
    return {str(ob[TAG]): ob for ob in coll.objects if ob.get(TAG) is not None} if coll is not None else {}


def is_beside(ob) -> bool:
    return ob is not None and ob.get(TAG) is not None


def _saved(scene) -> dict:
    c = collection(scene)
    try:
        d = json.loads(c.get(CHOICES, "{}")) if c is not None else {}
    except ValueError:
        d = {}
    return d if isinstance(d, dict) else {}


def choices(scene) -> RW.Wire | None:
    """The overhead line's choices, None = the user has put none."""
    d = _saved(scene).get("wire")
    if not isinstance(d, dict):
        return None
    try:
        return RW.from_dict(d)
    except (RW.RailError, TypeError, ValueError):          # damaged: the usual line rather than none
        return RW.Wire()


def overhead(scene) -> RW.Overhead | None:
    """The scene's overhead line worked out; None without tracks or without a line. Kept: ask it as often as you like."""
    return _worked(scene)[0]


def beside(scene) -> SD.Beside | None:
    """The scene's signals, platforms, fences … worked out; None without tracks or when the user has put none. Kept too."""
    return _worked(scene)[1]


def _worked(scene) -> tuple:
    v, s, w = choices(scene), SB.choices(scene), R.worked(scene)
    if w is None or v is None and s is None:
        return None, None
    from . import rail_works
    rests = rail_works.rests(scene) if v is not None and w.net.works else {}
    text = R.text(scene)
    b = SD.Beside(w, s) if s is not None and ("b", text, s) not in _DONE else _DONE.get(("b", text, s))
    of = ("o", text, json.dumps(None if v is None else RW.to_dict(v), sort_keys=True), b.flats_key if b is not None else (), tuple(sorted(rests.items())))
    o = _DONE.get(of)
    if o is None and v is not None:
        o = RW.Overhead(w, v, flats=b.flats if b is not None else (), rests=rests)
    if b is not None:
        at = (of, SB.ground_key(scene))
        if b.placed != at:                                 # (a signal moved: the line is not worked out again)
            t0 = time.perf_counter()
            b.place([(*o.post_at(f, j)[:2], 0.55) for f in o.frames for j in range(len(f.posts))] if o is not None else (), SB.busy(scene))
            b.placed = at
            TIMES["work"] = time.perf_counter() - t0
    _DONE.clear()
    _DONE[of] = o
    if b is not None:
        _DONE[("b", text, s)] = b
    return o, b


# ---------------------------------------------------------------------------------------------------- shapes

def _shape_coll(level: str, new: bool = True):
    c = next((c for c in bpy.data.collections if c.get(SHAPES) == level and c.library is None), None)
    if c is None and new:
        c = bpy.data.collections.new(f"FR line parts {level}")
        c[SHAPES] = level
    if c is not None and new and len(c.objects) < len(BS.PARTS):
        for i in range(len(c.objects), len(BS.PARTS)):
            me = bpy.data.meshes.new("FR line part")
            ob = bpy.data.objects.new(f"FR line part {level} {i:04d}", me)
            ob[SHAPES] = level
            c.objects.link(ob)
    return c


def _fill_shapes(used=None) -> None:
    """The shapes' meshes: those that stand somewhere (``used``: names) – the others stay empty."""
    for level in BS.LEVELS:
        c = _shape_coll(level, False)
        if c is None:
            continue
        mats = None
        for name, ob in zip(BS.PARTS, sorted(c.objects, key=lambda o: o.name)):
            if (used is None or name in used) and not len(ob.data.vertices):
                mats = mats or [BL.material(m) for m in BS.MATS]
                if list(ob.data.materials) != mats:
                    ob.data.materials.clear()
                    for m in mats:
                        ob.data.materials.append(m)
                R._fill_mesh(ob.data, BS.shape(name, level).arrays())


# ---------------------------------------------------------------------------------------------------- node groups

def places_group():
    ng = bpy.data.node_groups.get(PLACES)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    ng, T, G, out = R._group(PLACES, [("Geometry", "NodeSocketGeometry", None), ("At", "NodeSocketVector", (0, 0, 0)),
                                      ("Picture", "NodeSocketFloat", MS.PICTURE), ("Radius", "NodeSocketFloat", 400.0),
                                      ("Fine", "NodeSocketCollection", None), ("Close", "NodeSocketCollection", None), ("Far", "NodeSocketCollection", None)])
    view, both = T.out(T.n("GeometryNodeIsViewport")), T.boolean
    rot, size, kind = T.attr("fr_rb_turn", "QUATERNION"), T.attr("fr_rb_size", "FLOAT_VECTOR"), T.attr("fr_rb_kind", "INT")

    def put(points, sel, name):
        ci = T.n("GeometryNodeCollectionInfo", {"Collection": G[name], "Separate Children": True, "Reset Children": True}, transform_space="ORIGINAL")
        return T.n("GeometryNodeInstanceOnPoints", {"Points": points, "Selection": sel, "Instance": ci.outputs[0], "Pick Instance": True,
                                                    "Instance Index": kind, "Rotation": rot, "Scale": size}).outputs[0]
    pos = T.out(T.n("ShaderNodeVectorMath", {0: T.out(T.n("GeometryNodeInputPosition")), 1: G["At"]}, operation="ADD"), "Vector")
    cam = T.camera(pos)
    far = R._meant(T, cam, G["Picture"])
    keep = both("OR", both("OR", T.seen(cam, REACH), T.math("LESS_THAN", cam[5], RING)), both("NOT", cam[6]))
    keep = both("AND", keep, both("NOT", both("AND", T.math("GREATER_THAN", far, T.attr("fr_rb_gone", "FLOAT")), cam[6])))
    pts = T.out(T.n("GeometryNodeDeleteGeometry", {"Geometry": G["Geometry"], "Selection": both("NOT", keep)}, domain="POINT"))
    near = both("AND", both("NOT", T.math("GREATER_THAN", far, T.attr("fr_rb_near", "FLOAT"))), cam[6])
    fine = both("AND", both("NOT", T.math("GREATER_THAN", far, T.attr("fr_rb_fine", "FLOAT"))), cam[6])
    join = T.n("GeometryNodeJoinGeometry")
    T.L.new(put(pts, fine, "Fine"), join.inputs[0])
    T.L.new(put(pts, both("AND", near, both("NOT", fine)), "Close"), join.inputs[0])
    T.L.new(put(pts, both("NOT", near), "Far"), join.inputs[0])
    shown = T.n("GeometryNodeSwitch", {"Switch": both("AND", R._cell_seen(T, G), both("NOT", view)), "True": join.outputs[0]}, input_type="GEOMETRY")
    simple = put(G["Geometry"], both("NOT", T.attr("fr_rb_small", "BOOLEAN")), "Far")
    pick = T.n("GeometryNodeSwitch", {"Switch": view, "False": shown.outputs[0], "True": simple}, input_type="GEOMETRY")
    T.L.new(pick.outputs[0], out.inputs[0])
    ng["fr_version"] = GROUP_VERSION
    return ng


WIRE_MATS = ("copper", "wire", "steel")


def wires_group():
    ng = bpy.data.node_groups.get(WIRES)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    ng, T, G, out = R._group(WIRES, [("Geometry", "NodeSocketGeometry", None), ("At", "NodeSocketVector", (0, 0, 0)),
                                     ("Picture", "NodeSocketFloat", MS.PICTURE), ("Radius", "NodeSocketFloat", 400.0)])
    view, both = T.out(T.n("GeometryNodeIsViewport")), T.boolean
    pos = T.out(T.n("ShaderNodeVectorMath", {0: T.out(T.n("GeometryNodeInputPosition")), 1: G["At"]}, operation="ADD"), "Vector")
    cam = T.camera(pos)
    far = R._meant(T, cam, G["Picture"])
    r = T.attr("fr_rb_r", "FLOAT")
    gone = both("AND", T.math("GREATER_THAN", far, T.math("MULTIPLY", r, 2.0 * GONE)), cam[6])
    left = T.n("GeometryNodeDeleteGeometry", {"Geometry": G["Geometry"], "Selection": gone}, domain="POINT").outputs[0]
    fat = T.math("MINIMUM", T.math("MAXIMUM", r, T.math("MULTIPLY", far, THIN)), T.math("MULTIPLY", r, FATTER))
    fat = T.n("GeometryNodeSwitch", {"Switch": cam[6], "False": r, "True": fat}, input_type="FLOAT").outputs[0]
    line = T.n("GeometryNodeMeshToCurve", {0: left}).outputs[0]
    ring = T.n("GeometryNodeCurvePrimitiveCircle", {"Resolution": 6, "Radius": 1.0}).outputs[0]
    tube = T.n("GeometryNodeCurveToMesh", {"Curve": line, "Profile Curve": ring, "Scale": fat}).outputs[0]
    for i, name in enumerate(WIRE_MATS):
        sel = T.out(T.n("FunctionNodeCompare", {"A": T.attr("fr_rb_mat", "INT"), "B": BS.MAT[name]}, data_type="INT", operation="EQUAL"))
        tube = T.n("GeometryNodeSetMaterial", {"Geometry": tube, "Selection": sel, "Material": BL.wire_material(name)}).outputs[0]
    shown = T.n("GeometryNodeSwitch", {"Switch": R._cell_seen(T, G), "True": tube}, input_type="GEOMETRY")
    pick = T.n("GeometryNodeSwitch", {"Switch": view, "False": shown.outputs[0], "True": G["Geometry"]}, input_type="GEOMETRY")
    T.L.new(pick.outputs[0], out.inputs[0])
    ng["fr_version"] = GROUP_VERSION
    return ng


# ---------------------------------------------------------------------------------------------------- writing

def lamps_group():
    """Lamps that go on and off: points with the frames they shine in; asked at every frame by Blender itself, no Python."""
    ng = bpy.data.node_groups.get(LAMPS)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    ng, T, G, out = R._group(LAMPS, [("Geometry", "NodeSocketGeometry", None), ("Lamp", "NodeSocketObject", None)])
    f = T.n("GeometryNodeInputSceneTime").outputs["Frame"]
    on = T.boolean("AND", T.math("GREATER_THAN", f, T.math("SUBTRACT", T.attr("fr_rb_from", "FLOAT"), 0.001)), T.math("LESS_THAN", f, T.math("SUBTRACT", T.attr("fr_rb_to", "FLOAT"), 0.001)))
    lamp = T.n("GeometryNodeObjectInfo", {"Object": G["Lamp"], "As Instance": True}, transform_space="ORIGINAL").outputs["Geometry"]
    got = T.n("GeometryNodeInstanceOnPoints", {"Points": G["Geometry"], "Selection": on, "Instance": lamp, "Rotation": T.attr("fr_rb_turn", "QUATERNION"),
                                               "Scale": T.attr("fr_rb_size", "FLOAT_VECTOR")})
    T.L.new(got.outputs[0], out.inputs[0])
    ng["fr_version"] = GROUP_VERSION
    return ng


SMALL = {"clamp_contact", "saddle", "ring", "warn", "number", "post_ring"} | {n for n, p in BS.PARTS.items() if p.gone < 200.0}


def _cells(o: RW.Overhead | None, ground, s: SD.Beside | None = None) -> dict:
    """{(what, x, y): arrays} – parts, wires and lamps handed out over squares."""
    parts, lines, lamps = WP.Parts(), WP.Lines(), []
    if o is not None:
        WP.overhead(o, None if ground is None else lambda x, y: float(np.asarray(ground(np.array([x]), np.array([y])))[0]), parts, lines, SB.km0(s))
        WP.third(o, parts)
    if s is not None:
        lamps = SP.things(s, ground, parts)[1]
    a, b = parts.arrays(), lines.arrays()
    out = {}
    if lamps:
        at, face = (np.array([q[i] for q in lamps], float) for i in (0, 1))
        x = np.cross(face, WP.Z)
        turn = WP.quats(x, np.cross(WP.Z, x), np.broadcast_to(WP.Z, x.shape))
        size = np.array([[q[2]] * 3 for q in lamps])
        colour = np.array([(*q[3], 0.0) for q in lamps])
        when = np.clip(np.array([q[4:6] for q in lamps], float), -1.0e7, 1.0e7)
        key = np.floor(at[:, :2] / CELL + 0.5).astype(int)
        for k in np.unique(key, axis=0):
            on = (key == k).all(1)
            out[("lamps", int(k[0]), int(k[1]))] = dict(at=at[on] - (k[0] * CELL, k[1] * CELL, 0.0), quat=turn[on], size=size[on], colour=colour[on], when=when[on])
    if len(a["kind"]):
        names = list(BS.PARTS)
        fine, near = (np.array([getattr(BS.PARTS[n], w) for n in names])[a["kind"]] for w in ("fine", "near"))
        gone = np.array([BS.PARTS[n].gone for n in names])[a["kind"]]
        rod = np.array([n.startswith("rod_") for n in names])[a["kind"]]
        gone = np.where(rod, a["size"][:, 0] * GONE, gone)
        small = np.array([n in SMALL for n in names])[a["kind"]] | (rod & (a["size"][:, 0] < 0.012))
        key = np.floor(a["at"][:, :2] / CELL + 0.5).astype(int)
        for k in np.unique(key, axis=0):
            on = (key == k).all(1)
            at = a["at"][on] - (k[0] * CELL, k[1] * CELL, 0.0)
            out[("parts", int(k[0]), int(k[1]))] = {**{n: a[n][on] for n in ("kind", "quat", "size", "colour", "tone", "run")}, "at": at,
                                                    "fine": fine[on], "near": near[on], "gone": gone[on], "small": small[on]}
    if len(b["n"]):
        first = np.concatenate([[0], np.cumsum(b["n"])[:-1]])
        last = first + b["n"] - 1
        key = np.floor(0.5 * (b["at"][first] + b["at"][last])[:, :2] / CELL + 0.5).astype(int)
        of = np.repeat(np.arange(len(first)), b["n"])
        for k in np.unique(key, axis=0):
            on = (key == k).all(1)
            pts = on[of]
            n = b["n"][on]
            i = np.arange(int(n.sum()))
            ends = np.cumsum(n) - 1
            e = np.stack([i, i + 1], 1)[~np.isin(i, ends)]
            out[("wires", int(k[0]), int(k[1]))] = dict(at=b["at"][pts] - (k[0] * CELL, k[1] * CELL, 0.0), r=b["r"][pts], mat=b["mat"][pts], edges=e)
    return out


def _fill(me, what: str, a: dict) -> None:
    me.clear_geometry()
    me.vertices.add(len(a["at"]))
    me.vertices.foreach_set("co", np.asarray(a["at"], np.float32).ravel())
    if what == "wires":
        me.edges.add(len(a["edges"]))
        me.edges.foreach_set("vertices", np.asarray(a["edges"], np.int32).ravel())
        R._attr(me, "fr_rb_r", "FLOAT").data.foreach_set("value", np.asarray(a["r"], np.float32))
        R._attr(me, "fr_rb_mat", "INT").data.foreach_set("value", np.asarray(a["mat"], np.int32))
    else:
        R._attr(me, "fr_rb_turn", "QUATERNION").data.foreach_set("value", np.asarray(a["quat"], np.float32).ravel())
        R._attr(me, "fr_rb_size", "FLOAT_VECTOR").data.foreach_set("vector", np.asarray(a["size"], np.float32).ravel())
        if what == "lamps":
            R._attr(me, BL.COLOUR, "FLOAT_COLOR").data.foreach_set("color", np.asarray(a["colour"], np.float32).ravel())
            for i, n in enumerate(("fr_rb_from", "fr_rb_to")):
                R._attr(me, n, "FLOAT").data.foreach_set("value", np.asarray(a["when"][:, i], np.float32))
            me.update()
            return
        R._attr(me, "fr_rb_kind", "INT").data.foreach_set("value", a["kind"])
        R._attr(me, BL.COLOUR, "FLOAT_COLOR").data.foreach_set("color", np.asarray(a["colour"], np.float32).ravel())
        for n, k in ((RL.TONE, "tone"), ("fr_rb_fine", "fine"), ("fr_rb_near", "near"), ("fr_rb_gone", "gone")):
            R._attr(me, n, "FLOAT").data.foreach_set("value", np.asarray(a[k], np.float32))
        R._attr(me, BL.RUN, "FLOAT_VECTOR").data.foreach_set("vector", np.pad(np.asarray(a["run"], np.float32), ((0, 0), (0, 1))).ravel())
        R._attr(me, "fr_rb_small", "BOOLEAN").data.foreach_set("value", a["small"])
    me.update()


def _ground(scene):
    t = MT.current(scene)
    if t is None:
        return None

    return lambda X, Y: np.asarray(t.height(np.asarray(X, float), np.asarray(Y, float)), float)


def _whole_key(scene) -> str:
    t = MT.current(scene)
    at = _around(scene, t) if t is not None else ""
    o = overhead(scene)
    raw = json.dumps([R.text(scene), _saved(scene), RW.VERSION, BS.VERSION, SS.VERSION, SP.VERSION, at, SB.ground_key(scene), o.works.rests if o else {}])
    return hashlib.blake2b(raw.encode(), digest_size=12).hexdigest()


def _around(scene, t) -> str:
    """The ground's heights under the posts, in centimetres: when a hill moves they are set again."""
    o, s = _worked(scene)
    P = [(f.p + f.n * b)[:2] for f in o.frames for b in f.posts] if o is not None else []
    if s is not None:
        P += [q.at[:2] for q in s.things]
        for r in s.strips:
            P += [*r.at(r.m[::4], r.hi[::4])[0][:, :2]]
    if not P:
        return ""
    P = np.array(P)
    z = np.round(np.nan_to_num(np.asarray(t.height(P[:, 0], P[:, 1]), float)), 2)
    return hashlib.blake2b(z.tobytes(), digest_size=8).hexdigest()


def update(scene, new: bool = True, force: bool = False) -> int:
    """Drawn again where it changed; how many objects were written. ``new``: objects are made and taken away – only a user's
    change does that."""
    coll = collection(scene)
    if coll is None:
        return 0
    have = _objects(coll)
    if new:
        SB.level_ground(scene)
    o, s = _worked(scene)
    key = _whole_key(scene) if o is not None or s is not None else "none"
    if not force and coll.get(KEY) == key and all(len(ob.data.vertices) for ob in have.values()):
        return 0
    t0 = time.perf_counter()
    ground = _ground(scene)
    cells = _cells(o, ground, s) if o is not None or s is not None else {}
    TIMES["build"] = time.perf_counter() - t0
    wide = MS.picture_width(scene)
    age = R.AGES[o.wire.age if o is not None else SB.AGE_ALONE]
    shapes = {lv: _shape_coll(lv, new) for lv in BS.LEVELS} if cells else {}
    keep, n, whole = set(), 0, True
    for (what, x, y), a in cells.items():
        tag = f"{what}|{x}|{y}"
        keep.add(tag)
        ob = have.get(tag)
        if ob is None:
            if not new:
                whole = False
                continue
            ob = bpy.data.objects.new(f"FR line {what} {x} {y}", bpy.data.meshes.new(COLL))
            ob[TAG] = tag
            ob.hide_select = True
            ob.location = (x * CELL, y * CELL, 0.0)
            coll.objects.link(ob)
            group = places_group() if what == "parts" else wires_group() if what == "wires" else lamps_group()
            m = ob.modifiers.new(group.name, "NODES")
            m.node_group = group
            m.show_in_editmode = False
        d = R._digest(a)
        if ob.get(KEY) != d or not len(ob.data.vertices):
            _fill(ob.data, what, a)
            ob[KEY] = d
            n += 1
        if ob.get(RL.AGE) != age:
            ob[RL.AGE] = age
        m = ob.modifiers[0]
        if what == "lamps":
            if new:
                MS.set_input(m, "Lamp", sorted(shapes["close"].objects, key=lambda q: q.name)[WP.KIND["lamp_disc"]])
            continue
        far = float(np.sqrt((np.asarray(a["at"])[:, :2] ** 2).sum(1).max())) + REACH + 10.0
        for name, v in (("At", (x * CELL, y * CELL, 0.0)), ("Picture", wide), ("Radius", far)):
            R._set(m, name, v)
        if what == "parts" and new:
            for name, lv in (("Fine", "fine"), ("Close", "close"), ("Far", "far")):
                MS.set_input(m, name, shapes[lv])
    if s is not None:
        got, there = SB.draw(scene, coll, s, ground, have, keep, new, age)
        n, whole = n + got, whole and there
    if new:
        gone = [ob for tag, ob in have.items() if tag not in keep]
        if gone:
            MT._remove_objects(gone)
        _drop_shapes()
    names = list(BS.PARTS)
    _fill_shapes({names[k] for (what, *_), a in cells.items() if what == "parts" for k in np.unique(a["kind"])} | {"lamp_disc" for k in cells if k[0] == "lamps"})
    if whole and (new or len(have) == len(keep)):
        coll[KEY] = key
    TIMES["update"] = time.perf_counter() - t0
    return n


def _drop_shapes() -> None:
    if any(k.startswith(("parts", "lamps")) for c in bpy.data.collections if c.get(COLL_TAG) for k in _objects(c)):
        return
    for c in [c for c in bpy.data.collections if c.get(SHAPES) and c.library is None]:
        obs = list(c.objects)
        bpy.data.collections.remove(c)
        MT._remove_objects(obs)


# ---------------------------------------------------------------------------------------------------- the page's calls

def put(scene, wire: RW.Wire = RW.Wire()) -> RW.Overhead | None:
    """The scene's tracks get an overhead line (or a third rail) with these choices. Returns it worked out."""
    coll = _make_coll(scene)
    d = _saved(scene)
    d["wire"] = RW.to_dict(wire)
    coll[CHOICES] = json.dumps(d, sort_keys=True)
    update(scene)
    return overhead(scene)


def change(scene, **settings) -> RW.Overhead | None:
    """Some choices changed (``rail_wire.Wire``'s fields)."""
    from dataclasses import replace
    return put(scene, replace(choices(scene) or RW.Wire(), **settings))


def set_kind(scene, track: str, kind: str) -> RW.Overhead | None:
    """One track's own kind ("" = as the others, "none" = no wire)."""
    v = choices(scene) or RW.Wire()
    rows = tuple((t, k) for t, k in v.tracks if t != track) + (((track, kind),) if kind else ())
    return change(scene, tracks=tuple(sorted(rows)))


def frame_near(scene, x: float, y: float, within: float = 4.0) -> int | None:
    """The number of the post (``overhead(scene).frames``) nearest to a place, for a click."""
    o = overhead(scene)
    best = min(((math.hypot(*((f.p + f.n * b)[:2] - (x, y))), i) for i, f in enumerate(o.frames) for b in f.posts), default=None) if o else None
    return best[1] if best is not None and best[0] <= within else None


def _named(o, i):
    f = o.frames[i]
    return f.track, f.auto


def move_post(scene, i: int, to: float) -> RW.Overhead | None:
    """Post ``i`` (and the gate it is part of) to the metre ``to`` of its track."""
    o = overhead(scene)
    t, m = _named(o, i)
    v = o.wire
    if any(a == t and abs(b - m) < 0.05 for a, b in v.own):
        return change(scene, own=tuple(r for r in v.own if not (r[0] == t and abs(r[1] - m) < 0.05)) + ((t, float(to)),))
    return change(scene, moved=tuple(r for r in v.moved if not (r[0] == t and abs(r[1] - m) < 0.05)) + ((t, m, float(to)),))


def remove_post(scene, i: int) -> RW.Overhead | None:
    o = overhead(scene)
    t, m = _named(o, i)
    v = o.wire
    if any(a == t and abs(b - m) < 0.05 for a, b in v.own):
        return change(scene, own=tuple(r for r in v.own if not (r[0] == t and abs(r[1] - m) < 0.05)))
    return change(scene, gone=(*v.gone, (t, m)), moved=tuple(r for r in v.moved if not (r[0] == t and abs(r[1] - m) < 0.05)))


def add_post(scene, track: str, m: float) -> RW.Overhead | None:
    v = choices(scene) or RW.Wire()
    return change(scene, own=(*v.own, (track, float(m))))


def remove(scene) -> None:
    """Everything beside and above the tracks away."""
    coll = collection(scene)
    if coll is not None:
        if coll.users > 1:
            for parent in (MT.collection(scene), scene.collection):
                if parent is not None and coll.name in parent.children:
                    parent.children.unlink(coll)
                    break
        else:
            MT._remove_objects(list(coll.objects))
            for key in list(coll.keys()):
                del coll[key]
            coll[COLL_TAG] = 0
        _drop_shapes()


# ---------------------------------------------------------------------------------------------------- tracks change, renders, saving, undo

def follow(scene, new: bool) -> None:
    """``rails.FOLLOW``: the tracks were drawn again, or went with their terrain."""
    if new:
        gone = [c for c in bpy.data.collections if c.get(COLL_TAG) and c.users == 0]
        for c in gone:
            MT._remove_objects(list(c.objects))
            bpy.data.collections.remove(c)
        if gone:
            _drop_shapes()
    if collection(scene) is not None:
        if new:
            _make_coll(scene)
        update(scene, new=new)


def ready(scene) -> None:
    """``rails.READY``: just before a picture."""
    coll = collection(scene)
    if coll is None or not coll.objects:
        return
    update(scene, new=False)
    wide = MS.picture_width(scene)
    for ob in _objects(coll).values():
        if ob.modifiers and not str(ob[TAG]).startswith("lamps"):
            R._set(ob.modifiers[0], "Picture", wide)
    R._weather(scene, BL.KEY)


def web_left_out(scene) -> list:
    """The web 3D page has no overhead line yet (said under Export…)."""
    coll = collection(scene)
    return ["the railway's overhead line"] if coll is not None and any(ob.visible_get() for ob in _objects(coll).values()) else []


WEB_LEFT = web_left_out


@persistent
def save_pre(*_args) -> None:
    """Everything made is emptied: a project keeps the choices."""
    found = [c for c in bpy.data.collections if c.get(COLL_TAG) and c.library is None]
    if not found or MT._blocked():
        return
    obs = [ob for c in found for ob in _objects(c).values()]
    obs += [ob for c in bpy.data.collections if c.get(SHAPES) and c.library is None for ob in c.objects]
    for ob in obs:
        if len(ob.data.vertices):
            ob.data.clear_geometry()


@persistent
def save_post(*_args) -> None:
    for sc in bpy.data.scenes:
        c = collection(sc)
        if c is not None and c.objects:
            try:
                update(sc, new=False)
            except Exception as exc:  # noqa: BLE001 – a project always opens
                print(f"Fresing Render: the overhead line could not be drawn ({exc})")


@persistent
def load_post(*_args) -> None:
    _DONE.clear()
    save_post()


@persistent
def undo_post(*_args) -> None:
    _DONE.clear()
    save_post()


redo_post = undo_post
_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_post", load_post), ("undo_post", undo_post), ("redo_post", redo_post))


def register() -> None:
    for lst, fn in ((R.FOLLOW, follow), (R.READY, ready), *((getattr(bpy.app.handlers, n), f) for n, f in _HANDLERS)):
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    for lst, fn in ((R.FOLLOW, follow), (R.READY, ready), *((getattr(bpy.app.handlers, n), f) for n, f in _HANDLERS)):
        while fn in lst:
            lst.remove(fn)
    _DONE.clear()


KINDS = WT.KINDS
