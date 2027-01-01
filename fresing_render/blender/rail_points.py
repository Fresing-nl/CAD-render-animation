"""What moves on railway tracks (task 0904d): the blades of turnouts with their rods, hand levers and lanterns, derailers, turntables and
traversers. The numbers: ``core/rail_inlay.py``; the still parts: ``rails.py``. Notes: ``tasks/0904/POINTS-API.md``.

- **One object per drive** (tag ``MOVE`` | turnout | drive; a double slip has two). Its property ``AT`` says how it stands: blades and
  derailers 0 … 1, a turntable radians, a traverser metres, both from its first track. Key that property and it moves; a driver
  hands it to a node group (blades) or to the object's own place (bridges). **No Python while a film plays or renders.**
- ``joint(scene, id, drive)`` makes one of the app's own joints of it – then the time line's "Move joint" step, limits and couplings work
  as for any machine –: a turnout is a slide of 0 – 100 mm that reads as 0 – 100 %, a turntable a rotation, a traverser a slide.
- What stands on a bridge moves with it when it is parented to its object (``carry``).
- How a turnout stands when nothing is keyed comes from the net (``Points.set``).
"""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix

from . import maker_scatter as MS
from ..core import rail_meet as RM

MOVE = "move"
AT = "fr_rail_at"                 # on the object: how it stands
SET = "fr_rail_set"               # … and as the net said last: only a change there moves it
GROUP = "FR rail moves"
GROUP_VERSION = 1
GO, PIN, TURN = "fr_ra_go", "fr_ra_pin", "fr_ra_about"
ROUND = 6.4                       # rad a turntable may turn on past its first and last track
FULL = 0.1                        # m of a turnout's joint from one side to the other: 100 mm = 100 %


# ---------------------------------------------------------------------------------------------------- finding

def tag(node: str, drive: int = 0) -> str:
    return f"{MOVE}|{node}|{drive}"


def objects(scene) -> dict:
    """{(turnout, drive): object}."""
    from . import rails
    out = {}
    for k, ob in rails._objects(rails.collection(scene)).items():
        if k.startswith(MOVE + "|"):
            _m, node, drive = k.split("|")
            out[node, int(drive)] = ob
    return out


def find(scene, node: str, drive: int = 0):
    ob = objects(scene).get((node, drive))
    if ob is None:
        raise KeyError(f"Nothing moves at '{node}'")
    return ob


def is_bridge(ob) -> bool:
    return bool(ob.get("fr_rail_bridge"))


def places(ob) -> list:
    """A bridge's places, track by track (rad or m); blades: 0 and 1."""
    return [float(v) for v in ob.get("fr_rail_where", (0.0, 1.0))]


# ---------------------------------------------------------------------------------------------------- the node group

def group():
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == GROUP_VERSION:
        return ng
    ng = MS._rebuild(GROUP)
    MS._sock(ng, "Geometry", "INPUT", "NodeSocketGeometry", None)
    MS._sock(ng, "At", "INPUT", "NodeSocketFloat", 0.0)
    MS._sock(ng, "Geometry", "OUTPUT", "NodeSocketGeometry")
    T = MS._Tree(ng)
    G, out = T.n("NodeGroupInput").outputs, T.n("NodeGroupOutput")
    pos, turn = T.out(T.n("GeometryNodeInputPosition")), T.attr(TURN, "FLOAT_VECTOR")
    a = T.math("MULTIPLY", T.out(T.n("ShaderNodeVectorMath", {0: turn}, operation="LENGTH"), "Value"), G["At"])
    r = T.out(T.n("ShaderNodeVectorRotate", {"Vector": pos, "Center": T.attr(PIN, "FLOAT_VECTOR"), "Axis": turn, "Angle": a}, rotation_type="AXIS_ANGLE"))
    go = T.n("ShaderNodeVectorMath", {0: T.attr(GO, "FLOAT_VECTOR")}, operation="SCALE")
    T.L.new(G["At"], go.inputs["Scale"])
    p = T.out(T.n("ShaderNodeVectorMath", {0: r, 1: T.out(go, "Vector")}, operation="ADD"), "Vector")
    sp = T.n("GeometryNodeSetPosition", {"Geometry": G["Geometry"], "Position": p})
    T.L.new(sp.outputs[0], out.inputs[0])
    ng["fr_version"] = GROUP_VERSION
    return ng


def _path(m) -> str:
    return f'modifiers["{m.name}"].properties.inputs.{MS._input_id(m, "At")}.value'


