"""Vehicles put together from shared shapes, in the project (task 0883a; ``core/vehicles/assembly.py`` says what stands where).

Each module's shape is one library object per level (``PIECE``), in no scene. A combination of them is, per level, a small object of points –
one point per shape: where it stands, which way round, the number of its first lamp – whose Geometry Nodes put the shapes there. A vehicle shows
that object as it shows any other shape (``vehicles.py``), so a truck of known parts costs a few hundred points, and its far shape.

A material finds a point's place on the whole vehicle from the instance: ``fr_v_at`` + (1 + ``fr_v_sg``) x its own place.
"""
from __future__ import annotations

import hashlib
import json

import bpy
import numpy as np
from mathutils import Matrix

from mathutils import Matrix

from ..core.vehicles import assembly, modular, spec as SP
from . import lamps

PIECE = "fr_vehicle_piece"          # on a shared shape: its letters
ROWS = "fr_vehicle_rows"            # on a combination: [[letters, at, turn, first lamp, (a turn, row by row)], …]
GROUP = "FR vehicle pieces"
VERSION = 2


def letters(key: str, split: bool, part: str) -> str:
    """A name of letters only for a shape: Blender sorts the objects of a collection by name, and digits in a way of its own."""
    h = hashlib.sha256(f"{modular.split_of(key, split)}|{part}|{key}".encode()).digest()[:8]
    return "".join(chr(97 + (b >> 4)) + chr(97 + (b & 15)) for b in h)


def node_group():
    """"FR vehicle pieces": the shapes of a collection on the points of a mesh."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Shapes", in_out="INPUT", socket_type="NodeSocketCollection")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links
    gi, ci, on = N.new("NodeGroupInput"), N.new("GeometryNodeCollectionInfo"), N.new("GeometryNodeInstanceOnPoints")
    ci.inputs["Separate Children"].default_value = ci.inputs["Reset Children"].default_value = True
    L.new(gi.outputs["Shapes"], ci.inputs["Collection"])
    L.new(gi.outputs["Geometry"], on.inputs["Points"])
    L.new(ci.outputs[0], on.inputs["Instance"])
    on.inputs["Pick Instance"].default_value = True
    for name, kind, to in (("idx", "INT", "Instance Index"), ("turn", "FLOAT_VECTOR", "Scale")):
        a = N.new("GeometryNodeInputNamedAttribute")
        a.data_type = kind
        a.inputs["Name"].default_value = name
        L.new(a.outputs["Attribute"], on.inputs[to])
    lean = N.new("GeometryNodeInputNamedAttribute")                   # a boom's section stands turned: x, y, z in radians
    lean.data_type = "FLOAT_VECTOR"
    lean.inputs["Name"].default_value = "lean"
    L.new(lean.outputs["Attribute"], on.inputs["Rotation"])
    L.new(on.outputs[0], N.new("NodeGroupOutput").inputs[0])
    for i, nd in enumerate(N):
        nd.location = (200 * i, 0)
    ng["fr_version"] = VERSION
    return ng


def library(sp, key: str, split: bool, there=()) -> dict:
    """What ``vehicles._library`` answers for a vehicle put together: {"near", "light", "distant", "far"}, in parts {"near:<part>", "light:<part>", …} – without
    what is ``there`` already."""
    from . import vehicles as B
    d = SP.design_of(sp)
    lay = d.frame.layout(sp)
    drawn = d.frame.drawn(sp, split)
    w = assembly.put_together(drawn.pieces(), lay.axle_list(), lay.size(), *d.frame.limits, B._folder(), split)
    out, title = _levels(w, ("near", "light", "distant"), split, d.title, there=there), d.title
    if not split and "far" not in there:
        out["far"] = bpy.data.objects.new(f"FR {title} far", _far(f"FR {title} far", w))
    if split and hasattr(drawn, "hinges"):                              # the hinges of a machine's moving parts
        w.meta["doors"] = {**drawn.hinges(), **w.meta["doors"]}
    return _named(out, key, w.meta)


def _named(out, key, meta) -> dict:
    from . import vehicles as B
    meta = json.dumps(meta)
    for level, ob in out.items():
        ob[B.SHAPE] = ob.data[B.SHAPE] = key
        ob[B.PART + "_level"], ob["fr_vehicle_meta"] = level, meta
    return out


def full_library(sp, key: str, split: bool, lib: dict) -> dict:
    """The same vehicle at the level "Full" (task 1017a), beside its other levels ``lib``: {"full", "carry"}, in parts {"full:<part>", "carry:<part>", …}.
    ``carry`` = what the vehicle's own object holds then: the light shape as ever, with the lamps only Full has (none: there is no ``carry``)."""
    from . import vehicles as B
    d = SP.design_of(sp)
    lay = d.frame.layout(sp)
    w = assembly.put_together(modular.pieces_at(d.frame.drawn(sp, split), modular.FULL), lay.axle_list(), lay.size(), *d.frame.limits, B._folder(), split, modular.FULL)
    out = {k.replace("near", "full", 1): o for k, o in _levels(w, ("near",), split, d.title, "full").items()}
    for node in w.rows:
        base = lib.get("light:" + node) or lib.get("near:" + node) if split else lib["far"]
        if base is not None and [q.name for q in lamps.lamps_of(base)] == [q.name for q in w.lamps[node]]:
            continue
        name = f"carry:{node}" if split else "carry"
        me = base.data.copy() if base is not None else bpy.data.meshes.new(f"FR {d.title} {name}")          # (a part only Full has: nothing of it shows from far away)
        me.name = f"FR {d.title} {name}"
        lamps._store(me, w.lamps[node]) if w.lamps[node] else None
        out[name] = bpy.data.objects.new(me.name, me)
        me[CARRY] = name
    for k, ob in out.items():
        if k.startswith("full"):
            ob[CARRY] = json.dumps([n for n in out if n.startswith("carry")])
            # Keep the lamp carrier with its Full shape on save. The truck itself uses only the carrier's mesh.
            carrier = k.replace("full", "carry", 1)
            if carrier in out:
                ob[CARRY + "_object"] = out[carrier]
    return _named(out, key, w.meta)


