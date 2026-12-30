"""Big woods in the 3D view and in renders (task 0819; the rules in ``core/scatter_cells.py``).

From ``scatter_cells.is_big`` (so many plants on so wide a site) on, by itself:

* **Renders** – the layers' own modifier "FR scatter" gets ``Big`` on: far plants thin out and get wider, woods go on to the
  end of the ground (not only 2 km), and what the camera does not see stays, thinned much more, for shadows and
  reflections.
* **The 3D view** – the layers draw nothing there (``Hide in view``); the **squares** do: one object per square of ground
  ("FR woods 3,4", tag ``TAG_SQ``) with the plants of every layer as points and the modifier "FR woods" that makes ONE mesh of
  them: near plants in their view shape, the others as crowns of eight triangles, far ones fewer and wider – by where the
  eye is (the inputs ``Eye`` and ``Focal`` of each square: which square was worked out for which eye).

**When the eye moves** (``tick``, a timer that runs only while there are squares): the squares that are drawn wrong for the
new eye are worked out again, the worst first, a few at a time (``BUDGET``) – every square is right in itself at any
moment, so a wood never shows holes or doubles. Turning the view costs nothing.

**Not saved.** Every datablock made here is Blender's "runtime data": a saved file does not have it (``save_pre`` marks them
again, an undo takes the mark off). They are in the undo steps like the layers' points. Made in a live update (after a
load, an undo) they are told to ``live_made``. "Full plants in the view" and "Cull in view" draw the 3D view as ever; a run
without a window (a queued render) has nothing drawn there – before Quick look draws, ``settle_camera`` makes the squares."""

from __future__ import annotations

import time
import zlib
from contextlib import nullcontext

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Vector

from ..core import scatter as S
from ..core import scatter_cells as C
from ..core.plant_shapes import MeshBuf
from . import live_made, maker_scatter as MS, maker_terrain as MT

COLL = "FR woods"                   # child of "FR plants": the squares
TAG_SQ = "fr_woods_square"          # on a square: "tx,ty" of the square
TAG_SIG = "fr_woods_points"         # on its mesh: what its points were written from
TAG_SHAPES = "fr_woods_shapes"      # on the two collections of shapes: what they were made from
GROUP = "FR woods"
GROUP_VERSION = 1
MOD = "FR woods"
THIN = "thin"                       # in a tile's points (``core/scatter``): (made for, begin and gone of each plant)
BUDGET = 0.025                      # s of work at a time while the eye moves
REST, BUSY = 0.20, 0.05             # s between two looks at the eye: nothing to do / squares waiting
EYE_WIDE = 1600.0                   # points: a wider view (a 4K screen) does not ask for more plants

FORCE: bool | None = None           # tests and measurements: True / False instead of ``is_big``
TIMES: dict = {}
_COST = {"s": 4e-7}                 # s per plant of a square worked out again, as measured
_AFTER = {"undo": False}             # the next squares are made by a live update (after a load, an undo), no button
_ASKED = {"view": False}            # a run without a window draws the 3D view all the same (Quick look)
_HOLD = {"until": 0.0}              # the squares are drawn for a camera: the timer leaves them alone so long
_Z = Vector((0.0, 0.0, 1.0))
_IDS: dict = {}                     # input name -> its identifier in the group "FR woods"


# ---------------------------------------------------------------------------------------------- is it a big wood


def big(scene) -> bool:
    """The scene's plants are drawn the big way (renders and, with a window, the 3D view)."""
    sc = MS.live(scene)
    if sc is None:
        return False
    if FORCE is not None:
        return bool(FORCE)
    t = MT.current(scene)
    x0, y0, x1, y1 = t.rect
    return C.is_big(sum(sc.count(ly.id) for ly in sc.layers), max(x1 - x0, y1 - y0))


def _in_view(scene) -> bool:
    """… and the 3D view shows squares: not when the user asked for the plants themselves."""
    v = MS.view_settings(scene)
    return not v["full_in_view"] and not v["cull_in_view"]