def _drive(owner, path: str, index: int, ob, prop: str, scale: float = 1.0, more: float = 0.0) -> None:
    """``path`` of ``owner`` = ``prop`` of ``ob`` * ``scale`` + ``more``. No Python, no expression: works with scripts off."""
    ad = owner.animation_data
    fc = (ad.drivers.find(path, index=index) if index >= 0 else ad.drivers.find(path)) if ad is not None else None
    if fc is None:
        fc = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
    d = fc.driver
    d.type = "AVERAGE"
    v = d.variables[0] if d.variables else d.variables.new()
    v.name, v.type = "v", "SINGLE_PROP"
    v.targets[0].id_type = "OBJECT"
    if v.targets[0].id is not ob:
        v.targets[0].id = ob
    v.targets[0].data_path = f'["{prop}"]'
    while len(fc.modifiers):
        fc.modifiers.remove(fc.modifiers[0])
    while len(fc.keyframe_points):
        fc.keyframe_points.remove(fc.keyframe_points[0])
    if scale != 1.0 or more != 0.0:
        g = fc.modifiers.new("GENERATOR")
        g.mode = "POLYNOMIAL"
        g.coefficients = (more, scale)


# ---------------------------------------------------------------------------------------------------- drawn

def _new(coll, name: str, t: str):
    from . import rails
    me = bpy.data.meshes.new(name)
    ob = bpy.data.objects.new(name, me)
    ob[rails.TAG] = t
    ob.hide_select = True
    rails._materials(me)
    coll.objects.link(ob)
    ob[AT] = 0.0
    return ob


def _slide(ob, lo: float, hi: float) -> None:
    ui = ob.id_properties_ui(AT)
    ui.update(min=min(lo, hi), max=max(lo, hi), soft_min=min(lo, hi), soft_max=max(lo, hi), description="How it stands")


def _bridge_matrix(q) -> Matrix:
    m = Matrix([list(map(float, r)) for r in q["frame"]]).to_4x4()
    m.translation = [float(v) for v in q["at"]]
    return m


def update(scene, coll, w, moving: dict, looks, new: bool) -> tuple:
    """Every moving thing drawn again where it changed: (how many written, whether all are there). ``rails.update`` calls it."""
    from . import rails
    have = {k: ob for k, ob in rails._objects(coll).items() if k.startswith(MOVE + "|")}
    n, all_there, keep = 0, True, set()
    for (node, drive), q in moving.items():
        t = tag(node, drive)
        keep.add(t)
        ob = have.get(t)
        if ob is None:
            if not new:
                all_there = False
                continue
            word = {"table": "turntable", "traverser": "traverser"}.get(q.get("bridge"), "turnout")
            ob = _new(coll, f"FR {word} {node}" + (f" {drive + 1}" if drive else ""), t)
        if new:
            rails._more_materials(ob.data)
        a = dict(q["shape"])
        d = rails._digest({**a, "go": q["go"], "pin": q["pin"], "turn": q["turn"], "place": q["place"]})
        if ob.get(rails.KEY) != d or not len(ob.data.vertices):
            rails._fill_mesh(ob.data, {**a, "place": np.asarray(q["place"], np.float32), "sink": np.zeros(len(a["co"]), np.float32)})
            if not q.get("bridge"):
                for name, v in ((GO, q["go"]), (PIN, q["pin"]), (TURN, q["turn"])):
                    rails._attr(ob.data, name, "FLOAT_VECTOR").data.foreach_set("vector", np.asarray(v, np.float32).ravel())
            ob[rails.KEY] = d
            n += 1
        rails._dress(ob, looks(w.tracks[q["track"]]))
        _bridge(scene, ob, node, q, w, new) if q.get("bridge") else _blades(scene, ob, node, drive, q, w, new)
    if new:
        gone = [ob for t, ob in have.items() if t not in keep]
        if gone:
            _forget(scene, gone)
    return n, all_there


def _stands(w, node: str, drive: int) -> float:
    s = w.net.point(node).set
    return float(s[drive]) if drive < len(s) else 0.0


def _as_the_net(ob, value: float) -> None:
    """The net's word counts when it is a new one: a key or a hand on the slider stays."""
    if ob.get(SET) != value:
        ob[SET] = value
        _write(ob, value)


def _blades(scene, ob, node, drive, q, w, new) -> None:
    at = tuple(float(v) for v in q["at"])
    if tuple(ob.location) != tuple(np.float32(at)):
        ob.location = at
    _as_the_net(ob, _stands(w, node, drive))
    if new:
        m = ob.modifiers.get(GROUP)
        if m is None:
            m = ob.modifiers.new(GROUP, "NODES")
            m.node_group = group()
            _slide(ob, 0.0, 1.0)
            _lead(scene, ob)