CARRY = "fr_vehicle_carry"             # on a mesh with the lamps only Full has: its name in the library; on the shapes of Full: all of them


def carried(key: str, lib: dict) -> dict:
    """The ``carry`` objects of a library that lost them: a project keeps only what is in use, and in use are their meshes, on the vehicles themselves."""
    from . import vehicles as B
    first = next((o for k, o in lib.items() if k.startswith("full")), None)
    out = {}
    for n in json.loads(first.get(CARRY, "[]")) if first is not None else ():
        me = None if n in lib else next((m for m in bpy.data.meshes if m.get(CARRY) == n and m.get(B.SHAPE) == key and m.library is None), None)
        if me is not None:
            out[n] = bpy.data.objects.new(me.name, me)
    return _named(out, key, json.loads(first["fr_vehicle_meta"])) if out else {}


def _levels(w, levels, split: bool, title: str, called: str = "", there=()) -> dict:
    """The combinations of a vehicle put together, in no scene yet: {"near:<part>": object, …}. ``called`` = the level's name in the project."""
    from . import vehicles as B
    have = {(o[PIECE], o[B.PART + "_level"]): o for o in bpy.data.objects if PIECE in o and o.library is None}
    out = {}
    for node, rows in w.rows.items():
        for level in levels:
            if (f"{level}:{node}" if split else level) in there:
                continue
            got = []
            for r in rows:
                s = w.shapes[r.shape]
                tag = f"{level}:{r.part}" if r.part else level
                if tag in s.data:
                    got.append((letters(r.shape, split, r.part), r, _piece(have, s, r.part, level, tag, split)))
            if got:
                name = f"{level}:{node}" if split else level
                out[name] = _combination(f"FR {title} {name.replace(level, called or level, 1)}", got)
                lamps._store(out[name].data, w.lamps[node]) if w.lamps[node] else None
    return out


def _piece(have, s, part, level, tag, split):
    from . import vehicles as B
    key = (letters(s.key, split, part), level)
    ob = have.get(key)
    if ob is None:
        name = f"FR {key[0]} {s.label} {level}"
        me = B._mesh(name, s.data[tag], s.data["meta"]["names"][tag], assembly.lamps_in(s, part), s.data["meta"]["pivots"].get(part) if part not in ("", "body") else None)
        ob = have[key] = bpy.data.objects.new(name, me)
        ob[PIECE], ob[B.PART + "_level"] = key[0], level
        if part == ("cab" if s.data["meta"].get("springs") else "body") or not part:
            ob["fr_vehicle_of"] = s.key
    return ob


def _turned(rot) -> Matrix:
    return Matrix([rot[0:3], rot[3:6], rot[6:9]])