def _window() -> bool:
    """Is there a view to draw squares for? (A render in the background has none: the memory stays free – until Quick
    look draws there, ``settle_camera``.)"""
    return bool(FORCE or not bpy.app.background or _ASKED["view"])


def collection(scene):
    top = MS.collection(scene)
    return next((c for c in top.children if c.name.split(".")[0] == COLL), None) if top is not None else None


def squares(scene) -> dict:
    """{(tx, ty): object}"""
    col = collection(scene)
    if col is None:
        return {}
    return {tuple(int(v) for v in ob[TAG_SQ].split(",")): ob for ob in col.objects if isinstance(ob.get(TAG_SQ), str)}


# ---------------------------------------------------------------------------------------------- the shapes


def _new(kind: str, name: str, *args):
    idb = live_made.made(kind, getattr(bpy.data, kind).new(name, *args))
    idb.is_runtime_data = True
    return idb


def _shape_mesh(name: str, buf: MeshBuf):
    me = _new("meshes", name)
    MS._fill(me, buf, woods=True)
    return me


def _view_buf(plant: str, v: int, scale) -> MeshBuf:
    buf = MS._buf(plant, v, "VIEW")
    if scale is None:
        return buf
    V, loops, sizes, names, idx, _u = buf.arrays()                      # a picker prop: the kind's shape, the prop's size
    ext = np.maximum(V.max(0) - V.min(0), 1e-6)
    out, at = MeshBuf(), np.concatenate([[0], np.cumsum(sizes)])
    base = out.add(V * (np.asarray(scale, float) / ext), np.zeros((0, 3), int), names[0])
    for k, n in enumerate(names):
        for size in np.unique(sizes[idx == k]):
            f = np.nonzero((idx == k) & (sizes == size))[0]
            out.faces(loops[at[f][:, None] + np.arange(size)], n, base)
    return out


def _slots(sc: S.Scatter, scene) -> list:
    """[(layer, [(plant, shape, size of a prop or None)])] – every layer's shapes as its points number them."""
    out = []
    for ly in sc.layers:
        k = S.KINDS[ly.kind]
        if k.dense:
            continue
        src = MS.source_collection(scene, ly.id) if ly.source.startswith("lib:") else None
        mix = sc.mix_of(ly)
        size = tuple(float(v) for v in src.get("fr_size", (1.0, 1.0, 1.0))) if src is not None else None
        rows = mix.shapes if mix is not None else tuple((ly.kind, v) for v in range(k.variants))
        out.append((ly, [(p, v, size) for p, v in rows]))
    return out


_CROWNS: dict = {}                  # (plant, shape, size) -> (crown MeshBuf, radius m)


def _crown(plant: str, v: int, size) -> tuple:
    key = (plant, v, size)
    if key not in _CROWNS:
        _CROWNS[key] = C.crown(_view_buf(plant, v, size))
    return _CROWNS[key]


def _shapes(scene, slots) -> tuple:
    """The two collections the squares take their shapes from – (view shapes, crowns) – made when a layer shows others."""
    flat = [s for _ly, rows in slots for s in rows]
    out = []
    for what in ("near", "crown"):
        tag = f"{what}|" + ",".join(f"{p}:{v}:{z}" for p, v, z in flat)
        col = next((c for c in bpy.data.collections if c.get(TAG_SHAPES) == tag), None)
        if col is None:
            col = _new("collections", f"FR woods {what}")
            col[TAG_SHAPES] = tag
            made: dict = {}
            for n, key in enumerate(flat):
                if key not in made:
                    buf = _view_buf(*key) if what == "near" else _crown(*key)[0]
                    made[key] = _shape_mesh(f"FR woods {what} {key[0]} {key[1]}", buf)
                col.objects.link(_new("objects", f"FR woods {what} {n:03d}", made[key]))
        out.append(col)
    return tuple(out)


