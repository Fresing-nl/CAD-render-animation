"""Modular transporters that drive, steer, lift and level (task 0889c). How to use it from another lane: ``tasks/0889/DRIVE-API.md``.

**One transporter** = a vehicle of ``vehicles.py`` (kind "spmt", its text of choices on its top object) in three objects: the top (an empty: where it
drives), the **bed** (goes up and down and leans) and the **wheels** – one object for all pairs. Its Geometry Nodes stand every pair's shapes on
their hinges from a hidden table (``TABLE``: a row per picture and pair: turned, arm, lean, rolled, cylinder), so a hundred lines cost one object and
nothing runs in Python while it plays.

**Its numbers** come from ``core/heavy_ride.ride``: once for how it stands now (``stand``), at Build for every picture (``bake``), after the steps have
said where it drives (the Drive steps) and what the bed does (the Bed steps, ``steps/bed.py``) and before any key is written.

**A load** it was told of rides along from the moment the bed touches it until it is set down (``_carry``): keys on the load itself. Two
transporters under one load: the second one keeps its distance behind the first on the same way, the load lies on both.

The choices are ``scene.fresing.transporters`` (``transporter_settings.py``); the tables, the keys and what was found out are worked out again.
"""
from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import heavy_bed as B
from ..core import heavy_drive as H
from ..core import heavy_ride as R
from ..core import vehicles as core
from ..core.vehicles import assembly, spec as SP, spmt, spmt_frame as F
from . import build, drive as DR, lamps, vehicle_pieces as pieces, vehicles as V

KIND = H.KIND
WHEELS = "wheels"                   # the wheels' object: vehicles.PART
TABLE = "fr_transporter_table"      # on the hidden table: whose it is
HOME = "fr_transporter_home"        # on an object a built animation moves for a transporter: where it stood
GROUP = pieces.GROUP + " on wheels"
VERSION = 1
SPEED = 0.7                         # m/s of a new drive: a walk behind it
LIFT = 0.025                        # m/s the bed goes up and down with a load
NODES = ("", "arm", "axle", "wheel_l", "wheel_r", "barrel", "rod")
SAID: dict = {}                     # name -> what the last look or Build found
STATS: dict = {}
_MACHINES: dict = {}                # the text of choices -> (Layout, Machine)
_ENDS: dict = {}                    # (choices, a drive, how the wheels stood) -> how they stand after it
_BEDS: dict = {}                    # name -> the Bed steps of the running Build


# --------------------------------------------------------------------------------------------------- the machine

def machine(root) -> tuple:
    """(``spmt_frame.Layout``, ``heavy_ride.Machine``) of a transporter's top object."""
    text = root.get(V.TEXT, "")
    got = _MACHINES.get(text)
    if got is None:
        sp = V.spec(root)
        lay = SP.design_of(sp).frame.layout(sp)
        if len(_MACHINES) > 20:
            _MACHINES.clear()
        got = _MACHINES[text] = (lay, R.Machine.of(lay, _pivots(sp, lay)))
    return got


def _pivots(sp, lay) -> dict:
    """The cylinder's eyes and the arm's hinge from a turntable's middle on the bed's top, read from the shapes."""
    key = "pivots " + SP.shape_key(sp)
    got = _MACHINES.get(key)
    if got is None:
        d = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *SP.design_of(sp).frame.limits, V._folder(), True).meta["doors"]
        q = lay.lines[0]
        got = _MACHINES[key] = {k: (d[f"{q.node}.{n}"]["pivot"][0] - q.x, d[f"{q.node}.{n}"]["pivot"][2] - lay.height) for k, n in (("up", "barrel"), ("lo", "rod"), ("hinge", "arm"))}
    return got


def is_transporter(ob) -> bool:
    """Is it a modular transporter (moving or not)?"""
    return ob is not None and V.TEXT in ob and '"spmt"' in ob[V.TEXT]


# --------------------------------------------------------------------------------------------------- its objects