def _bridge(scene, ob, node, q, w, new) -> None:
    where = [float(v) for v in q["where"]]
    ob["fr_rail_bridge"] = q["bridge"]
    if list(ob.get("fr_rail_where", ())) != where:
        ob["fr_rail_where"] = where
        _slide(ob, min(where) - (ROUND if q["bridge"] == "table" else 0.0), max(where) + (ROUND if q["bridge"] == "table" else 0.0))
    M = [v for r in _bridge_matrix(q) for v in r]
    if new and ("fr_rail_base" not in ob or not np.allclose(ob["fr_rail_base"], M, atol=1e-5)):
        ob["fr_rail_base"] = M
        ob.matrix_basis = _base(ob)
        _lead(scene, ob)
    _as_the_net(ob, where[min(int(q["stand"]), len(where) - 1)])


def _base(ob) -> Matrix:
    """A bridge's place at its first track."""
    return Matrix([list(ob["fr_rail_base"])[i:i + 4] for i in range(0, 16, 4)])


def _lead(scene, ob) -> None:
    """What moves it: its own property, or its joint's value when it has one."""
    from . import joints as J
    j = joint_of(scene, ob)
    who, prop, k = (ob, AT, 1.0) if j is None else (j.motion, J.VALUE, 1.0 / _full(ob))
    if not is_bridge(ob):
        _drive(ob, _path(ob.modifiers[GROUP]), -1, who, prop, k)
    elif ob["fr_rail_bridge"] == "table":
        _drive(ob, "rotation_euler", 2, who, prop, k, float(_base(ob).to_euler().z))
    else:
        M = _base(ob)
        for i in (0, 1):
            _drive(ob, "location", i, who, prop, k * float(M.col[1][i]), float(M.translation[i]))


def _forget(scene, obs) -> None:
    from . import joints as J
    from . import maker_terrain as MT
    for ob in obs:
        j = joint_of(scene, ob)
        if j is not None:
            J.remove(scene, j)
    MT._remove_objects(obs)


def let_go(scene) -> None:
    """All tracks are taken away: the joints of their turnouts go first."""
    from . import joints as J
    for ob in objects(scene).values():
        j = joint_of(scene, ob)
        if j is not None:
            J.remove(scene, j)


# ---------------------------------------------------------------------------------------------------- how it stands

def joint_of(scene, ob):
    """The app's joint of a moving thing, or None."""
    from . import joints as J
    name = ob.get("fr_rail_joint")
    return J.find(scene, name) if name and hasattr(scene, "fresing") else None


def _write(ob, value: float) -> None:
    ob[AT] = float(value)
    ob.update_tag(refresh={"OBJECT", "DATA"})
    scene = next((s for s in bpy.data.scenes if ob.name in s.objects), None)
    j = joint_of(scene, ob) if scene is not None else None
    if j is not None:
        from . import joints as J
        J.set_value(j, value * _full(ob))


def _full(ob) -> float:
    return 1.0 if is_bridge(ob) else FULL


def value(scene, node: str, drive: int = 0) -> float:
    """How it stands at the current frame."""
    from . import joints as J
    ob = find(scene, node, drive)
    j = joint_of(scene, ob)
    return J.get_value(j) / _full(ob) if j is not None else float(ob[AT])


def stand(scene) -> dict:
    """{(turnout, drive): how it stands now} – what a ride needs to begin with: 0 or 1, a bridge the number of the track it lies nearest to
    (either end of it)."""
    out = {}
    for k, ob in objects(scene).items():
        v = value(scene, *k)
        if is_bridge(ob):
            off = np.array(places(ob)) - v
            v = int(np.argmin(np.abs(off - np.pi * np.round(off / np.pi) if ob["fr_rail_bridge"] == "table" else off)))
        out[k] = v if is_bridge(ob) else int(round(v))
    return out


def set_at(scene, node: str, drive: int = 0, at: float = 0.0) -> None:
    """It stands so from now on (where nothing is keyed)."""
    _write(find(scene, node, drive), at)


def carry(scene, node: str, obs) -> None:
    """These objects stand on a turntable or traverser and move with it."""
    ob = find(scene, node)
    if not is_bridge(ob):
        raise ValueError(f"'{node}' carries nothing")
    bpy.context.view_layer.update()
    for o in obs:
        M = o.matrix_world.copy()
        o.parent = ob
        o.matrix_parent_inverse = ob.matrix_world.inverted()
        o.matrix_world = M


# ---------------------------------------------------------------------------------------------------- on the time line

def _curve(ob, prop: str):
    """The keyed curve of a property, or None."""
    ad = ob.animation_data
    act = ad.action if ad is not None else None
    if act is None:
        return None
    want = f'["{prop}"]'
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    if fc.data_path == want:
                        return fc
    return None