def _drop_shapes(keep=()) -> None:
    gone, meshes = [], set()
    for col in bpy.data.collections:
        if col.get(TAG_SHAPES) is not None and col not in keep:
            gone += [col, *col.objects]
            meshes |= {ob.data for ob in col.objects if ob.data is not None}
    if gone:
        bpy.data.batch_remove(gone + list(meshes))


# ---------------------------------------------------------------------------------------------- the node group


def node_group():
    """"FR woods": a square's points → one mesh for this eye (see the module's docstring)."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    if ng is None:
        ng = _new("node_groups", GROUP, "GeometryNodeTree")
    ng.nodes.clear()
    ng["fr_version"] = GROUP_VERSION
    _IDS.clear()
    for name, kind, default in (("Geometry", "NodeSocketGeometry", None), ("Near", "NodeSocketCollection", None),
                                ("Crowns", "NodeSocketCollection", None), ("Eye", "NodeSocketVector", (0.0, 0.0, 0.0)),
                                ("Focal", "NodeSocketFloat", 0.0)):
        MS._sock(ng, name, "INPUT", kind, default)
    MS._sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = MS._Tree(ng)
    G = T.n("NodeGroupInput").outputs
    out = T.n("NodeGroupOutput")
    pos = T.out(T.n("GeometryNodeInputPosition"))
    dist = T.out(T.n("ShaderNodeVectorMath", {0: pos, 1: G["Eye"]}, operation="DISTANCE"), "Value")
    focal = T.math("MAXIMUM", G["Focal"], 1e-3)
    yaw = T.attr("fr_yaw", "FLOAT")
    own = T.math("ADD", 1.0 - C.OWN, T.math("MULTIPLY", T.math("FRACT", T.math("MULTIPLY", yaw, 11.3)), 2.0 * C.OWN))
    points = T.math("DIVIDE", T.math("MULTIPLY", T.attr("fr_high", "FLOAT"), focal), T.math("MAXIMUM", dist, 0.01))
    near = T.math("GREATER_THAN", points, T.math("MULTIPLY", own, C.NEAR_POINTS))
    meant = T.math("DIVIDE", T.math("MULTIPLY", dist, C.FOCAL * C.VIEW_POINTS / C.LEAST_POINTS), focal)
    stays, wider, left = MS.thinner(T, meant)
    al = T.out(T.n("FunctionNodeAlignRotationToVector", {"Vector": T.attr("fr_up", "FLOAT_VECTOR")}, axis="Z"))
    spin = T.out(T.n("FunctionNodeAxisAngleToRotation", {"Axis": (0.0, 0.0, 1.0), "Angle": yaw}))
    rot = T.out(T.n("FunctionNodeRotateRotation", {"Rotation": al, "Rotate By": spin}, rotation_space="LOCAL"))
    size = T.attr("fr_size", "FLOAT_VECTOR")
    side = T.math("MULTIPLY", wider, left)
    broad = T.n("ShaderNodeVectorMath", {0: size, 1: T.out(T.n("ShaderNodeCombineXYZ", {"X": side, "Y": side, "Z": left}))},
                operation="MULTIPLY").outputs[0]
    var = T.attr("fr_var", "INT")
    join = T.n("GeometryNodeJoinGeometry")
    for coll, sel, sc in ((G["Near"], near, size),
                          (G["Crowns"], T.boolean("AND", T.boolean("NOT", near), stays), broad)):
        ci = T.n("GeometryNodeCollectionInfo", {"Collection": coll, "Separate Children": True, "Reset Children": True},
                 transform_space="ORIGINAL")
        iop = T.n("GeometryNodeInstanceOnPoints", {"Points": G["Geometry"], "Selection": sel, "Instance": ci.outputs[0],
                                                   "Pick Instance": True, "Instance Index": var, "Rotation": rot, "Scale": sc})
        T.L.new(iop.outputs[0], join.inputs[0])
    geo = T.out(join)
    for name in ("fr_size", "fr_up", "fr_var", "fr_high", "fr_begin", "fr_gone"):       # only what a colour reads goes along
        geo = T.out(T.n("GeometryNodeRemoveAttribute", {"Geometry": geo, "Name": name}))
    T.L.new(T.out(T.n("GeometryNodeRealizeInstances", {"Geometry": geo})), out.inputs[0])
    return ng


def _sock(mod, name):
    if name not in _IDS:
        _IDS[name] = MS._input_id(mod, name)
    return getattr(mod.properties.inputs, _IDS[name])


# ---------------------------------------------------------------------------------------------- writing the squares


def _write(me, p: dict) -> None:
    n = len(p["x"])
    if len(me.vertices) != n:
        me.clear_geometry()
        me.vertices.add(n)
    if n:
        s, w = p["scale"], p["scale"] * p["wide"]
        for name, kind, val, key in (("position", "FLOAT_VECTOR", np.stack([p["x"], p["y"], p["z"]], 1), "vector"),
                                     ("fr_yaw", "FLOAT", p["yaw"], "value"),
                                     ("fr_size", "FLOAT_VECTOR", np.stack([w, np.abs(w), s], 1), "vector"),
                                     ("fr_up", "FLOAT_VECTOR", np.stack([p["nx"], p["ny"], p["nz"]], 1), "vector"),
                                     ("fr_high", "FLOAT", p["high"], "value"), ("fr_begin", "FLOAT", p["begin"], "value"),
                                     ("fr_gone", "FLOAT", p["gone"], "value"), ("fr_var", "INT", p["var"], "value")):
            a = me.attributes.get(name) or me.attributes.new(name, kind, "POINT")
            a.data.foreach_set(key, np.ascontiguousarray(val, np.int32 if kind == "INT" else np.float32).ravel())
    me.update()


def _sig(parts) -> str:
    """What a square's points are written from, in short."""
    c = 0
    for p, first, *_rest, cell, seed in parts:
        c = zlib.crc32(repr((first, cell, seed)).encode(), c)
        for k in ("x", "y", "z", "scale", "var"):
            c = zlib.crc32(np.ascontiguousarray(p[k]).view(np.uint8), c)
    return f"{c:08x}"


