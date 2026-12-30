"""A boat or ship put together from modules, in the project (task 0890a; ``core/boats/ship_frame.py`` says what stands where).

``wanted`` = her objects: one per module, one per part that moves (about its own hinge), one per sort of repeated thing. A module's shape is one mesh per
level, shared by every ship that has the same one. A rail, a window, a container is one mesh in no scene; an object of points shows it wherever it stands.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

import bpy
import numpy as np

from ..core.boats import bake, pose
from ..core.lamps import Lamp

SHAPE = "fr_boat_shape"             # on a shared mesh, and on the object of a repeated shape: its key
GROUP = "FR boat units"
FOLLOW = "FR follow"                 # the constraints of a part that follows another
VERSION = 1


@dataclass
class Want:
    """An object a boat needs: its name among her parts, its mesh, its place on her, the part it rides on ("" = her empty)."""
    part: str
    mesh: object
    at: tuple = (0.0, 0.0, 0.0)
    on: str = ""
    unit: object = None             # the repeated shape its points show
    move: dict = field(default_factory=dict)
    turn: object = None             # the axes its mesh is drawn in (what aims at another part: its y points there)
    to: str = ""                    # the part it follows (``model.Move``)
    reach: tuple = ()               # where that one's zero is at rest


def wanted(lay, level: str, folder: str = "") -> list:
    """Her objects at this level, each after the one it rides on."""
    from ..core.boats import ship_frame as F
    if level == "far":
        got = bake.far_piece(lay)
        return [Want("body", _mesh(f"far|{json.dumps(lay.sp, sort_keys=True)}|{bake.CODE}", "body", got, 0))]
    pieces = lay.pieces()
    more = F.share(pieces, level, lambda p, q: sum(len(a["T"]) for n, a in bake.piece(p, level, q, folder).items() if n != "meta"), lay.type.whole)
    out, names, many = [], {"body"}, {}
    for p in sorted(pieces, key=lambda q: q.module.role != "hull"):       # the hull first: everything rides on it
        got = bake.piece(p, level, more, folder)
        meta = got["meta"]
        key = f"{bake.CODE}|{p.key}|{p.turn}|{level}|{more}"
        body = "body" if not out else F.new_names([p.module.id], names)[p.module.id]
        node = {"body": body, **F.new_names(sorted(meta["moves"]), names)}
        if "body" in got or body == "body":
            out.append(Want(body, _mesh(key, "body", got, (0, 0, 0)), p.at, "body" if body != "body" else ""))
        todo = dict(meta["moves"])
        while todo:                                                        # a part after the one it rides on
            for n in [n for n, q in todo.items() if q["on"] not in todo]:
                q = todo.pop(n)
                R = pose.frame(q["at"], meta["moves"][q["to"]]["at"]) if q["how"] in ("aim", "reach") else None
                out.append(Want(node[n], _mesh(key, n, got, q["at"], R) if n in got else None, tuple(a + b for a, b in zip(p.at, q["at"])), node[q["on"]] if q["on"] in meta["moves"] else "body", move=q, turn=R, to=node.get(q["to"], "") if q["to"] else "", reach=tuple(a + b for a, b in zip(p.at, meta["moves"][q["to"]]["at"])) if q["to"] else ()))
        for i, own, P in meta["many"]:
            many.setdefault((i, json.dumps(own, sort_keys=True)), []).append(np.array(P, float).reshape(-1, 4) + [*p.at, 0])
    for (i, own), P in sorted(many.items()):
        shape = _unit(i, json.loads(own), level, folder)
        if shape is not None:
            out.append(Want(f"many {i} {hashlib.sha256(own.encode()).hexdigest()[:4]}", _points(f"FR boat {i}", np.concatenate(P)), (0, 0, 0), "body", shape))
    return out


def follow(ob, w: Want, made: dict) -> None:
    """What follows by itself (``core/boats/pose.py`` has the same sums) does so by plain constraints: they work in every render, without a script."""
    for c in [c for c in ob.constraints if c.name.startswith(FOLLOW)]:
        ob.constraints.remove(c)
    if not w.to:
        return
    to, how = made[w.to], w.move["how"]

    def add(kind, **own):
        c = ob.constraints.new(kind)
        c.name, c.target = FOLLOW, to
        for k, v in own.items():
            setattr(c, k, v)
    if how == "plumb":
        add("COPY_ROTATION")
    elif how == "aim":
        add("DAMPED_TRACK", track_axis="TRACK_Y")
    elif how == "reach":
        add("STRETCH_TO", rest_length=float(np.linalg.norm(np.subtract(w.reach, w.at))), volume="NO_VOLUME", keep_axis="SWING_Y")
    elif how == "under":
        own = {"owner_space": "CUSTOM", "target_space": "CUSTOM", "space_object": made[w.on]}
        add("COPY_LOCATION", use_z=False, **own)
        add("FLOOR", floor_location="FLOOR_NEGATIVE_Z", offset=-float(w.move["gap"]), **own)


def _letters(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()[:16]


def _mesh(key: str, node: str, got: dict, at, turn=None):
    """The shared mesh of one part of a shape, made when the project has none yet."""
    from . import boats
    key = f"{boats.VERSION}|{key}|{node}"
    name = "FR boat " + _letters(key)
    me = bpy.data.meshes.get(name)
    if me is not None and me.library is None and me.get(SHAPE) == key:
        return me
    if node not in got:
        me = bpy.data.meshes.new(name)
    else:
        lamps = [Lamp(**{k: tuple(v) if isinstance(v, list) else v for k, v in q.items()}) for q in got["meta"]["lamps"]]
        me = boats.mesh_of(name, got[node], got["meta"]["names"][node], lamps, at or (0, 0, 0), turn)
    me[SHAPE] = key
    return me


def _unit(i: str, own: dict, level: str, folder: str):
    """The object of a repeated shape (in no scene); None = nothing of it shows at this level."""
    from ..core.boats import ship_frame as F
    p = F.unit(i, own)
    key = f"unit|{bake.CODE}|{p.key}|{level}"
    name = f"FR {p.module.label} {_letters(key)}"
    ob = bpy.data.objects.get(name)
    if ob is not None and ob.library is None and ob.get(SHAPE) == key:
        return ob
    got = bake.piece(p, level, 1.0, folder)
    if "body" not in got:
        return None
    ob = bpy.data.objects.new(name, _mesh(key, "body", got, (0, 0, 0)))
    ob[SHAPE] = key
    return ob


def _points(name: str, P):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P))
    me.vertices.foreach_set("co", P[:, :3].astype("f4").ravel())
    turn = np.zeros((len(P), 3), "f4")
    turn[:, 2] = P[:, 3]
    me.attributes.new("turn", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", turn.ravel())
    me.update()
    return me


def node_group():
    """"FR boat units": one shape on every point, turned by its ``turn``."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.library is None and ng.get("fr_version") == VERSION:
        return ng
    if ng is None or ng.library is not None:
        ng = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Shape", in_out="INPUT", socket_type="NodeSocketObject")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links
    gi, oi, on, a = N.new("NodeGroupInput"), N.new("GeometryNodeObjectInfo"), N.new("GeometryNodeInstanceOnPoints"), N.new("GeometryNodeInputNamedAttribute")
    oi.inputs["As Instance"].default_value = True
    a.data_type = "FLOAT_VECTOR"
    a.inputs["Name"].default_value = "turn"
    L.new(gi.outputs["Shape"], oi.inputs["Object"])
    L.new(gi.outputs["Geometry"], on.inputs["Points"])
    L.new(oi.outputs["Geometry"], on.inputs["Instance"])
    L.new(a.outputs["Attribute"], on.inputs["Rotation"])
    L.new(on.outputs[0], N.new("NodeGroupOutput").inputs[0])
    for i, nd in enumerate(N):
        nd.location = (200 * i, 0)
    ng["fr_version"] = VERSION
    return ng


def show(ob, unit) -> None:
    """The points of ``ob`` show this repeated shape."""
    mod = ob.modifiers.get(GROUP) or ob.modifiers.new(GROUP, "NODES")
    mod.node_group = node_group()
    it = next(i for i in mod.node_group.interface.items_tree if i.name == "Shape")
    getattr(mod.properties.inputs, it.identifier).value = unit


def shown(ob):
    """The repeated shape the points of ``ob`` show, or None."""
    mod = ob.modifiers.get(GROUP)
    if mod is None or mod.node_group is None:
        return None
    it = next(i for i in mod.node_group.interface.items_tree if i.name == "Shape")
    return getattr(mod.properties.inputs, it.identifier).value


def tidy() -> None:
    """Take the shapes no boat uses any more out of the project."""
    used = {shown(o) for o in bpy.data.objects if o.modifiers.get(GROUP) is not None}
    gone = [o for o in bpy.data.objects if SHAPE in o and o.library is None and o not in used]
    if gone:
        bpy.data.batch_remove(gone)
    gone = [m for m in bpy.data.meshes if m.users == 0 and SHAPE in m and m.library is None]
    if gone:
        bpy.data.batch_remove(gone)