def _combination(name, got):
    """The points of one level, and the collection of their shapes."""
    order = sorted({o.name: o for _k, _r, o in got}.items())
    at = {o: i for i, (_n, o) in enumerate(order)}
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(got))
    me.vertices.foreach_set("co", np.array([r.at for _k, r, _o in got], "f4").ravel())
    me.attributes.new("idx", "INT", "POINT").data.foreach_set("value", np.array([at[o] for _k, _r, o in got], "i4"))
    turn = np.array([(*r.turn, 1) for _k, r, _o in got], "f4")
    for n, a in (("turn", turn), ("fr_v_sg", turn - 1), ("fr_v_at", np.array([r.rest_at for _k, r, _o in got], "f4"))):
        me.attributes.new(n, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
    if any(r.rot for _k, r, _o in got):
        lean = [_turned(r.rot).to_euler("XYZ") if r.rot else (0.0, 0.0, 0.0) for _k, r, _o in got]
        me.attributes.new("lean", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(lean, "f4").ravel())
    for i in range(4) if any(r.says for _k, r, _o in got) else ():        # what is written on this one thing (``core/vehicles/words.py``)
        a = np.array([r.says[i] if r.says else (0.0, 0.0, 0.0) for _k, r, _o in got], "f4")
        me.attributes.new(f"fr_v_z{i + 1}", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a.ravel())
    me.attributes.new("fr_lamp_n0", "FLOAT", "POINT").data.foreach_set("value", np.array([r.first for _k, r, _o in got], "f4"))
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob[ROWS] = json.dumps([[k, r.at, r.turn, r.first, *((r.rot,) if r.rot else ())] for k, r, _o in got])
    letter = "".join(sorted({k for k, _r, _o in got}))
    cname = "FR shapes " + hashlib.sha256(f"{letter}|{got[0][2]['fr_vehicle_part_level']}".encode()).hexdigest()[:16]
    col = bpy.data.collections.get(cname)
    if col is None or col.library is not None or len(col.objects) != len(order):       # (somebody deleted its shapes)
        col = bpy.data.collections.new(cname)
        for _n, o in order:
            col.objects.link(o)
    mod = ob.modifiers.new(GROUP, "NODES")
    mod.node_group = node_group()
    it = next(i for i in mod.node_group.interface.items_tree if i.name == "Shapes")
    getattr(mod.properties.inputs, it.identifier).value = col
    return ob


def _far(name, w):
    """The far shape: one mesh with the vehicle's lamps, each part under its own small picture (shared)."""
    from . import build, vehicles as B
    f = w.far
    n, k = len(f["V"]), len(f["lamp_T"])
    V = np.concatenate([f["V"], f["lamp_V"]]).astype("f4")
    T = np.concatenate([np.arange(n).reshape(-1, 3), f["lamp_T"] + n]).astype("i4")
    me = build._new_mesh(name, V, np.concatenate([f["N"], np.tile([0, 0, 1.0], (len(f["lamp_V"]), 1))]), T)
    me.materials.clear()
    for key in f["keys"]:
        s = w.shapes[key]
        mname = f"FR {letters(key, False, '')} far"
        m = bpy.data.materials.get(mname)
        me.materials.append(m if m is not None and m.library is None else B._far_material(mname, s.data["far"]["colour"], s.data["far"]["mask"]))
    me.polygons.foreach_set("material_index", np.concatenate([f["slot"], np.zeros(k, "i4")]).astype("i4"))
    uv = np.concatenate([f["uv"], np.zeros((len(f["lamp_V"]), 2))]).astype("f4")
    me.uv_layers.new(name="far").data.foreach_set("uv", uv[T.ravel()].ravel())
    B._attribute(me, "rest", "FLOAT_VECTOR", "POINT", V)
    B._attribute(me, "spray", "FLOAT", "POINT", np.zeros(len(V)))
    B._dress(me, [""] * (n // 3) + [f"{f['names'][i - 1]}:face" for i in f["lamp"].tolist()], w.lamps["body"])
    lamps._store(me, w.lamps["body"])                                  # (also when none of them shows from far away)
    return me


def places(combination) -> list:
    """[(shape, 4 x 4 in the combination's own coordinates)] of its pieces, one that leans or steers turned as it is shown."""
    out = []
    for key, at, turn, _first, *rot in json.loads(combination.get(ROWS, "[]")):
        P = np.diag([turn[0], turn[1], 1.0, 1.0])
        if rot:
            P[:3, :3] = np.array(_turned(rot[0])) @ P[:3, :3]
        P[:3, 3] = at
        out.append((key, P))
    return out


def stands_at(ob, matrix, combination, root) -> bool:
    """Is the shared shape ``ob``, met at ``matrix``, one of those of ``combination`` where ``root`` stands?"""
    M = np.array(root.matrix_world)
    return any(key == ob[PIECE] and np.allclose(M @ P, matrix, atol=1e-3) for key, P in places(combination))


def of_key(key: str):
    """The near shape made from this key, in the project."""
    return next((o for o in bpy.data.objects if o.get("fr_vehicle_of") == key and o["fr_vehicle_part_level"] == "near" and o.library is None), None)


def tidy() -> None:
    """Take the shapes and collections no combination uses any more out of the project."""
    used = {row[0] for o in bpy.data.objects if ROWS in o for row in json.loads(o[ROWS])}
    cols = [c for c in bpy.data.collections if c.name.startswith("FR shapes ") and c.library is None]
    shown = {getattr(m.properties.inputs, i.identifier).value for o in bpy.data.objects if ROWS in o for m in o.modifiers if m.node_group is not None and m.node_group.name.startswith(GROUP)
             for i in m.node_group.interface.items_tree if i.name == "Shapes"}
    cols = [c for c in cols if c not in shown]
    gone = [o for o in bpy.data.objects if PIECE in o and o[PIECE] not in used and o.library is None]
    meshes = {o.data for o in gone}
    if cols:
        bpy.data.batch_remove(cols)
    if gone:
        bpy.data.batch_remove(gone)
        bpy.data.batch_remove([m for m in meshes if m.users == 0])