def _limits(p: dict) -> tuple:
    """(near_to, thin_from) of ``scatter_cells.due`` for these plants."""
    return (float(p["high"].max()) / (C.NEAR_POINTS * (1.0 - C.OWN)),
            float(p["begin"].min()) / (C.FOCAL * C.VIEW_POINTS / C.LEAST_POINTS))


_BOX: dict = {}                     # square object's name -> (signature, 6 corner numbers, near_to, thin_from, plants,
#                                     what they were written from)


def _untouched(ob, parts) -> bool:
    """Are these the very points the square was written from? (``core/scatter`` gives a tile new ones when it changes)"""
    row = _BOX.get(ob.name)
    return row is not None and len(row[5]) == len(parts) and all(
        a[0] is b[0] and a[1:2] == b[1:2] and a[4:] == b[4:] for a, b in zip(row[5], parts))


def _remember(ob, sig: str, p: dict, parts) -> None:
    lo = [float(p[k].min()) for k in "xyz"]
    hi = [float(p[k].max()) for k in "xyz"]
    _BOX[ob.name] = (sig, (*lo, *hi), *_limits(p), len(p["x"]), parts)


def _layers_off(scene) -> set:
    """Layers the user does not want in the 3D view (their modifier's viewport switch)."""
    return {lid for lid, ob in MS.layer_objects(scene).items()
            if ob.modifiers.get(MS.MOD) is not None and not ob.modifiers[MS.MOD].show_viewport}