def key(scene, node: str, drive: int, keys, clear: bool = True) -> int:
    """Keys on the time line: ``keys`` = [(frame, position)], straight lines between them, or [(frame, position, how it goes on from there)]
    (``core/rail_meet``: ``LINE``, ``SOFT``, ``HOLD``); ``clear``: those it had go. On its joint when it has one. How many were written."""
    ob = find(scene, node, drive)
    j = joint_of(scene, ob)
    from . import joints as J
    who, prop, k = (j.motion, J.VALUE, _full(ob)) if j is not None else (ob, AT, 1.0)
    fc = _curve(who, prop)
    if clear and fc is not None:
        fc.keyframe_points.clear()
    keys = sorted(((float(f), float(v) * k, *(how or (RM.LINE,))) for f, v, *how in keys), key=lambda q: q[0])
    if not keys:
        return 0
    if fc is None:
        who[prop] = keys[0][1]
        who.keyframe_insert(f'["{prop}"]', frame=keys[0][0])
        fc = _curve(who, prop)
        fc.keyframe_points.clear()
    n = len(fc.keyframe_points)
    fc.keyframe_points.add(len(keys))
    new = list(fc.keyframe_points)[n:]
    for i, (p, (f, v, how)) in enumerate(zip(new, keys)):
        p.co, p.interpolation = (f, v), {RM.LINE: "LINEAR", RM.HOLD: "CONSTANT", RM.SOFT: "BEZIER"}[how]
        # flat handles a third of the way: just the curve a train on a turntable is driven with (``rail_drive.Move.share``)
        before, after = (keys[max(i - 1, 0)][0], keys[min(i + 1, len(keys) - 1)][0])
        p.handle_left_type = p.handle_right_type = "FREE"
        p.handle_left, p.handle_right = (f - (f - before) / 3.0, v), (f + (after - f) / 3.0, v)
    fc.update()
    who.update_tag(refresh={"OBJECT", "DATA"})
    return len(keys)


BEFORE = "fr_rail_before_drive"    # the position before Build, put back at Stop


def clear_ride(scene) -> None:
    for ob in objects(scene).values():
        if BEFORE in ob:
            _write(ob, ob[BEFORE])
            del ob[BEFORE]


def ride_keys(scene, trips, *, building: bool = False) -> list:
    """What the trains' trips ask of the turnouts, turntables and traversers, as keys; the keys these had go, the others stay as they are.
    ``trips`` = [(ride, second of it -> frame)]: **all trains of the film at once** – one trip alone does not know that another train still
    stands on the blades. Returns what the user should know, in words (two trains in the same place)."""
    from . import rails
    w, have = rails.worked(scene), objects(scene)
    if w is None:
        return []
    keys, words = RM.together(w, trips, {node: places(ob) for (node, _d), ob in have.items() if is_bridge(ob)})
    for (node, drive), rows in keys.items():
        if (node, drive) in have:
            if building:
                # The Build owns these keys. Keep a hand-keyed action for Stop, also on a joint.
                from . import animation
                ob = have[node, drive]
                j = joint_of(scene, ob)
                ob[BEFORE] = value(scene, node, drive)
                animation._channelbag(j.motion if j is not None else ob, "OBJECT")
            key(scene, node, drive, rows)
    return words


def joint(scene, node: str, drive: int = 0):
    """One of the app's own joints for it (made once): the time line's "Move joint" step moves it. A turnout: 0 – 100 mm = 0 – 100 %."""
    from . import joints as J
    ob = find(scene, node, drive)
    j = joint_of(scene, ob)
    if j is not None:
        return j
    now, turn = float(ob[AT]), ob.get("fr_rail_bridge") == "table"
    M = _base(ob) if is_bridge(ob) else ob.matrix_basis.copy()
    word = {"table": "Turntable", "traverser": "Traverser"}.get(ob.get("fr_rail_bridge"), "Turnout")
    bpy.context.view_layer.update()
    # it moves no part of the model: it sits on the thing, whose own driver reads its value
    j = J.create(scene, "ROTATE" if turn else "SLIDE", [], M.translation, M.col[2 if turn else 1].to_3d(), f"{word} {node}" + (f" {drive + 1}" if drive else ""),
                 base=ob, stack=False, allow_empty=True)
    ob["fr_rail_joint"] = j.name
    _lead(scene, ob)
    lo, hi = (min(places(ob)), max(places(ob))) if is_bridge(ob) else (0.0, FULL)
    if turn:
        lo, hi = lo - ROUND, hi + ROUND
    j.use_limits = True
    if j.kind == "ROTATE":
        j.rot_min, j.rot_max = lo, hi
    else:
        j.slide_min, j.slide_max = lo, hi
    J.apply_limits(j)
    J.set_value(j, now * _full(ob))
    bpy.context.view_layer.update()
    return j