def node_group(moves: bool):
    """The pairs' shapes on their hinges. ``moves``: the table has a row for every picture (else its one row counts)."""
    name = GROUP + (" (film)" if moves else "")
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.library is None and ng.get("fr_version") == VERSION:
        return ng
    if ng is None or ng.library is not None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Shapes", in_out="INPUT", socket_type="NodeSocketCollection")
        ng.interface.new_socket("Table", in_out="INPUT", socket_type="NodeSocketObject")
        for n in ("Pairs", "Frames"):
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketInt").default_value = 1
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links

    def n(kind, ins=None, **kw):
        nd = N.new(kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        for k, v in (ins or {}).items():
            if hasattr(v, "node"):
                L.new(v, nd.inputs[k])
            else:
                nd.inputs[k].default_value = v
        return nd

    def m(op, a, b=0.0):
        return n("ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]

    def named(name_, kind):
        return n("GeometryNodeInputNamedAttribute", {"Name": name_}, data_type=kind).outputs["Attribute"]
    gi = n("NodeGroupInput").outputs
    info = n("GeometryNodeObjectInfo", {"Object": gi["Table"]}, transform_space="ORIGINAL").outputs["Geometry"]
    pair = named("pair", "INT")

    def row(frame, name_):
        s = n("GeometryNodeSampleIndex", {"Geometry": info, "Index": m("ADD", m("MULTIPLY", frame, gi["Pairs"]), pair)}, data_type="FLOAT_VECTOR", domain="POINT")
        L.new(named(name_, "FLOAT_VECTOR"), next(i for i in s.inputs if i.name == "Value" and i.enabled))
        return next(o for o in s.outputs if o.enabled)
    if moves:
        f = m("SUBTRACT", n("GeometryNodeInputSceneTime").outputs["Frame"], 1.0)
        f = m("MINIMUM", m("MAXIMUM", f, 0.0), m("SUBTRACT", gi["Frames"], 1.0))
        low = m("FLOOR", f)
        up = m("MINIMUM", m("ADD", low, 1.0), m("SUBTRACT", gi["Frames"], 1.0))
        t = m("SUBTRACT", f, low)

        def told(name_):                                             # (between two pictures too: a blurred wheel)
            return n("ShaderNodeVectorMath", {0: n("ShaderNodeVectorMath", {0: n("ShaderNodeVectorMath", {0: row(up, name_), 1: row(low, name_)}, operation="SUBTRACT").outputs[0], "Scale": t},
                                                       operation="SCALE").outputs[0], 1: row(low, name_)}, operation="ADD").outputs[0]
    else:
        def told(name_):
            return row(0.0, name_)

    def split(v):
        return n("ShaderNodeSeparateXYZ", {0: v}).outputs
    turn, arm, lean = split(told("a"))
    left, right, barrel = split(told("b"))
    wa, wb = split(named("wa", "FLOAT_VECTOR")), split(named("wb", "FLOAT_VECTOR"))

    def step(o, x=0.0, y=0.0, z=0.0):
        r = n("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}).outputs[0]
        return n("FunctionNodeCombineTransform", {"Translation": named(o, "FLOAT_VECTOR"), "Rotation": n("FunctionNodeEulerToRotation", {0: r}).outputs[0]}).outputs[0]

    def then(a, b):
        return n("FunctionNodeMatrixMultiply", {0: a, 1: b}).outputs[0]
    M = step("o1", z=turn)
    M = then(M, step("o2", y=m("ADD", m("MULTIPLY", arm, wa[0]), m("MULTIPLY", barrel, wa[1]))))
    M = then(M, step("o3", x=m("MULTIPLY", lean, wa[2]), y=m("MULTIPLY", m("SUBTRACT", barrel, arm), wb[0])))
    M = then(M, step("o4", y=m("ADD", m("MULTIPLY", left, wb[1]), m("MULTIPLY", right, wb[2]))))
    sep = n("FunctionNodeSeparateTransform", {0: M}).outputs
    pts = n("GeometryNodeSetPosition", {"Geometry": gi["Geometry"], "Position": sep["Translation"]}).outputs[0]
    ci = n("GeometryNodeCollectionInfo", {"Collection": gi["Shapes"], "Separate Children": True, "Reset Children": True})
    on = n("GeometryNodeInstanceOnPoints", {"Points": pts, "Instance": ci.outputs[0], "Pick Instance": True, "Instance Index": named("idx", "INT"), "Rotation": sep["Rotation"],
                                            "Scale": named("turn", "FLOAT_VECTOR")})
    n("NodeGroupOutput", {0: on.outputs[0]})
    for i, nd in enumerate(N):
        nd.location = (190 * (i % 12), -200 * (i // 12))
    ng["fr_version"] = VERSION
    return ng


def _input(mod, name):
    it = next(i for i in mod.node_group.interface.items_tree if i.name == name and getattr(i, "in_out", "") == "INPUT")
    return getattr(mod.properties.inputs, it.identifier)


def _plain(name, lay, part):
    """What the object carries itself, roughly what it shows (for a click, the frame round it, the clash check, what stands on it): slabs
    for the beds and packs, a drum for every wheel pair."""
    verts, faces = [], []
    t, high = lay.t, lay.height

    def ring(p, n):
        """Two rings of ``n`` points as a closed body."""
        k = len(verts)
        verts.extend(p)
        faces.extend((k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i) for i in range(n))
        faces.extend((tuple(range(k, k + n))[::-1], tuple(range(k + n, k + 2 * n))))
    if part == "body":
        rows = [(y, t.width / 2) for y in lay.ys] + ([(lay.half_y, lay.half_wide / 2)] if lay.has_half else [])
        slabs = [(lay.x0, lay.x1, y, w, high - .38, high) for y, w in rows]
        for where, x, k in lay.packs:
            x1 = x if where != "front" else x + lay.pack_long + .1
            top = high + F.ON_BED + F.PACK_HIGH if where == "bed" else high - .12
            slabs.append((x1 - lay.pack_long, x1, lay.ys[k], t.width / 2 - .05, top - F.PACK_HIGH, top))
        for x0, x1, y, w, z0, z1 in slabs:
            ring([(x, y + s, z) for x in (x0, x1) for s, z in ((-w, z0), (w, z0), (w, z1), (-w, z1))], 4)
    else:
        for q in lay.lines:
            a = np.arange(10) * math.pi / 5
            ring([(q.x + t.r * math.cos(u), q.y + s * t.over / 2, t.r + t.r * math.sin(u)) for s in (1, -1) for u in a], 10)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    return me


def _make_parts(scene, root) -> tuple:
    """The bed, the wheels and the table of ``root`` from its choices. Returns (bed, wheels)."""
    sp = V.spec(root)
    lay, _m = machine(root)
    w = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *SP.design_of(sp).frame.limits, V._folder(), True)
    key, col = SP.shape_key(sp) + " on wheels", V._collection(scene)
    have = {(o[pieces.PIECE], o[V.PART + "_level"]): o for o in bpy.data.objects if pieces.PIECE in o and o.library is None}
    meta, uid = json.dumps(w.meta), f"{root.name} {root.session_uid}"
    pair = {q.node: i for i, q in enumerate(lay.lines)}
    lib = {}
    for level in ("near", "light"):
        got, rows = {"body": [], WHEELS: []}, []
        for node, rr in w.rows.items():
            for r in rr:
                s = w.shapes[r.shape]
                tag = f"{level}:{r.part}" if r.part else level
                if tag not in s.data:
                    continue
                one = (pieces.letters(r.shape, True, r.part), r, pieces._piece(have, s, r.part, level, tag, True))
                got["body" if node == "body" else WHEELS].append(one)
                if node != "body":
                    rows.append(node)
        for part, title in (("body", "bed"), (WHEELS, "wheels")):
            name = f"{level}:{part}"
            ob = lib[name] = pieces._combination(f"FR transporter {title} {level}", got[part])
            if part == "body" and w.lamps["body"]:
                lamps._store(ob.data, w.lamps["body"])
            mine = key if part == "body" else f"{key} {uid}"
            ob[V.SHAPE] = ob.data[V.SHAPE] = mine
            ob[V.PART + "_level"], ob["fr_vehicle_meta"] = name, meta
        _hinges(lib[f"{level}:{WHEELS}"].data, rows, pair, w.meta["doors"])
    old = {o[V.PART + "_level"]: o for o in bpy.data.objects if o.get(V.SHAPE) == key and o.library is None and o not in lib.values()}
    for level in ("near:body", "light:body"):                          # an equal one stands here already: its bed is this one's too
        if level in old:
            o = lib.pop(level)
            me = o.data
            bpy.data.objects.remove(o)
            bpy.data.meshes.remove(me)
            lib[level] = old[level]
    table = bpy.data.objects.new(f"FR transporter table {root.name}", bpy.data.meshes.new(f"FR transporter table {root.name}"))
    table[TABLE] = uid
    out = []
    for part, title in (("body", "bed"), (WHEELS, "wheels")):
        near, light = lib[f"near:{part}"], lib[f"light:{part}"]
        me = _plain(f"{root.name} {title}", lay, part)
        me[V.SHAPE] = near[V.SHAPE]
        if part == "body" and w.lamps["body"]:
            lamps._store(me, w.lamps["body"])
        ob = bpy.data.objects.new(f"{root.name} {title}", me)
        ob[V.PART], ob[build.PROP_KIND], ob[build.PROP_UID] = part, "part", f"vehicle {root.name} {title}"
        col.objects.link(ob)
        V._show(ob, near, light, light)
        ob.parent = root if part == "body" else out[0]
        out.append(ob)
    for level in ("near", "light"):
        ob = lib[f"{level}:{WHEELS}"]
        shapes = V._slot(ob.modifiers[0], "Shapes").value
        ob.modifiers.clear()
        mod = ob.modifiers.new(GROUP, "NODES")
        mod.node_group = node_group(False)
        for n, v in (("Shapes", shapes), ("Table", table), ("Pairs", len(lay.lines)), ("Frames", 1)):
            _input(mod, n).value = v
    _write_table(out[1], None)
    return tuple(out)


def _hinges(me, nodes, pair, doors) -> None:
    """On every shape's point: which pair, its hinges one from the other (o1 … o4), which of the pair's angles turn it (wa, wb)."""
    n = len(nodes)
    at = lambda k: np.array(doors[k]["pivot"])                          # noqa: E731
    o, wa, wb, who = np.zeros((4, n, 3)), np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n, "i4")
    for i, node in enumerate(nodes):
        root, _dot, part = node.partition(".")
        who[i] = pair[root]
        o[0, i] = at(root)
        if part in ("arm", "axle", "wheel_l", "wheel_r", "rod"):
            o[1, i], wa[i, 0] = at(root + ".arm") - at(root), 1
        if part == "barrel":
            o[1, i], wa[i, 1] = at(node) - at(root), 1
        if part in ("axle", "wheel_l", "wheel_r"):
            o[2, i], wa[i, 2] = at(root + ".axle") - at(root + ".arm"), 1
        if part == "rod":
            o[2, i], wb[i, 0] = at(node) - at(root + ".arm"), 1
        if part in ("wheel_l", "wheel_r"):                               # (a mirrored pair's left wheel is on its right)
            o[3, i] = at(node) - at(root + ".axle")
            wb[i, 1 if o[3, i, 1] > 0 else 2] = 1
    me.attributes.new("pair", "INT", "POINT").data.foreach_set("value", who)
    for name, a in (*((f"o{k + 1}", o[k]) for k in range(4)), ("wa", wa), ("wb", wb)):
        me.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.astype("f4").ravel())
    me.update()


def _levels(wheels) -> list:
    """The two hidden objects the wheels' object shows (near, light)."""
    mod = wheels.modifiers.get(V.GROUP)
    return [V._slot(mod, n).value for n in ("Near", "Light")] if mod is not None else []


def _alone(wheels) -> None:
    """A transporter copied in the view (Shift+D) shows the same hidden objects: the copy gets its own before these are written."""
    mine = _levels(wheels)
    for ob in [o for o in bpy.data.objects if o.get(V.PART) == WHEELS and o != wheels and o.library is None and mine and _levels(o) == mine]:
        mod, table = ob.modifiers[V.GROUP], None
        for n, lib in zip(("Near", "Light"), mine):
            if lib is None:
                continue
            new = lib.copy()
            new[V.SHAPE] = f"{lib[V.SHAPE]} {ob.session_uid}"
            if table is None:
                old = _input(lib.modifiers[0], "Table").value
                table = old.copy()
                table.data = old.data.copy()
                table[TABLE] = f"{ob.name} {ob.session_uid}"
            _input(new.modifiers[0], "Table").value = table
            V._slot(mod, n).value = new
        ob.update_tag()


def _write_table(wheels, r) -> None:
    """The pairs' angles into the table: ``r`` = ``heavy_ride.Ride`` (one row a picture), None = as drawn."""
    _alone(wheels)
    libs = [o for o in _levels(wheels) if o is not None]
    if not libs:
        return
    table = _input(libs[0].modifiers[0], "Table").value
    pairs = int(_input(libs[0].modifiers[0], "Pairs").value)
    n = 1 if r is None else len(r.turn)
    a, b = np.zeros((n, pairs, 3), "f4"), np.zeros((n, pairs, 3), "f4")
    if r is not None:
        a[..., 0], a[..., 1], a[..., 2] = r.turn, r.arm, r.lean
        whole = 2 * math.pi * np.floor(np.minimum(r.left.min(0), r.right.min(0)) / (2 * math.pi))      # (small numbers: a table is 32 bits)
        b[..., 0], b[..., 1], b[..., 2] = r.left - whole, r.right - whole, r.barrel
    me = table.data
    if len(me.vertices) != n * pairs:
        me.clear_geometry()
        me.vertices.add(n * pairs)
    for name, v in (("a", a), ("b", b)):
        at = me.attributes.get(name) or me.attributes.new(name, "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", v.ravel())
    me.update()
    for ob in libs:
        mod = ob.modifiers[0]
        ng = node_group(n > 1)
        if mod.node_group != ng:
            keep = {k: _input(mod, k).value for k in ("Shapes", "Table", "Pairs")}
            mod.node_group = ng
            for k, v in keep.items():
                _input(mod, k).value = v
        _input(mod, "Frames").value = n
        ob.update_tag()
    wheels.update_tag()


# --------------------------------------------------------------------------------------------------- the list

def items(scene):
    return scene.fresing.transporters


def get(scene, name: str):
    i = items(scene).find(name) if name else -1
    return items(scene)[i] if i >= 0 else None


def active(scene):
    s = scene.fresing
    return s.transporters[s.transporters_index] if 0 <= s.transporters_index < len(s.transporters) else None


def _free(scene, base: str) -> str:
    n, name = 2, base
    while items(scene).find(name) >= 0:
        name, n = f"{base} {n}", n + 1
    return name


def top_of(scene, item):
    """Its top object, or None when it is gone from the scene."""
    ob = item.top if item is not None else None
    try:
        return ob if ob is not None and scene.objects.get(ob.name) == ob else None
    except ReferenceError:
        return None


def part_of(root, part: str):
    return next((o for o in lamps._family(root) if o.get(V.PART) == part), None) if root is not None else None


def of(scene, ob):
    """The transporter an object belongs to, or None."""
    root = V.of(ob) if ob is not None else None
    return next((it for it in items(scene) if it.top == root), None) if root is not None else None


def loads(scene, item) -> list:
    """The things it carries that still stand in the scene."""
    out = []
    for q in item.loads:
        try:
            if q.thing is not None and scene.objects.get(q.thing.name) == q.thing and q.thing not in out:
                out.append(q.thing)
        except ReferenceError:
            pass

    def hangs_on_one(ob):                                               # (it comes along with that one: not twice)
        up = build.above(ob)
        while up is not None and up not in out:
            up = build.above(up)
        return up is not None
    return [ob for ob in out if not hangs_on_one(ob)]


def renamed(item) -> None:
    """Its name was typed in the list: no two alike, and what knows it by its name learns the new one."""
    scene, old, new = item.id_data, item.name_was, item.name
    if new == old:
        return
    others = [it.name for it in items(scene) if it != item]
    base, n = new or old or "Transporter", 2
    new = base
    while new in others:
        new, n = f"{base} {n}", n + 1
    item.name_was = new
    if item.name != new:
        item.name = new
    if not old:
        return
    for it in items(scene):
        if it.with_ == old:
            it.with_ = new
    for a in scene.fresing.animations:
        for b in a.blocks:
            if b.bed_of == old:
                b.bed_of = new
    SAID.pop(old, None)


def _painted(scene, root, sp) -> None:
    """Its paint, its letters and the company's logo, as on every vehicle: on the bed, where it has room for them."""
    bed = next(o for o in lamps._family(root) if o.get(V.PART) == "body")
    lib = {"near:body": next(o for o in bpy.data.objects if o.get(V.SHAPE) == bed.data[V.SHAPE] and o.get(V.PART + "_level") == "near:body")}
    V._paint(root, sp, lib)
    V._logo(scene, root, sp, lib)


def let_drive(scene, root):
    """A transporter that stands there gets a bed that moves and wheels that steer: its entry in the list. ValueError in words."""
    if not is_transporter(root):
        raise ValueError("Select a modular transporter first")
    it = of(scene, root)
    if it is not None:
        return it
    sp = V.spec(root)
    bad = SP.problems(sp)
    if bad:
        raise ValueError(bad[0])
    if root.type == "EMPTY":
        bpy.data.batch_remove([o for o in lamps._family(root) if o != root])
        new = root
    else:
        new = bpy.data.objects.new("FR", None)
        V._collection(scene).objects.link(new)
        for k in root.keys():
            new[k] = root[k]
        new.matrix_world = root.matrix_world
        name = root.name
        bpy.data.batch_remove(lamps._family(root))
        new.name = name
    new.empty_display_size = .5
    new[build.PROP_KIND], new[build.PROP_UID] = "assembly", f"vehicle {new.name}"
    _make_parts(scene, new)
    _painted(scene, new, sp)
    lamps.add(scene, new, sp["state"], seed=SP.draw(sp["seed"], "flash", new.name))
    V.tidy()
    it = items(scene).add()
    it.name, it.top = _free(scene, new.name), new
    it["height"] = machine(new)[0].height
    scene.fresing.transporters_index = len(items(scene)) - 1
    bpy.context.view_layer.update()
    stand(scene, it)
    return it


def add(scene, sp: dict | None = None, at=(0.0, 0.0, 0.0), heading: float = 0.0, name: str = "", **choices):
    """A new transporter that can drive, its first line at ``at``. ``choices``: as ``core.vehicles.new("spmt", …)``."""
    return let_drive(scene, V.add(scene, sp or core.new("spmt", **choices), at, heading, name))


def change(scene, root, **choices) -> dict:
    """Other choices for a transporter that drives (``vehicles.change`` hands it over): its bed and wheels are made anew, its place, its
    drives and its load stay."""
    old = V.spec(root)
    sp = SP.change(old, **choices)
    if any(f.shape for f in map(lambda n: SP.field_of(sp, n), choices) if f is not None) or not choices:
        sp["made"] = SP.version_now(sp)
    V._check(sp)
    root[V.TEXT] = SP.write(sp)
    from . import vehicle_supports as SU
    on_it, new_bed = [], SP.shape_key(sp) != SP.shape_key(old)
    if new_bed:
        root[V.TEXT] = SP.write(old)                                     # (what stands on it: measured on the bed that is there)
        on_it = SU.before_change(scene, root)
        root[V.TEXT] = SP.write(sp)
        bpy.data.batch_remove([o for o in lamps._family(root) if o != root])
        _make_parts(scene, root)
        lamps.add(scene, root, sp["state"], seed=SP.draw(sp["seed"], "flash", root.name))
        for it in DR.items(scene):
            if it.thing == root:
                DR.look(scene, it)
    elif sp["state"] != old["state"]:
        lamps.set_state(root, sp["state"])
    _painted(scene, root, sp)
    V.tidy()
    _tidy()
    it = of(scene, root)
    if it is not None:
        t = machine(root)[1].t
        it["height"] = min(max(float(choices.get("height", it.height)), t.low), t.high)
        bpy.context.view_layer.update()
        stand(scene, it)
    SU.after_change(scene, root, on_it)
    return sp


def remove(scene, item) -> None:
    """Take it out of the scene, with its drives. What it carried on supports (task 0889d) goes back to where it stood."""
    from . import vehicle_supports as SU
    name = item.name
    on = SU.on_item(scene, item)
    if on is not None:
        SU._keep(on, made=False)
        SU.take_off(scene, on)
        item = get(scene, name)
    root = top_of(scene, item)
    items(scene).remove(items(scene).find(item.name))
    scene.fresing.transporters_index = min(scene.fresing.transporters_index, len(items(scene)) - 1)
    if root is not None:
        for d in [d for d in DR.items(scene) if d.thing == root]:
            DR.remove(scene, d)
        V.remove(scene, root)
    _tidy()


def _tidy() -> None:
    """Tables nobody reads any more."""
    used = set()
    for o in bpy.data.objects:
        for mod in o.modifiers if pieces.ROWS in o else ():
            if mod.type == "NODES" and mod.node_group is not None and mod.node_group.name.startswith(GROUP):
                used.add(_input(mod, "Table").value)
    gone = [o for o in bpy.data.objects if TABLE in o and o not in used and o.library is None]
    meshes = [o.data for o in gone]
    if gone:
        bpy.data.batch_remove(gone)
        bpy.data.batch_remove(meshes)


def of_hit(scene, ob, matrix):
    """The top object of the transporter one of whose moving wheels a ray met, or None."""
    p = np.array(matrix)[:3, 3]
    best = None
    for it in items(scene):
        root = top_of(scene, it)
        wheels = part_of(root, WHEELS)
        if wheels is None or not any(f'"{ob[pieces.PIECE]}"' in o[pieces.ROWS] for o in _levels(wheels) if o is not None):
            continue
        q = np.array(wheels.matrix_world.inverted_safe()) @ np.r_[p, 1.0]
        c = np.array([tuple(v.co) for v in wheels.data.vertices])
        far = float(np.linalg.norm(np.maximum(np.maximum(c.min(0) - q[:3], q[:3] - c.max(0)), 0)))
        if far < 1.0 and (best is None or far < best[0]):
            best = (far, root)
    return best[1] if best else None


# --------------------------------------------------------------------------------------------------- the ground

def not_ground(scene) -> list:
    """The things that never are ground: every transporter and what it carries (``drive.NOT_GROUND``)."""
    out = []
    for it in items(scene):
        root = top_of(scene, it)
        if root is not None:
            out += [root, *loads(scene, it)]
    return out


def _ground(scene):
    from . import ground_drag as GD
    objs = not_ground(scene) + [ob for ob in (DR.thing_of(scene, it) for it in DR.items(scene)) if ob is not None]
    return GD.Ground(scene, set(GD.members(scene, objs)))


def caster(scene, ground):
    """``ground(points, from) -> (heights, what)`` for the core; the live ground of 4 Motion counts where it lies."""
    from . import soil

    def cast(xy, start):
        z, who = ground.under(xy, start)
        if soil.wanted(scene):
            own = soil.height_at(scene, xy[:, 0], xy[:, 1])
            if own is not None:
                z = np.where((who <= -1) & np.isfinite(own), own, z)
        return z, who
    return cast


# --------------------------------------------------------------------------------------------------- how it stands

def _plane(a: float, b: float) -> np.ndarray:
    """(3, 3) a bed that slopes ``a`` lengthwise and ``b`` sideways: its axes in the upright frame."""
    x = np.array([1.0, 0.0, a]) / math.hypot(1.0, a)
    n = np.array([-a, -b, 1.0])
    n /= np.linalg.norm(n)
    return np.stack([x, np.cross(n, x), n], 1)


def bed_matrix(m: R.Machine, z: float, a: float, b: float) -> np.ndarray:
    """The bed in the top object's coordinates: its middle ``z`` above it, sloping ``a``, ``b``."""
    out = np.eye(4)
    out[:3, :3] = _plane(a, b)
    out[:3, 3] = np.array([*m.middle, z]) - out[:3, :3] @ np.array([*m.middle, m.drawn])
    return out


def slopes(item) -> tuple:
    return math.tan(math.radians(item.lean_long)), math.tan(math.radians(item.lean_side))


def _most(item) -> float:
    return math.tan(math.radians(item.may_lean))


def stand(scene, item) -> list:
    """How it stands now, on the ground that is there: the bed at its height, every arm on the ground. Nothing while an animation
    is built. Returns what is to be said."""
    root = top_of(scene, item)
    bed, wheels = part_of(root, "body"), part_of(root, WHEELS)
    if bed is None or wheels is None or scene.fresing.anim_baked:
        return []
    _lay, m = machine(root)
    W = np.array(root.matrix_world, float)
    x, y, z = (W @ np.array([*m.middle, 0.0, 1.0]))[:3]
    h = math.atan2(W[1, 0], W[0, 0])
    r = R.ride(m, [x], [y], [h], item.height, slopes(item), _most(item), caster(scene, _ground(scene)), z)
    bed.matrix_basis = Matrix(bed_matrix(m, float(r.bed.z[0]) - z, float(r.bed.a[0]), float(r.bed.b[0])).tolist())
    _write_table(wheels, r)
    SAID[item.name] = list(r.said)
    return r.said


# --------------------------------------------------------------------------------------------------- it drives

def _model(item, _drive):
    root = item.thing
    if not is_transporter(root):
        return H.Transporter()
    _lay, m = machine(root)
    return m.model(height=float(m.drawn), start=before(item))


def before(item):
    """How the wheels stand (radians, one a pair) when this drive begins: as the drives before it in the film left them."""
    from . import animation
    scene, root = item.id_data, item.thing
    m = machine(root)[1]
    now = np.zeros(len(m.places))
    a = animation.active(scene) if isinstance(scene, bpy.types.Scene) else None
    if a is None:
        return now
    for b in sorted((b for b in a.blocks if b.enabled and b.kind == "DRIVE"), key=lambda b: b.start):
        if b.drive == item.name:
            return now
        it = DR.get(scene, b.drive)
        if it is None or it.thing != root:
            continue
        key = (root[V.TEXT], it.data, now.tobytes())
        got = _ENDS.get(key)
        if got is None:
            if len(_ENDS) > 200:
                _ENDS.clear()
            model = m.model(height=float(m.drawn), start=now)
            try:
                model.prepared(DR.read(it))
                got = model.end_angles
            except (ValueError, IndexError):                             # a path that cannot be driven says so by itself
                got = now
            _ENDS[key] = got
        now = got
    return np.zeros(len(m.places))                                       # (not in the film yet)


def _made_from(item) -> bytes:
    """What of the film before it a drive's plan hangs on (``drive.MADE_FROM``)."""
    return before(item).round(4).tobytes() if DR.read(item).kind == KIND and is_transporter(item.thing) else b""


def _measure(_scene, _item, ob):
    if not is_transporter(ob) or ob.type != "EMPTY":
        return None
    lay, m = machine(ob)
    return {"front": (1.0, 0.0, 0.0), "ref": (*m.middle, 0.0), "foot": (np.ptp(m.places[:, 0]) / 2 + m.t.r, lay.wide / 2), "kind": KIND}


def _places(item, track, surface, z=None):
    """Its top object goes upright at the height of the ground under its middle; the bed and the arms do the rest."""
    if item.thing is None or not is_transporter(item.thing) or DR.read(item).kind != KIND:
        return None
    from ..core import drive_edit as E
    xy = np.stack([track.x, track.y], -1)
    n = len(xy)
    height = np.asarray(surface.line(xy, z), float) if hasattr(surface, "line") and n > 1 else np.full(n, z if z is not None else getattr(surface, "z", 0.0))
    G = np.tile(np.eye(4), (n, 1, 1))
    G[:, :3, :3] = E.turns(track.heading, np.zeros(n), np.zeros(n))
    G[:, 0, 3], G[:, 1, 3], G[:, 2, 3] = track.x, track.y, B.soft(height, 12)
    return G, []


# --------------------------------------------------------------------------------------------------- Build

def bed_step(k, b, f0: int, f1: int) -> None:
    """A Bed step (``steps/bed.py``): kept for ``bake``."""
    from . import animation
    item = get(k.scene, b.bed_of)
    if top_of(k.scene, item) is None:
        k.warnings.append(f"'{animation.block_label(b)}': pick a transporter for it (4 Motion > Heavy transporters)")
        return
    t = machine(item.top)[1].t
    if not t.low - 1e-3 <= b.bed_height <= t.high + 1e-3:
        k.warnings.append(f"'{animation.block_label(b)}': the bed of '{item.name}' goes from {t.low:.2f} m to {t.high:.2f} m; it stops there")
    _BEDS.setdefault(item.name, []).append((f0, max(f1, f0 + 1), float(b.bed_height), math.tan(math.radians(b.bed_long)), math.tan(math.radians(b.bed_side)), b.bed_load, animation.block_label(b)))
    k.last_key = max(k.last_key, f1)


def _ease(v) -> np.ndarray:
    v = np.clip(v, 0.0, 1.0)
    return v * v * (3 - 2 * v)


def _asked(item, m, beds, n: int) -> np.ndarray:
    """(frames, 3) the height and the slopes asked for at every picture."""
    now = np.array([min(max(item.height, m.t.low), m.t.high), *slopes(item)])
    out = np.tile(now, (n, 1))
    f = np.arange(1, n + 1)
    for f0, f1, h, a, b, _load, _label in beds:
        was, to = out[min(f0, n) - 1].copy(), np.array([min(max(h, m.t.low), m.t.high), a, b])
        out[f0 - 1:] = was + (to - was) * _ease((f[f0 - 1:] - f0) / (f1 - f0))[:, None]
    return out


def _world_rows(k, ob, n: int) -> np.ndarray:
    """(frames, 4, 4) where an object stands at every picture by the keys the steps gave it."""
    P, rest = DR._parent_world(ob), np.array(build.rest_basis(ob), float)
    keys = k.okeys.get(ob.name)
    if not keys:
        return np.tile(P @ np.array(ob.matrix_basis, float), (n, 1, 1))
    at = np.array([q[0] for q in keys], float)
    i = np.clip(np.searchsorted(at, np.arange(1, n + 1) + 1e-6, side="right") - 1, 0, len(keys) - 1)
    D_ = np.array([np.array(q[1]) for q in keys], float)
    return (P @ rest) @ D_[i]


def _set_rows(k, ob, W, label: str = "", beds=()) -> None:
    """Keys that put ``ob`` at the world places ``W`` (frames, 4, 4); where it stood is kept for Stop. ``beds`` = [(bed object, its world places)]: one that is held to
    a bed (``build.HOLD``, task 0889d) rides along by itself and gets keys only where it leaves it."""
    if HOME not in ob:
        ob[HOME] = json.dumps([v for row in ob.matrix_basis for v in row] + [ob.rotation_mode])
    if label and ob.name in k.okeys:
        k.warnings.append(f"Another step moves '{DR.shown_name(ob)}' too; {label} takes it along")
    P, rest = DR._parent_world(ob), np.array(build.rest_basis(ob), float)
    on = build.held_on(ob)
    if on is not None:
        c = np.array(ob.constraints[build.HOLD].inverse_matrix, float)
        P = next((B for bed, B in beds if bed == on), np.array(on.matrix_world, float)) @ c
        delta = np.linalg.inv(P @ rest) @ W
        if np.abs(delta - delta[0]).max() < 1e-5:
            delta = np.tile(delta[0], (len(W), 1, 1))
    else:
        delta = np.linalg.inv(P @ rest) @ W
    delta = DR._as_keyed(ob, rest, delta)
    k.okeys[ob.name] = _thin(delta)


def _thin(delta) -> list:
    """A key a picture while it moves, one where it stands."""
    n = len(delta)
    same = np.zeros(n, bool)
    if n > 1:
        d = np.abs(np.diff(delta, axis=0)).max((1, 2)) < 1e-9
        same[1:-1] = d[:-1] & d[1:]
    rows = np.nonzero(~same)[0]
    return [(int(f) + 1, Matrix(delta[f].tolist()), "LINEAR", "AUTO") for f in rows]


def _heading(W) -> np.ndarray:
    return np.unwrap(np.arctan2(W[:, 1, 0], W[:, 0, 0]))


def bake(k, f_end: int) -> None:
    """After the steps, before any key is written: every transporter's bed, arms and wheels at every picture, and what it carries."""
    scene = k.scene
    beds = dict(_BEDS)
    _BEDS.clear()
    mine = []
    for it in items(scene):
        if top_of(scene, it) is None:
            continue
        if part_of(it.top, "body") is None or part_of(it.top, WHEELS) is None:
            k.warnings.append(f"'{it.name}' has lost its bed or its wheels: press Ctrl+Z until they are back, or remove it and put it down again")
            continue
        mine.append(it)
    partner = {it.name: get(scene, it.with_) for it in mine}
    moved = {it.name for it in mine if it.top.name in k.okeys or it.name in beds}
    todo = [it for it in mine if it.name in moved or (partner[it.name] is not None and partner[it.name].name in moved)]
    if not todo:
        return
    from . import vessel_motion
    with vessel_motion.at_rest(scene):
        ground = _ground(scene)
        cast = caster(scene, ground)
        fps = float(scene.render.fps)
        todo.sort(key=lambda it: partner[it.name] is not None)          # (one that goes along with another comes after it)
        done: dict = {}
        for it in todo:
            lead = partner[it.name]
            with_it = done.get(lead.name) if lead is not None else None
            try:
                done[it.name] = _one(k, it, beds.get(it.name) or (beds.get(lead.name) if lead is not None else None) or [], f_end, fps, ground, cast, with_it)
            except ValueError as exc:
                k.warnings.append(f"'{it.name}': {exc}")
        for it in todo:                                                  # two under one load: their beds keep it level together
            q, lead = done.get(it.name), partner[it.name]
            one = done.get(lead.name) if lead is not None else None
            if q is not None and one is not None and one is not q:
                _level_both(one, q, _most(lead), cast, fps)
        for q in done.values():
            _write(k, q, f_end)
        for it in todo:
            if partner[it.name] is None and it.name in done:
                two = [done[o.name] for o in todo if partner[o.name] is not None and partner[o.name].name == it.name and o.name in done]
                _carry(k, it, beds.get(it.name, []), done[it.name], two, f_end, ground)


def _one(k, item, beds, n, fps, ground, cast, lead) -> dict:
    """One transporter through the whole film. ``lead`` = what this function gave for the one it goes along with."""
    scene, root = k.scene, item.top
    lay, m = machine(root)
    W = _world_rows(k, root, n)
    mid = W @ np.array([*m.middle, 0.0, 1.0])
    x, y, h, z = mid[:, 0], mid[:, 1], _heading(W), mid[:, 2]
    if lead is not None:
        d = np.array([lead["x"][0] - x[0], lead["y"][0] - y[0]])
        apart = float(np.hypot(*d))
        ahead = d @ np.array([math.cos(lead["h"][0]), math.sin(lead["h"][0])]) > 0
        if not ahead:
            raise ValueError(f"it goes along with '{lead['item'].name}' and has to stand behind it: put it there first")
        x, y, h2 = H.behind(lead["x"], lead["y"], lead["h"], apart)
        x, y, h2 = np.array(x), np.array(y), np.unwrap(h2)
        off = math.hypot(x[0] - mid[0, 0], y[0] - mid[0, 1])
        if off > .15:
            k.warnings.append(f"'{item.name}' stands {100 * off:.0f} cm beside the way of '{lead['item'].name}': it starts on the way")
        h = h2
        z = lead["z"]
    x, y, h = H.calm(x, y, h, fps)
    rootW = np.tile(np.eye(4), (n, 1, 1))
    c, s = np.cos(h), np.sin(h)
    rootW[:, 0, 0], rootW[:, 0, 1], rootW[:, 1, 0], rootW[:, 1, 1] = c, -s, s, c
    rootW[:, :3, 3] = np.stack([x, y, z], -1) - np.einsum("nij,j->ni", rootW[:, :3, :3], np.array([*m.middle, 0.0]))
    ask = _asked(item, m, beds, n)
    gone = np.r_[0.0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    ship = _ship(scene, item, ground)
    r = R.ride(m, x, y, h, ask[:, 0], (ask[:, 1], ask[:, 2]), _most(item), cast, float(z[0]), fps, None, ship, gone)
    return {"item": item, "m": m, "lay": lay, "x": x, "y": y, "h": h, "z": z, "root": rootW, "ask": ask, "gone": gone, "ride": r, "ship": ship}


def _level_both(one, two, most: float, cast, fps) -> None:
    """The beds of two under one load, worked out again so the load on them stays as level as it was asked."""
    apart = math.hypot(one["x"][0] - two["x"][0], one["y"][0] - two["y"][0])
    a, b = one["ride"].bed, two["ride"].bed
    slope = one["ask"][:, 1]
    if apart < .5 or np.abs(a.z - b.z - slope * apart).max() < 5e-4:
        return
    *both, more = B.together(a, b, apart, slope, most, fps)
    for q, shared in zip((one, two), both):
        q["ride"] = R.ride(q["m"], q["x"], q["y"], q["h"], q["ask"][:, 0], (q["ask"][:, 1] + more, q["ask"][:, 2]), max(most, _most(q["item"])), cast, float(q["z"][0]), fps, None,
                           q["ship"], q["gone"], shared)


def _write(k, q, n: int) -> None:
    """One transporter's places and angles as keys."""
    item, m, r, rootW, ship, z = q["item"], q["m"], q["ride"], q["root"], q["ship"], q["z"]
    root = item.top
    _write_table(part_of(root, WHEELS), r)
    bed = np.stack([bed_matrix(m, *q) for q in zip(r.bed.z - rootW[:, 2, 3], r.bed.a, r.bed.b)]) if np.ptp(r.bed.z - rootW[:, 2, 3]) + np.ptp(r.bed.a) + np.ptp(r.bed.b) > 1e-9 else \
        np.tile(bed_matrix(m, float(r.bed.z[0] - rootW[0, 2, 3]), float(r.bed.a[0]), float(r.bed.b[0])), (n, 1, 1))
    _set_rows(k, root, rootW)
    body = part_of(root, "body")
    if HOME not in body:
        body[HOME] = json.dumps([v for row in body.matrix_basis for v in row] + [body.rotation_mode])
    rest = np.array(build.rest_basis(body), float)
    k.okeys[body.name] = _thin(np.linalg.inv(rest) @ bed)
    if ship is not None:
        _ship_keys(k, item, ship, n)
    SAID[item.name] = list(r.said)
    k.warnings += [f"'{item.name}': {q}" for q in r.said]
    STATS[item.name] = {"slide": r.slide, "hangs": float(r.bed.hangs.max()), "lean": float(np.degrees(np.arctan(np.hypot(r.bed.a, r.bed.b).max()))), "quick": math.degrees(r.quick)}
    q.update(bed=np.einsum("nij,njk->nik", rootW, bed))
    q["body"] = (body, q["bed"])


# ---- how a thing lies

def outline(scene, objs) -> np.ndarray:
    """(n, 2) points round what the things show, seen from above."""
    from . import ground_drag as GD
    a = np.linspace(0, 2 * math.pi, 72, endpoint=False)
    D_ = np.stack([np.cos(a), np.sin(a)])
    out = []
    shapes = GD._shapes(scene, GD.members(scene, objs).values())
    for ob, M, lo, hi, ev in shapes:
        M = np.array(M, float)
        if ev or len(shapes) > 3000 or ob.type != "MESH":
            P = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        else:
            P = np.empty(3 * len(ob.data.vertices), "f4")
            ob.data.vertices.foreach_get("co", P)
            P = P.reshape(-1, 3).astype(float)
        P = P @ M[:2, :3].T + M[:2, 3]
        out.append(P[np.unique((P @ D_).argmax(0))] if len(P) > 72 else P)
    return np.concatenate(out) if out else np.zeros((0, 2))


def span(P, h: float) -> tuple:
    """(lowest, highest) of the points along (h) and across it: (2,), (2,)."""
    c, s = math.cos(h), math.sin(h)
    q = P @ np.array([[c, -s], [s, c]])
    return q.min(0), q.max(0)


def lies(P, like=(0.0,)) -> tuple:
    """(middle (2,), the way its long side points, long, wide) of the smallest rectangle round points; the headings ``like`` count when they fit as well."""
    from mathutils.geometry import convex_hull_2d
    hull = P[convex_hull_2d([tuple(p) for p in P])]
    e = np.roll(hull, -1, 0) - hull
    e = e[np.hypot(*e.T) > 1e-6]

    def area(h):
        lo, hi = span(hull, h)
        return float(np.prod(hi - lo))
    near = min((h for h in like), key=area)
    best = min(np.arctan2(e[:, 1], e[:, 0]).tolist(), key=area) if len(e) else near
    h = near if area(near) <= 1.01 * area(best) else best
    lo, hi = span(hull, h)
    c, s = math.cos(h), math.sin(h)
    mid = np.array([[c, -s], [s, c]]) @ ((lo + hi) / 2)
    long, wide = hi - lo
    return (mid, h, float(long), float(wide)) if long >= wide - 1e-6 else (mid, h + math.pi / 2, float(wide), float(long))


# ---- a ship or barge that gives a little

def _ship(scene, item, ground):
    ob = item.ship
    if ob is None or scene.objects.get(ob.name) != ob:
        return None
    from . import ground_drag as GD
    names = GD.members(scene, [ob])
    on = [i for i, q in enumerate(ground.objs) if q[0].name in names]
    if not on:
        return None
    P = outline(scene, [ob])
    mid, way, long, wide = lies(P)
    at = (float(mid[0]), float(mid[1]), way)
    ramp = None
    if item.ramp is not None and scene.objects.get(item.ramp.name) == item.ramp:
        mine = GD.members(scene, [item.ramp])
        r_on = [i for i, q in enumerate(ground.objs) if q[0].name in mine]
        if r_on:
            Q = outline(scene, [item.ramp])
            here, turn, r_long, r_wide = lies(Q, (way,))
            c, s = math.cos(way), math.sin(way)
            to = np.array([[c, s], [-s, c]]) @ (mid - here) / (max(long, 1e-6) / 2, max(wide, 1e-6) / 2)      # over an end or over a side of the ship?
            to = np.array([c, s]) * np.sign(to[0]) if abs(to[0]) >= abs(to[1]) else np.array([-s, c]) * np.sign(to[1])
            u = np.array([math.cos(turn), math.sin(turn)])
            u, far = (u, r_long / 2) if abs(u @ to) > .7 else (np.array([-u[1], u[0]]), r_wide / 2)
            u = u * np.sign(u @ to)                                                    # the way from land to deck
            ramp = (r_on, here - far * u, here + far * u)
    return R.Afloat(B.Barge(long, wide, float(item.ship_gives)), at, on, ramp)


def _ship_rows(ship, ob, n: int) -> np.ndarray:
    """(frames, 4, 4) how the ship's own movement carries whatever stands on it (a world matrix put before its place)."""
    c, s = math.cos(ship.at[2]), math.sin(ship.at[2])
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    mid = np.array([ship.at[0], ship.at[1], 0.0])
    out = np.tile(np.eye(4), (n, 1, 1))
    for f in range(n):
        T = Rz @ _plane(float(ship.long[f]), float(ship.side[f])) @ Rz.T
        out[f, :3, :3] = T
        out[f, :3, 3] = mid - T @ mid + (0, 0, float(ship.down[f]))
    return out


def _ship_keys(k, item, ship, n) -> None:
    if np.abs(ship.down).max() < 1e-6 and np.abs(ship.long).max() < 1e-7:
        return
    label = f"'{item.name}'"
    home = np.array(item.ship.matrix_world, float)
    _set_rows(k, item.ship, _ship_rows(ship, item.ship, n) @ home, label)
    if ship.ramp is not None and np.abs(ship.tilt).max() > 1e-6:
        _who, a, b = ship.ramp
        long = float(np.hypot(*(b - a)))
        d = np.array([*(b - a), 0.0]) / long
        W = np.tile(np.eye(4), (n, 1, 1))
        foot = np.array([*a, float(item.ramp.matrix_world.translation.z)])
        for f in range(n):
            T = np.array(Matrix.Rotation(-math.atan2(float(ship.tilt[f]), long), 3, tuple(np.cross((0, 0, 1.0), d))))
            W[f, :3, :3], W[f, :3, 3] = T, foot - T @ foot
        _set_rows(k, item.ramp, W @ np.array(item.ramp.matrix_world, float), label)


# ---- the load

def _solids(scene, objs) -> list:
    """What a load shows: [(shape for a ray, its place, its lowest and highest corner in the world)]."""
    from . import ground_drag as GD
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for ob, M, lo, hi, ev in GD._shapes(scene, GD.members(scene, objs).values()):
        out.append((GD._Solid(ob, M, dg=dg) if ev else GD._Solid(ob, M, bvh=GD._bvh(ob.data)), np.array(M, float), *_moved_box(np.array(M, float), lo, hi)))
    return out


def touch(solids, moved, bed, m, lay) -> float:
    """Metres the bed at ``bed`` (4, 4: where its shapes stand) has to rise straight up until the load lies on it; inf = nothing over it.
    ``moved`` (4, 4) = what has moved the load since ``solids`` were read."""
    x = np.linspace(lay.x0 + .05, lay.x1 - .05, max(8, int((lay.x1 - lay.x0) / .25)))
    half = lay.t.width / 2 - .1
    y = np.concatenate([np.linspace(c - half, c + half, 9) for c in lay.ys])
    if lay.has_half:
        y = np.r_[y, np.linspace(lay.half_y - lay.half_wide / 2 + .1, lay.half_y + lay.half_wide / 2 - .1, 5)]
    P = np.stack(np.meshgrid(x, y), -1).reshape(-1, 2)
    P = np.c_[P, np.full(len(P), m.drawn), np.ones(len(P))] @ (np.linalg.inv(moved) @ bed).T
    up = np.linalg.inv(moved)[:3, :3] @ np.array([0, 0, 1.0])
    best = math.inf
    for solid, M, lo, hi in solids:
        on = np.nonzero(((P[:, :2] >= lo[:2]) & (P[:, :2] <= hi[:2])).all(1) & (hi[2] > P[:, 2] - .5))[0]
        d = (solid.mi.to_3x3() @ Vector(up)).normalized()
        for i in on.tolist():
            hit, loc, _n, _i = solid.cast(solid.mi @ Vector(P[i, :3] - .5 * up), d)
            if hit:
                best = min(best, float((np.array(solid.mw @ loc) - P[i, :3]) @ up))
    return best


def _drop(scene, objs, moved, ground) -> float:
    """Metres the load can go straight down from where ``moved`` (4, 4: its movement since it stood at home) has brought it until it
    stands on something."""
    from . import ground_drag as GD
    th = GD.Thing(scene, objs)
    feet = np.c_[th.under.pts, np.ones(len(th.under.pts))] @ np.linalg.inv(th.B).T @ moved.T
    if len(feet) > 4000:
        feet = feet[np.argsort(feet[:, 2])[:4000]]
    z, _who = ground.under(feet[:, :2], feet[:, 2] + .02)
    return float((feet[:, 2] - z).min())


def _frame(one, two, f: int) -> np.ndarray:
    """Where what lies on the bed(s) is carried at picture ``f``: one bed's own place; between two beds the line from one middle to the other."""
    if not two:
        return one["bed"][f]
    p = [q["bed"][f] @ np.array([*q["m"].middle, q["m"].drawn, 1.0]) for q in (one, *two)]
    x = p[0][:3] - p[-1][:3]
    x /= np.linalg.norm(x)
    y = sum(q["bed"][f][:3, 1] for q in (one, *two))
    zz = np.cross(x, y)
    zz /= np.linalg.norm(zz)
    out = np.eye(4)
    out[:3, :3], out[:3, 3] = np.stack([x, np.cross(zz, x), zz], 1), (p[0][:3] + p[-1][:3]) / 2
    return out


def _carry(k, item, beds, one, two, n, ground) -> None:
    """The load's own way through the film: it stands, it is lifted, rides along, is set down."""
    scene = k.scene
    objs = loads(scene, item)
    acts = [b for b in beds if b[5] != "KEEP"]
    if not acts and not objs:
        return
    if not objs:
        k.warnings.append(f"'{acts[0][6]}': '{item.name}' has no load: select the thing and press Add selected in 4 Motion > Heavy transporters")
        return
    moved = np.tile(np.eye(4), (n, 1, 1))                              # what has moved it since it stood at home
    solids = _solids(scene, objs)
    on = None                                                           # (its place in the beds' frame)
    label = f"'{item.name}'"
    if (not acts or acts[0][5] == "LEAVE") and _rests(scene, objs, solids, moved[0], one, two, ground):
        on = np.linalg.inv(_frame(one, two, 0))                         # it stands on the bed from the start
        for f in range(n):
            moved[f] = _frame(one, two, f) @ on
    for f0, f1, height, _a, _b, act, name in acts:
        i0, i1 = min(f0, n) - 1, min(f1, n) - 1
        if act == "TAKE" and on is None:
            now = moved[i0]
            gaps = [touch(solids, now, q["bed"][i0], q["m"], q["lay"]) for q in (one, *two)]
            gap = min(gaps)
            if not math.isfinite(gap):
                k.warnings.append(f"'{name}': no load over the bed there: drive under it first")
                continue
            if gap < -.02:
                k.warnings.append(f"'{name}': the bed is already {-1000 * gap:.0f} mm into the load: lower it before it drives under")
            rise = np.min([q["bed"][i0:, 2, 3] + q["bed"][i0:, 2, :2] @ np.array(q["m"].middle) for q in (one, *two)], axis=0)
            up = np.nonzero(rise - rise[0] >= gap - 1e-6)[0]
            if not len(up) or up[0] > i1 - i0 + int(k.scene.render.fps):
                need = height + gap - float(rise[i1 - i0] - rise[0])
                k.warnings.append(f"'{name}': the bed stops {1000 * (gap - float(rise[i1 - i0] - rise[0])):.0f} mm under the load: raise it to {need:.2f} m or more")
                continue
            c = i0 + int(up[0])
            F0 = _frame(one, two, c).copy()
            F0[2, 3] -= float(rise[c - i0] - rise[0]) - gap             # (it touched between two pictures)
            on = np.linalg.inv(F0) @ now
            for f in range(c, n):
                moved[f] = _frame(one, two, f) @ on
        elif act == "LEAVE" and on is not None:
            drop = _drop(scene, objs, moved[i0], ground)
            low = np.min([q["bed"][i0:, 2, 3] + q["bed"][i0:, 2, :2] @ np.array(q["m"].middle) for q in (one, *two)], axis=0)
            fall = low[0] - low
            down = np.nonzero(fall >= drop - 1e-6)[0]
            if not len(down) or down[0] > i1 - i0 + int(k.scene.render.fps):
                k.warnings.append(f"'{name}': the load still hangs {1000 * (drop - float(fall[i1 - i0])):.0f} mm over what it should stand on: lower the bed further")
                continue
            c = i0 + int(down[0])
            rest = moved[c].copy()
            rest[2, 3] += float(fall[c - i0]) - drop
            moved[c:] = rest
            ship = one["ship"]
            if ship is not None and np.abs(ship.down).max() > 1e-6 and _on_ship(ship, one, c):
                S = _ship_rows(ship, None, n)
                moved[c:] = S[c:] @ np.linalg.inv(S[c]) @ rest
            on = None
    from . import vehicle_supports as SU
    for ob in SU.lines_of(objs):                                        # tied down only while it rides (task 0889d)
        for f0, f1, _h, _a, _b, act, _name in acts:
            if act != "KEEP":
                keys = k.vkeys.setdefault(ob.name, [])
                keys += ([] if keys else [(1, act == "TAKE", "CONSTANT", "AUTO")]) + [(f1 if act == "TAKE" else f0, act == "LEAVE", "CONSTANT", "AUTO")]
    held = [q["body"] for q in (one, *two)]
    if np.abs(moved - np.eye(4)).max() < 1e-9 and not any(build.held_on(ob) for ob in objs):
        return
    for ob in objs:
        _set_rows(k, ob, moved @ np.array(ob.matrix_world, float), label, held)


def _rests(scene, objs, solids, now, one, two, ground) -> bool:
    """Does the load stand on the bed (or the beds), and on nothing else?"""
    gap = min(touch(solids, now, q["bed"][0], q["m"], q["lay"]) for q in (one, *two))
    return abs(gap) < .02 and _drop(scene, objs, now, ground) > .03


def _moved_box(M, lo, hi) -> tuple:
    c = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) @ M.T
    return c[:, :3].min(0), c[:, :3].max(0)


def _on_ship(ship, one, f: int) -> bool:
    return bool(np.isin(one["ride"].who[f], ship.on).mean() > .5)


def carried_names() -> set:
    """What a built film carries: transporters, loads, ships and ramps that are off their own place (``drive.DRIVEN``)."""
    out = set()
    for sc in bpy.data.scenes:
        for it in getattr(getattr(sc, "fresing", None), "transporters", ()):
            for ob in (it.top, it.ship, it.ramp, *(q.thing for q in it.loads)):
                if ob is not None and HOME in ob:
                    out.add(ob.name)
    return out


def after_clear(scene) -> None:
    """Stop, or Build's own clear: everything stands where it stood, the arms on the ground there."""
    back = [o for o in scene.objects if HOME in o]
    for ob in back:
        try:
            q = json.loads(ob[HOME])
            ob.rotation_mode = q[16]
            ob.matrix_basis = Matrix([q[i:i + 4] for i in (0, 4, 8, 12)])
        except (ValueError, IndexError, TypeError):
            pass
        del ob[HOME]
    _BEDS.clear()
    for it in items(scene) if back else ():
        wheels = part_of(top_of(scene, it), WHEELS)
        if wheels is not None:
            _write_table(wheels, None)


def stand_all(scene) -> None:
    """Every transporter on the ground that is there now (after Stop: the scene stands again)."""
    for it in items(scene):
        if top_of(scene, it) is not None:
            stand(scene, it)


# --------------------------------------------------------------------------------------------------- joined to the rest

def register():
    DR.MODELS[KIND] = _model
    DR.SPEEDS[KIND] = SPEED
    from . import transporter_ways
    DR.NEW[KIND] = transporter_ways.fits_on
    for hooks, fn in ((DR.MEASURES, _measure), (DR.PLACES, _places), (DR.NOT_GROUND, not_ground), (DR.DRIVEN, carried_names), (DR.MADE_FROM, _made_from)):
        if fn not in hooks:
            hooks.append(fn)


def unregister():
    DR.MODELS.pop(KIND, None)
    DR.SPEEDS.pop(KIND, None)
    DR.NEW.pop(KIND, None)
    for hooks, fn in ((DR.MEASURES, _measure), (DR.PLACES, _places), (DR.NOT_GROUND, not_ground), (DR.DRIVEN, carried_names), (DR.MADE_FROM, _made_from)):
        if fn in hooks:
            hooks.remove(fn)