def _sync_squares(scene, sc: S.Scatter) -> int:
    t = MT.current(scene)
    slots = _slots(sc, scene)
    near, crowns = _shapes(scene, slots)
    ng = node_group()
    off = _layers_off(scene)
    grid = C.Grid.of(t)
    per: dict = {}
    first = 0
    for ly, rows in slots:
        k = S.KINDS[ly.kind]
        radius = np.array([_crown(*s)[1] for s in rows])
        if ly.id not in off:
            for tid, p in sc.tiles.get(ly.id, {}).items():
                per.setdefault(grid.of_tile(tid), []).append((p, first, radius, k.height, k.cell, ly.seed))
        first += len(rows)
    col = collection(scene)
    if col is None:
        col = _new("collections", COLL)
        MS.collection(scene).children.link(col)
    have = squares(scene)
    gone = [ob for key, ob in have.items() if key not in per]
    if gone:
        bpy.data.batch_remove([d for ob in gone for d in (ob, ob.data)])
    eye = view_eye(scene)
    done = 0
    for key, parts in per.items():
        ob = have.get(key)
        if ob is not None and _untouched(ob, parts):            # (a stroke changes a square or two of hundreds)
            sig = _BOX[ob.name][0]
        else:
            sig = _sig(parts)
        if ob is None:
            name = f"FR woods {key[0]},{key[1]}"
            ob = _new("objects", name, _new("meshes", name))
            ob[TAG_SQ], ob[MS.TAG] = f"{key[0]},{key[1]}", "view"
            ob.hide_select, ob.hide_render = True, True
            ob.modifiers.new(MOD, "NODES").node_group = ng
            col.objects.link(ob)
        mod = ob.modifiers[MOD]
        for name, v in (("Near", near), ("Crowns", crowns)):
            if _sock(mod, name).value != v:
                _sock(mod, name).value = v
                ob.update_tag(refresh={"DATA"})
        if ob.data.get(TAG_SIG) != sig or ob.name not in _BOX or _BOX[ob.name][0] != sig:
            p = C.join(parts)
            _remember(ob, sig, p, parts)
            if ob.data.get(TAG_SIG) != sig or len(ob.data.vertices) != len(p["x"]):
                _write(ob.data, p)
                ob.data[TAG_SIG] = sig
                done += 1
        if eye is not None and _sock(mod, "Focal").value <= 0.0:
            _set_eye(ob, mod, *eye)
    _drop_shapes((near, crowns))
    return done


def clear(scene) -> int:
    """Take the squares away."""
    col = collection(scene)
    if col is None:
        return 0
    obs = list(col.objects)
    bpy.data.batch_remove([d for ob in obs for d in (ob, ob.data) if d is not None] + [col])
    if not any(collection(s) for s in bpy.data.scenes):
        _drop_shapes()
    return len(obs)


def _radius(scene, sc: S.Scatter, ly: S.Layer):
    """The crowns' radius (m) of each of a layer's shapes."""
    return np.array([_crown(*s)[1] for s in next(rows for at, rows in _slots(sc, scene) if at.id == ly.id)])


def _thin(radius, ly: S.Layer, p: dict) -> tuple:
    return C.distances(2.0 * radius[p["var"]] * np.abs(p["wide"] * p["scale"]),
                       C.rank(p["x"], p["y"], S.KINDS[ly.kind].cell, ly.seed))


def thin(scene, sc: S.Scatter, ly: S.Layer, p: dict) -> tuple:
    """(begin, gone) of a layer's plants (what "FR scatter" thins them out by)."""
    return _thin(_radius(scene, sc, ly), ly, p)


def thin_all(scene, sc: S.Scatter, ly: S.Layer, tiles) -> tuple:
    """The same for all of a layer's tiles. Kept with a tile's points (``THIN``): a stroke changes a tile or two."""
    radius = _radius(scene, sc, ly)
    key = (radius.tobytes(), ly.kind, ly.seed)
    for p in tiles:
        if p.get(THIN, (None,))[0] != key:
            p[THIN] = (key, np.array(_thin(radius, ly, p), np.float32))
    return tuple(np.concatenate([p[THIN][1] for p in tiles], 1)) if tiles else (np.zeros(0), np.zeros(0))


def _switch(scene, on: bool, hidden: bool) -> None:
    for lid, ob in MS.layer_objects(scene).items():
        mod = ob.modifiers.get(MS.MOD)
        if mod is None:
            continue
        if on:
            MS.node_group()                                     # (a project from before 0819: the group with its new inputs)
            if not MS.get_input(mod, "Big", False) or "fr_gone" not in ob.data.attributes:
                MS.write(scene, lid)
        MS.set_input(mod, "Big", on)
        MS.set_input(mod, "Hide in view", hidden)


def sync(scene) -> bool:
    """The squares (and the layers' switches) as the plants are now; True when the site is a big one. Writes only what
    changed; does nothing on a small site."""
    if MS.collection(scene) is None:
        return False
    t0 = time.perf_counter()
    on = big(scene)
    view = on and _in_view(scene)
    live, _AFTER["undo"] = _AFTER["undo"], False
    _switch(scene, on, view)
    if view and _window():
        with live_made.updating() if live else nullcontext():
            TIMES["squares_written"] = _sync_squares(scene, MS.live(scene))
        _watch()
    else:
        clear(scene)
    TIMES["sync"] = time.perf_counter() - t0
    return on


# ---------------------------------------------------------------------------------------------- the eye


def view_eye(scene):
    """(eye, focal length in points) of the largest 3D view that shows the scene, or None."""
    best = None
    for win in bpy.context.window_manager.windows:
        if win.scene != scene:
            continue
        for a in win.screen.areas:
            if a.type != "VIEW_3D":
                continue
            r = next((r for r in a.regions if r.type == "WINDOW"), None)
            if r is not None and r.width > 1 and (best is None or r.width * r.height > best[0]):
                best = (r.width * r.height, a.spaces.active.region_3d, r.width)
    if best is None or best[1] is None:
        return None
    rv, wide = best[1], min(best[2], EYE_WIDE)
    m00 = float(rv.window_matrix[0][0])
    if rv.view_perspective == "ORTHO":                          # as far away as makes the same size in the picture
        focal = C.FOCAL
        back = rv.view_rotation @ _Z
        return tuple(rv.view_location + back * (2.0 * focal / max(m00 * wide, 1e-6))), focal
    return tuple(rv.view_matrix.inverted().translation), max(m00 * wide / 2.0, 1.0)


def _set_eye(ob, mod, eye, focal) -> None:
    _sock(mod, "Eye").value = eye
    _sock(mod, "Focal").value = focal
    ob.update_tag(refresh={"DATA"})


def _due(scene, eye, focal) -> list:
    """[(how wrong, object, plants)] of the squares to work out again for this eye, the worst first."""
    obs = [ob for ob in squares(scene).values() if ob.name in _BOX and ob.modifiers.get(MOD) is not None]
    if not obs:
        return []
    mods = [ob.modifiers[MOD] for ob in obs]
    was = [tuple(_sock(m, "Eye").value) for m in mods]
    foc = [_sock(m, "Focal").value for m in mods]
    rows = [_BOX[ob.name] for ob in obs]
    w = C.due([r[1] for r in rows], eye, focal, was, foc, np.array([r[2] for r in rows]), np.array([r[3] for r in rows]))
    return sorted(((float(v), ob, r[4]) for v, ob, r in zip(w, obs, rows) if v > C.MOVED), key=lambda e: -e[0])


def settle(scene, eye=None, focal: float | None = None) -> int:
    """Every square right for this eye (None: the 3D view's) at once – before a picture; returns how many changed."""
    if eye is None:
        got = view_eye(scene)
        if got is None:
            return 0
        eye, focal = got
    rows = _due(scene, eye, focal)
    for _w, ob, _n in rows:
        _set_eye(ob, ob.modifiers[MOD], eye, focal)
    return len(rows)


def settle_camera(scene, width: float, dg=None) -> int:
    """``settle`` for the scene's camera in a picture ``width`` points wide (Quick look, right before it draws)."""
    cam = scene.camera
    if cam is None or cam.type != "CAMERA" or MS.collection(scene) is None:
        return 0
    if collection(scene) is None:
        if _window() or not (big(scene) and _in_view(scene)):
            return 0
        _ASKED["view"] = True
        sync(scene)
    dg = dg or bpy.context.evaluated_depsgraph_get()
    cam = cam.evaluated_get(dg)
    m = cam.calc_matrix_camera(dg, x=max(int(width), 1), y=max(int(width), 1))
    _HOLD["until"] = time.monotonic() + 3.0
    return settle(scene, tuple(cam.matrix_world.translation), max(float(m[0][0]) * min(width, EYE_WIDE) / 2.0, 1.0))


def follow(scene) -> bool:
    """A few squares for the eye as it is now (``BUDGET`` of work); True when more wait."""
    got = view_eye(scene)
    if got is None:
        return False
    rows = _due(scene, *got)
    if not rows:
        return False
    plants, k = 0, 0
    while k < len(rows) and (k == 0 or (plants + rows[k][2]) * _COST["s"] < BUDGET):
        plants += rows[k][2]
        _set_eye(rows[k][1], rows[k][1].modifiers[MOD], *got)
        k += 1
    t0 = time.perf_counter()
    bpy.context.view_layer.update()
    _COST["s"] = min(max(0.7 * _COST["s"] + 0.3 * (time.perf_counter() - t0) / max(plants, 1), 5e-8), 2e-6)
    return k < len(rows)


def tick():
    """The timer: ends by itself when no scene has squares."""
    if live_made.undoing() or time.monotonic() < _HOLD["until"]:
        return REST
    more = any_left = False
    for scene in {win.scene for win in bpy.context.window_manager.windows}:
        if collection(scene) is None:
            continue
        any_left = True
        try:
            more |= follow(scene)
        except (ReferenceError, AttributeError, RuntimeError) as e:     # (a project being read: next time)
            print(f"Fresing Render: the woods follow a moment later ({e})")
    return (BUSY if more else REST) if any_left else None


def _watch() -> None:
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=REST, persistent=True)


# ---------------------------------------------------------------------------------------------- saving, undo


def _ours() -> list:
    out = [ng for ng in (bpy.data.node_groups.get(GROUP),) if ng is not None]
    out += [m for m in bpy.data.materials if m.name.startswith(MS.WOODS_MAT)]
    for col in bpy.data.collections:
        if col.get(TAG_SHAPES) is not None or (col.name.split(".")[0] == COLL and any(TAG_SQ in ob for ob in col.objects)):
            out.append(col)
            out += [d for ob in col.objects for d in (ob, ob.data) if d is not None]
    return out


@persistent
def save_pre(*_args) -> None:
    for idb in _ours():
        if idb.library is None and not idb.is_runtime_data:     # (an undo step does not keep the mark)
            idb.is_runtime_data = True


def _again(scene) -> None:
    _AFTER["undo"] = True
    if MS.collection(scene) is not None and MS.live(scene) is not None:
        sync(scene)
        settle(scene)                   # (Blender works every square out again now anyway: at once for the eye as it is)


@persistent
def load_pre(*_args) -> None:
    _AFTER["undo"] = True


@persistent
def load_post(*_args) -> None:
    _BOX.clear()
    _IDS.clear()
    _ASKED["view"] = False
    left = [d for d in _ours() if d.library is None]            # (a project read back from Blender's own autosave has them)
    if left:
        bpy.data.batch_remove(left)
    for scene in bpy.data.scenes:
        _again(scene)


@persistent
def undo_post(*_args) -> None:
    _IDS.clear()
    _AFTER["undo"] = True
    if any(collection(s) for s in bpy.data.scenes):
        _watch()


_HANDLERS = (("save_pre", save_pre), ("load_pre", load_pre), ("load_post", load_post), ("undo_post", undo_post), ("redo_post", undo_post))


def register():
    """After ``maker_scatter.register``: the plants are worked out before their squares."""
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    live_made.draw_again_after_undo(_again)


def unregister():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
