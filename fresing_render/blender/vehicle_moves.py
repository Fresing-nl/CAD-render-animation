"""Ready moves of a vehicle (tasks 0888f, 0884j): what its parts can do as joints, a lead motion per move, and ready sequences of steps.

``set_up(scene, root)`` makes them from ``core/vehicle_moves.py``: a joint per hinge and per thing the kind adds (a bus kneels and bends), and a **lead
motion** per move ("City bus: Front door") – a slider, a ▶ and a step in 6 Animation like any other. ``stop_here`` puts a whole stop on the time
line: ordinary Lead motion steps, each to be moved, changed or deleted afterwards. Nothing runs in Python while it plays.

**With the wheels** (``vehicle_rig.set_up``, before or after): the wheels sit on the vehicle itself and stay on the road when it kneels; the steering
wheel sits on Kneel, the wheels of a rear half on its Bend. **With a path** (``drive.py``): ``after_drive`` keys the Bend and those wheels from
``core/drive_trailer.behind``, and says where the bus folds too far in reverse. **Lamps:** Build keys the stop lamps, the indicators round a stop and the
door lamps (``bake_lamps``); Stop animation gives the lamps their state back.

What stands around it (``look_round``): how high the kerb at its doors is, how high the rails of a charging mast hang, what a door would hit.
"""
from __future__ import annotations

import json
import math
import uuid
from dataclasses import replace

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lead_motions as core_lead
from ..core import vehicle_moves as M
from ..core.vehicles import bus_moves
from ..core.vehicles import spec as SP
from . import joints, vehicles as B

TAG = "fr_vmove"                        # on a joint's motion and a lead motion: "<vehicle uid>:<node or move>"
DATA = "fr_vmoves"                      # on the vehicle: {"uid", "kerb", "contact", "sunk", "mast"}
GROUP, VERSION = "FR bus bellows", 1
MAST = "CHARGING_MAST"
LOOK = 1.6                              # metres beside the bus that are looked at
SAID: list = []                         # what the last stop on a path has to say
_LIST: dict = {}
_NOTES: dict = {}
LONG = 2.0                              # seconds a door lamp's and an indicator's keys look ahead of a stop


# ------------------------------------------------------------------------------------------------- which vehicle has what

def data(root) -> dict:
    try:
        d = json.loads(root.get(DATA) or "{}")
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def is_made(root) -> bool:
    return bool(data(root).get("uid"))


def place_of(root) -> M.Place:
    d = data(root)
    return M.Place(float(d.get("kerb", M.Place.kerb)), float(d.get("contact", M.Place.contact)), float(d.get("sunk", 0.0)), bool(d.get("mast", False)))


def joints_of(scene, root) -> dict:
    """{node: joint} of a vehicle."""
    uid = data(root).get("uid")
    if not uid:
        return {}
    return {j.motion[TAG].partition(":")[2]: j for j in scene.fresing.joints if j.motion is not None and str(j.motion.get(TAG, "")).startswith(uid + ":")}


def leads_of(scene, root) -> dict:
    """{move: its lead motion}."""
    uid = data(root).get("uid")
    return {lm[TAG].partition(":")[2]: lm for lm in scene.fresing.lead_motions if uid and str(lm.get(TAG, "")).startswith(uid + ":")}


def listed(scene) -> list:
    """The vehicles of the scene, for a panel: looked for once per state of the file."""
    from . import panel_cache
    key = (scene.name, len(bpy.data.objects), panel_cache._CHANGED[0])
    if _LIST.get("key") != key:
        _LIST.update(key=key, names=[o.name for o in B.vehicles(scene)])
    return [o for o in (scene.objects.get(n) for n in _LIST["names"]) if o is not None]


ORDER = ("stop", "kneel", "lower", "doors", "door_", "ramp", "lift", "flaps", "flaps_2", "arm", "hatches", "wipers")


def in_panel(have: dict) -> list:
    """[(move, its lead motion)] in the panel's order."""
    def place(i):
        return next((k for k, q in enumerate(ORDER) if i == q or q.endswith("_") and i.startswith(q)), len(ORDER))
    return sorted(have.items(), key=lambda q: (place(q[0]), q[0]))


def notes(scene, root) -> list:
    """What cannot be where it stands, in words (kept per state of its text)."""
    key = (root.name, str(root.get(DATA)), str(root.get(B.TEXT)))
    if _NOTES.get("key") != key:
        _NOTES.update(key=key, said=list(dict.fromkeys(w for m in moves(root) if not m.parts for w in m.warnings)))
    return _NOTES["said"]


def now(scene, anim) -> float:
    """The moment shown, in seconds of the film."""
    from . import animation
    return round(max(0.0, (scene.frame_current - 1) / animation.fps_of(anim)), 2)


def picked(scene, root):
    """(its path, piece, point) when a point of the vehicle's own path is clicked, else None."""
    from . import drive
    got = drive.PICK["id"]
    item = drive.get(scene, drive.PICK["drive"])
    if item is None or not got or got[0] != "point" or item.thing != root:
        return None
    return item, int(got[1]), int(got[2])


def _any(scene) -> bool:
    return any(TAG in lm for lm in scene.fresing.lead_motions)


def meta(root) -> dict:
    return B.meta_of(B._library(B.spec(root), True))


def moves(root) -> list:
    """What this vehicle can do (``core.Move``), also before its joints are made; [] = nothing on it moves."""
    sp = B.spec(root)
    return M.moves(sp, meta(root), place_of(root)) if SP.design_of(sp) is not None or sp.get("kind") else []


def _parts(root) -> dict:
    return {o[B.PART]: o for o in B._own_objects(root) if B.PART in o}


# ------------------------------------------------------------------------------------------------------------- set up

def in_parts(scene, root):
    """The vehicle as moving parts: the same choices at the same place, under the same name. Returns its (new) top object."""
    if root.type != "MESH":
        return root
    sp, name, at, parent = B.spec(root), root.name, root.matrix_world.copy(), root.parent
    if root.animation_data is not None and root.animation_data.action is not None or any(i.thing == root for i in scene.fresing.drives):
        raise RuntimeError(f"'{name}' moves already: take its path or its keys off first, then make its moves")
    root.name = name + " (old)"
    try:
        new = B.add(scene, sp, name=name, parts=True)
    except Exception:
        root.name = name
        raise
    new.parent = parent
    new.matrix_world = at
    B.remove(scene, root)
    bpy.context.view_layer.update()
    return new


def set_up(scene, root, place: M.Place | None = None):
    """Its joints and lead motions (made before: made anew, the ones it had go). Returns the vehicle's top object. RuntimeError in words."""
    from . import animation
    if not B.is_vehicle(root):
        raise RuntimeError("Pick a vehicle of the library first")
    if not moves(root):
        raise RuntimeError(f"Nothing on '{root.name}' opens or folds")
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    root = in_parts(scene, root)
    if is_made(root):
        take_off(scene, root)
    at = place or M.Place()
    root[DATA] = json.dumps({"uid": uuid.uuid4().hex[:8], "kerb": at.kerb, "contact": at.contact})
    _flat(root, True)
    try:
        _joints(scene, root)
        _seat_wheels(scene, root)
        _bellows(scene, root)
        _leads(scene, root)
    except Exception:
        take_off(scene, root)
        raise
    bpy.context.view_layer.update()
    return root


def _flat(root, on: bool) -> None:
    """The rear half of a bus and its wheels hang on the part before them; with moves they hang on Bend and Tip, so that the wheels stay on the road
    when a body kneels: the vehicle itself carries them meanwhile (``on``)."""
    parts, m = _parts(root), meta(root)
    way = {**{n: d.get("on") for n, d in m["doors"].items()}, **m.get("on", {})}
    for n, up in way.items():
        if n.startswith(("body", "wheel")) and n in parts and up in parts:
            ob, to = parts[n], root if on else parts[up]
            if ob.parent not in (root, parts[up]):                       # (a joint of the user's carries it)
                continue
            ob.parent = to
            ob.matrix_parent_inverse.identity()
            ob.location = Vector(m["pivots"].get(n, (0, 0, 0))) - (Vector() if on else Vector(m["pivots"].get(up, (0, 0, 0))))
    B.drawn_here([root, *parts.values()])
    bpy.context.view_layer.update()


def _joints(scene, root) -> None:
    sp, parts, uid = B.spec(root), _parts(root), data(root)["uid"]
    W = root.matrix_world.copy()
    R = W.to_3x3()
    wheeled = {o for o in parts.values() if joints.joint_of_object(scene, o) is not None}      # its wheels and steering wheel have joints already
    made = {}
    todo = M.joints(sp, meta(root))
    with joints._batch(scene, objs=[root, *parts.values()]):
        joints.batch_made(scene, list(parts.values()))
        for q in todo:
            objs = [parts[n] for n in q.carries if n in parts and parts[n] not in wheeled]
            if not objs:
                continue
            j = joints.create(scene, q.kind, objs, W @ Vector(q.at), (R @ Vector(q.axis)).normalized(), name=f"{root.name} {q.label}")
            if q.reach:
                joints.set_limits(j, *q.reach)
            else:
                joints._set_raw(j, use_limits=False, is_motor=True)
                joints.apply_limits(j, 10.0, clamp=False)
            j.motion[TAG] = f"{uid}:{q.node}"
            made[q.node] = j.name
        for q in todo:
            if q.follows and q.node in made:
                joints.set_follows(scene, joints.find(scene, made[q.node]), made[q.follows], ratio=q.ratio)


def _seat_wheels(scene, root) -> None:
    """The joints of its wheels' set-up that go along with the body: the steering wheel on Kneel. (Every wheel of the front half sits on the vehicle.)"""
    from . import vehicle_rig as VR
    js = joints_of(scene, root)
    kneel = js.get("kneel") or js.get("height")
    if kneel is None:
        return
    steer = _parts(root).get("steer")
    j = joints.joint_of_object(scene, steer) if steer is not None else None
    if j is None or not j.motion.get(VR.TAG) or j.frame.parent == kneel.motion:
        return
    name = j.name
    with joints._batch(scene, objs=[root, steer]):
        VR._reseat(scene, joints.find(scene, name), kneel.motion)


def after_set_up(scene, rig, _had) -> None:
    """For ``vehicle_rig.AFTER_SET_UP``: wheels made after the moves."""
    if rig.top is not None and is_made(rig.top):
        _seat_wheels(scene, rig.top)


def _rows(scene, root, m) -> list:
    js = joints_of(scene, root)
    return [core_lead.Row(js[w.node].name, w.v0, w.v1, w.a, w.b, w.easing) for w in m.ways if w.node in js]


def _leads(scene, root) -> None:
    from . import lead_motions as LM
    uid, names, todo = data(root)["uid"], {}, moves(root)
    for m in sorted(todo, key=lambda m: bool(m.parts)):                 # what is made of others comes after them
        lm = LM.add(scene, f"{root.name}: {m.label}", _rows(scene, root, m), m.seconds, m.about)
        lm[TAG] = f"{uid}:{m.id}"
        names[m.id] = lm.name
        for child, a, b in m.parts:
            LM.add_child_row(scene, scene.fresing.lead_motions[names[m.id]], names[child], a, b)


def set_place(scene, root, place: M.Place) -> list:
    """Another kerb, another mast: the ramp and the arm go as far as it asks. -> what cannot be, in words."""
    from . import lead_motions as LM
    d = data(root)
    root[DATA] = json.dumps({**d, "kerb": round(place.kerb, 4), "contact": round(place.contact, 4), "sunk": round(place.sunk, 4), "mast": bool(place.mast)})
    have = leads_of(scene, root)
    for m in moves(root):
        lm = have.get(m.id)
        if lm is not None and m.id in ("ramp", "arm", "lift"):
            LM.set_rows(lm, _rows(scene, root, m))
    return [w for m in moves(root) if not m.parts for w in m.warnings]


def take_off(scene, root) -> None:
    """Its moves' joints and lead motions go; the vehicle stands as it was made."""
    from . import animation, lead_motions as LM
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    uid = data(root).get("uid")
    if uid:
        for name in [q.name for q in sorted(leads_of(scene, root).values(), key=lambda q: -len([r for r in q.rows if LM.is_child(r)]))]:
            LM.remove(scene, scene.fresing.lead_motions.find(name))
        js = joints_of(scene, root)
        for j in js.values():
            if not j.follows:
                joints.set_value(j, 0.0, use_limits=False)
        for name in [j.name for j in reversed(list(js.values()))]:
            joints.remove(scene, joints.find(scene, name))
    for o in _parts(root).values():
        mod = o.modifiers.get(GROUP)
        if mod is not None:
            _undrive(o, mod)
            o.modifiers.remove(mod)
    _flat(root, False)
    if DATA in root:
        del root[DATA]


# -------------------------------------------------------------------------------------------------------- the bellows

def _input(ng, name):
    return next(i.identifier for i in ng.interface.items_tree if i.name == name and getattr(i, "in_out", "") == "INPUT")


def bellows_group():
    """"FR bus bellows": what lies between the halves of a bus bends round an arc that leaves the front half and meets the rear one square."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for n in ("Bend", "Length", "Middle", "Tip", "Level"):
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links

    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath")
        n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                L.new(v, n.inputs[i])
        return n.outputs[0]
    gi = N.new("NodeGroupInput").outputs
    real, put, pos, sep, com = (N.new(k) for k in ("GeometryNodeRealizeInstances", "GeometryNodeSetPosition", "GeometryNodeInputPosition", "ShaderNodeSeparateXYZ", "ShaderNodeCombineXYZ"))
    L.new(gi["Geometry"], real.inputs[0])
    L.new(real.outputs[0], put.inputs["Geometry"])
    L.new(pos.outputs[0], sep.inputs[0])
    x, y, z = sep.outputs
    x0, z0 = x, z
    t = m("DIVIDE", m("SUBTRACT", m("ADD", gi["Middle"], m("DIVIDE", gi["Length"], 2.0)), x), gi["Length"])       # 0 at the front half … 1 at the rear one
    tip = m("MULTIPLY", gi["Tip"], t)
    x = m("ADD", x0, m("MULTIPLY", tip, m("SUBTRACT", z0, gi["Level"])))
    z = m("SUBTRACT", z0, m("MULTIPLY", tip, m("SUBTRACT", x0, gi["Middle"])))
    bend, half = m("ADD", gi["Bend"], 1e-4), m("DIVIDE", gi["Length"], 2.0)      # (never quite 0: the arc's radius)
    s = m("DIVIDE", m("SUBTRACT", m("ADD", half, gi["Middle"]), x), gi["Length"])
    phi = m("MULTIPLY", bend, s)
    r = m("DIVIDE", half, m("TANGENT", m("DIVIDE", bend, 2.0)))
    si, co, sh = m("SINE", phi), m("COSINE", phi), m("SINE", m("DIVIDE", phi, 2.0))
    L.new(m("ADD", gi["Middle"], m("SUBTRACT", half, m("ADD", m("MULTIPLY", r, si), m("MULTIPLY", y, si)))), com.inputs[0])
    L.new(m("SUBTRACT", m("MULTIPLY", y, co), m("MULTIPLY", m("MULTIPLY", r, 2.0), m("MULTIPLY", sh, sh))), com.inputs[1])
    L.new(z, com.inputs[2])
    L.new(com.outputs[0], put.inputs["Position"])
    L.new(put.outputs[0], N.new("NodeGroupOutput").inputs[0])
    for i, nd in enumerate(N):
        nd.location = (190 * (i % 8), -160 * (i // 8))
    ng["fr_version"] = VERSION
    return ng


def _path(mod, name: str) -> str:
    return f'modifiers["{mod.name}"].properties.inputs.{_input(mod.node_group, name)}.value'


def _undrive(ob, mod) -> None:
    for name in ("Bend", "Tip"):
        try:
            ob.driver_remove(_path(mod, name))
        except TypeError:
            pass


def _bellows(scene, root) -> None:
    from ..core.vehicles import bus_frame, bus_space
    js, parts = joints_of(scene, root), _parts(root)
    if not any(n.startswith("bend") for n in js):
        return
    lay = bus_frame.FRAME.layout(B.spec(root))
    pivots = meta(root)["pivots"]
    for k, b in enumerate(lay.bodies):
        ob, j, tip = parts.get(f"bellows_{k + 1}"), js.get(f"bend_{k + 1}"), js.get(f"tip_{k + 1}")
        if ob is None or j is None or tip is None:
            continue
        mod = ob.modifiers.get(GROUP) or ob.modifiers.new(GROUP, "NODES")
        mod.node_group = bellows_group()
        mod.show_expanded = False
        for name, v in (("Length", bus_space.BELLOWS), ("Middle", b.joint - pivots[f"bellows_{k + 1}"][0]), ("Level", lay.level.floor - pivots[f"bellows_{k + 1}"][2])):
            getattr(mod.properties.inputs, _input(mod.node_group, name)).value = v
        _undrive(ob, mod)
        for name, q in (("Bend", j), ("Tip", tip)):
            joints._scripted(ob.driver_add(_path(mod, name)), q.motion, joints.expression(1.0, 0.0))


def drawn(ob) -> np.ndarray:
    """The points of a part as the view shows it, in its own coordinates (its shape is made of instances)."""
    dg = bpy.context.evaluated_depsgraph_get()
    inv, out = np.linalg.inv(np.array(ob.evaluated_get(dg).matrix_world, float)), []
    for i in dg.object_instances:
        if i.object.type != "MESH" or not (i.is_instance and i.parent is not None and i.parent.original == ob or not i.is_instance and i.object.original == ob):
            continue
        me = i.object.data
        P = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", P)
        out.append((np.c_[P.reshape(-1, 3), np.ones(len(me.vertices))] @ (inv @ np.array(i.matrix_world, float)).T)[:, :3])
    return np.concatenate(out) if out else np.zeros((0, 3))


def straight(ob, mod) -> np.ndarray:
    """The points of a bellows as it was made, before it bends."""
    mod.show_viewport = False
    bpy.context.view_layer.update()
    try:
        return drawn(ob)
    finally:
        mod.show_viewport = True
        bpy.context.view_layer.update()


# --------------------------------------------------------------------------------------------- what stands around it

def _ray(scene, root, a, way, far: float):
    """(metres to the first thing that is not of this vehicle, it) or (None, None)."""
    dg, at, way, gone = bpy.context.evaluated_depsgraph_get(), Vector(a), Vector(way).normalized(), 0.0
    for _ in range(40):
        ok, hit, _n, _i, ob, stands = scene.ray_cast(dg, at, way, distance=far - gone)
        if not ok:
            break
        d = (hit - at).length
        mine = B.of_hit(scene, ob, stands)
        if mine != root:
            return gone + d, mine or ob
        gone += d + 1e-3
        at = hit + way * 1e-3
        if gone >= far:
            break
    return None, None


def _name(ob) -> str:
    from . import build
    top = B.of(ob)
    return (top or ob).get(build.PROP_NAME) or (top or ob).name


def look_round(scene, root, at: Matrix | None = None) -> tuple:
    """(``Place`` where it stands – or would stand, ``at`` –, what is in the way, in words)."""
    sp = B.spec(root)
    if sp.get("kind") != "bus":
        return M.Place(), []
    from ..core.vehicles import bus_frame
    lay, W = bus_frame.FRAME.layout(sp), at if at is not None else root.matrix_world.copy()
    R, half, said = W.to_3x3(), lay.bus.width / 2, []
    side = R @ Vector((0, lay.s, 0))
    kerbs, kind = [], lay.door.id
    for g in lay.gaps:
        x = (g.x0 + g.x1) / 2
        d, _ob = _ray(scene, root, W @ Vector((x, lay.s * (half + .60), .60)), -(R @ Vector((0, 0, 1))), 1.2)
        kerbs.append(None if d is None else .60 - d)
        need = 1.0 if g.slot != "lift" and any(m.id == "ramp" for m in moves(root)) and g.slot in ("middle", "second") else .35 if kind in ("swing_out", "plug") else 0.0
        for q in (x, g.x0 - .1, g.x1 + .1) if need else ():
            d, ob = _ray(scene, root, W @ Vector((q, lay.s * (half + .01), 1.0)), side, need)
            if d is not None:
                said.append(f"'{_name(ob)}' stands {d * 100:.0f} cm beside the {bus_moves.NAMES[g.slot].lower()}, which needs {need * 100:.0f} cm")
                break
    found = [k for k in kerbs if k is not None]
    kerb = float(np.median(found)) if found else M.Place.kerb
    contact, mast = M.Place.contact, False
    arm = next((n for n in meta(root)["pivots"] if n.startswith("arm_low")), None)
    if arm:
        x, y, z = meta(root)["pivots"][arm]
        up = [_ray(scene, root, W @ Vector((x + a, y + b, lay.level.roof + .45)), R @ Vector((0, 0, 1)), 4.0)[0] for a in (-.25, .25) for b in np.linspace(-.44, .44, 23)]      # (across the rails: they are thin)
        d = min((q for q in up if q is not None), default=None)
        masts = [o for o in scene.objects if o.get("fr_prop") == MAST]
        if d is not None:
            contact, mast = lay.level.roof + .45 + d, True
        elif masts:
            said.append("The charging arm does not stand under the mast: move the bus until the arm on its roof is below the rails")
    return M.Place(round(kerb, 3), round(contact, 3), 0.0, mast), said


# ------------------------------------------------------------------------------------------------------ ready sequences

def _anim(scene):
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene)
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def stop_parts(root) -> list:
    """The ids of what a stop is made of, in order."""
    return next(([c for c, _a, _b in m.parts] for m in moves(root) if m.id == "stop"), [])


def seconds_of_stop(root, stand: float, ramp: bool = True) -> float:
    sec = {m.id: m.seconds for m in moves(root)}
    return 2.0 * sum(sec[i] for i in stop_parts(root) if ramp or i != "ramp") + stand


def stop_here(scene, root, start: float | None = None, stand: float = 6.0, ramp: bool = True, anim=None) -> list:
    """**Stop here**: it kneels, opens its doors, lays the ramp out, stands ``stand`` seconds and puts everything back – as Lead motion steps from
    ``start`` (seconds; None: after the last step). -> their places in the animation."""
    from . import animation, lead_motions as LM
    a, have, sec = anim or _anim(scene), leads_of(scene, root), {m.id: m.seconds for m in moves(root)}
    ids = [i for i in stop_parts(root) if (ramp or i != "ramp") and i in have]
    if not ids:
        raise RuntimeError(f"Make the moves of '{root.name}' first")
    t = max((animation.block_end(b) for b in a.blocks), default=0.0) if start is None else float(start)
    out = []
    for i, lo, hi, first in [*((i, 0.0, 100.0, 0.0) for i in ids), *((i, 100.0, 0.0, stand if n == 0 else 0.0) for n, i in enumerate(reversed(ids)))]:
        t += first
        LM.add_step(scene, a, have[i], lo, hi, start=t, seconds=sec[i])
        out.append(len(a.blocks) - 1)
        t += sec[i]
    p = place_of(root)
    if p.mast and "arm" in have:                                        # it charges while it kneels: the arm reaches as much further
        set_place(scene, root, replace(p, sunk=bus_moves.DROP / 2 if "kneel" in ids else 0.0))
        up, down = a.blocks[out[0]].start + sec[ids[0]], a.blocks[out[-1]].start
        for lo, hi, at in ((0.0, 100.0, up), (100.0, 0.0, max(up + sec["arm"], down - sec["arm"]))):
            LM.add_step(scene, a, have["arm"], lo, hi, start=at, seconds=sec["arm"])
            out.append(len(a.blocks) - 1)
    return out


def stop_on_path(scene, root, item, i: int, j: int, stand: float = 6.0, ramp: bool = True, anim=None) -> list:
    """A stop at point ``j`` of piece ``i`` of its path: it waits there as long as the stop takes, and the steps begin when it stands."""
    from ..core import drive_edit as E
    from . import animation, drive
    a = anim or _anim(scene)
    step = next((b for b in a.blocks if b.kind == "DRIVE" and b.drive == item.name), None)
    if step is None:
        raise RuntimeError(f"The path '{item.name}' has no step in this animation yet: press Add to animation at the path first")
    d, i, j = E.stop_at(drive.read(item), i, j, round(seconds_of_stop(root, stand, ramp) + .6, 2))
    drive.write(scene, item, d)
    start = float(step.start)
    fps = animation.fps_of(a)
    t = arrives(scene, item, i, j, fps)
    track = drive.track_of(scene, item, fps)
    n = min(int(round(t * fps)), len(track) - 1)
    SAID[:] = _measured_there(scene, root, item, track, n)
    return stop_here(scene, root, start + t + .3, stand, ramp, a)


def _measured_there(scene, root, item, track, n: int) -> list:
    """The kerb and the mast at frame ``n`` of its path, for the ramp and the arm; what is in the way there."""
    from . import drive
    ref = drive.measured(item).get("ref", (0.0, 0.0, 0.0))
    h = float(track.heading[n])
    z = root.matrix_world.translation.z
    at = Matrix.Translation((float(track.x[n]), float(track.y[n]), z)) @ Matrix.Rotation(h, 4, "Z") @ Matrix.Translation((-float(ref[0]), -float(ref[1]), 0.0))
    place, said = look_round(scene, root, at)
    return said + set_place(scene, root, place)


def arrives(scene, item, i: int, j: int, fps: float) -> float:
    """Seconds after its start at which a drive stands at point ``j`` of piece ``i``."""
    from ..core import drive as D
    from . import drive
    t, p = drive.track_of(scene, item, fps), drive.read(item).pieces[i]
    x, y = D.clean_points(p.points)[0 if j == 0 else -1] if p.points is not None else (t.x[0], t.y[0])
    still = np.hypot(t.x - x, t.y - y) < .02
    rest = np.nonzero(still & (np.abs(t.u) < 1e-3))[0]
    rest = rest[t.piece[rest] >= i] if j else rest
    return float(t.t[rest[0]] - t.t[0]) if len(rest) else 0.0


# ------------------------------------------------------------------------------------------ driven: the rear half follows

def after_drive(k, b, item, ob, track, f0: int) -> None:
    """For ``drive.BAKE_HOOKS["*"]``: the Bend of a bus that bends, and the wheels of its rear half."""
    from ..core import drive_trailer
    from ..core.vehicles import bus_frame
    from . import animation, drive
    root = B.of(ob)
    if root is None or not is_made(root) or not len(track):
        return
    k.__dict__.setdefault("vehicle_ways", []).append((root.name, f0, track))
    sp = B.spec(root)
    rear = bus_moves.halves(sp) if sp.get("kind") == "bus" else []
    js, label = joints_of(k.scene, root), animation.block_label(b)
    if not rear or any(n not in js for n, _w in rear):
        return
    model, trailers = bus_frame.for_drive(sp, root.name)
    now = [float(k.jstate.get(js[n].name, 0.0)) for n, _w in rear]
    got = drive_trailer.behind(model, track, trailers, angles=now if any(abs(v) > 1e-6 for v in now) else None)
    k.warnings += [f"'{label}': " + t.replace("the trailer", "its rear half") for t in got.notes]
    k.__dict__.setdefault("rear_halves", {})[root.name] = (item, label, {int(n.rpartition("_")[2]): np.clip(got.angles[:, q], -math.radians(bus_frame.BEND), math.radians(bus_frame.BEND)) for q, (n, _w) in enumerate(rear)})
    for q, (n, wheels) in enumerate(rear):
        most = math.radians(bus_frame.BEND)
        drive.joint_keys(k, js[n], label, f0, np.clip(got.angles[:, q], -most, most))
        w = got.tracks[q]
        for node, (y, r) in wheels.items():
            j = js.get("roll_" + node)
            if j is None:
                continue
            way = np.r_[0.0, np.cumsum((w.u - w.r * y)[1:] + (w.u - w.r * y)[:-1]) / 2.0 / track.fps]
            drive.joint_keys(k, j, label, f0, k.jstate.get(j.name, 0.0) + way / r)


def after_ride(k, scene, rig, r, f0: int) -> None:
    """For ``vehicle_ride.AFTER``: the front half dips and leans on its springs and climbs hills; the rear half keeps its own wheels on the road."""
    from . import drive
    root = rig.top
    item, label, bends = k.__dict__.get("rear_halves", {}).get(root.name, (None, "", {}))
    if item is None:
        return
    n = len(next(iter(bends.values())))
    js, more = joints_of(scene, root), max(len(r.place) - n, 0)
    surface = drive.Underfoot(drive._ground(scene, item), float(r.place[0, 2, 3]), drive._climb(float(drive.measured(item)["size"][2])))
    C = np.linalg.inv(np.array(vehicle_rig_frame(rig), float))
    got = bus_moves.tips(B.spec(root), r.place @ C, {q: np.r_[v, np.full(more, v[-1])] for q, v in bends.items()}, lambda xy: surface.line(xy, float(r.place[0, 2, 3])))
    from .vehicle_ride import _travel_keys
    for q, (tip, axle) in got.items():
        for name, v in ((f"tip_{q}", tip), (f"axle_{q}", axle)):
            if name in js:
                _travel_keys(k, js[name], label, f0, v, n, min(more, max(0, k.scene.frame_end - (f0 + n - 1))))


def vehicle_rig_frame(rig):
    from . import vehicle_rig as VR
    return VR.frame(rig)


# ------------------------------------------------------------------------------------------------------------- lamps

def _dense(keys, n: int) -> np.ndarray:
    at = np.array([q[0] for q in keys], float)
    return np.interp(np.arange(1, n + 1), at, np.array([q[1] for q in keys], float))


def lamp_levels(track, f0: int, n: int, fps: float, kerb: str, doors) -> dict:
    """{function: level per frame 1 … n} of a bus: ``doors`` = per frame whether a door is open; ``track`` None = it stands."""
    other = "left" if kerb == "right" else "right"
    out = {f: np.zeros(n) for f in ("stop", "left", "right", "cab", "reverse")}
    out["cab"][:] = doors
    if track is None:
        out["stop"][:] = doors
        return out
    a = f0 - 1
    u, m = np.asarray(track.u, float), min(len(track.u), n - a)
    speed = np.abs(u[:m])
    slows = np.gradient(speed) * fps < -.25 if m > 2 else np.zeros(m, bool)
    stands = speed < .02
    out["stop"][a:a + m] = slows | stands
    out["stop"][a + m:] = 1.0
    out["reverse"][a:a + m] = u[:m] < -.02
    open_ = np.asarray(doors[a:a + m], bool)
    edge = np.nonzero(np.diff(np.r_[False, stands, False].astype(int)))[0].reshape(-1, 2)
    for i, j in edge:                                                   # a stop where a door opens: in towards the kerb, out to the road
        if not open_[i:j].any():
            continue
        out[kerb][a + max(0, i - int(4 * fps)):a + i + int(fps)] = 1.0
        if j < m:
            out[other][a + max(i, j - int(LONG * fps)):a + min(m, j + int(3 * fps))] = 1.0
    turn = np.asarray(track.heading, float)[:m]
    ahead = np.minimum(np.arange(m) + int(2 * fps), m - 1)
    bend = turn[ahead] - turn
    for side, on in (("left", bend > math.radians(18)), ("right", bend < -math.radians(18))):
        clear = out["left"][a:a + m] + out["right"][a:a + m] == 0
        out[side][a:a + m] = np.maximum(out[side][a:a + m], on & clear & ~stands)
    return out


def bake_lamps(scene, k, f_end: int) -> list:
    """For ``animation._bake``: keys on the lamps of every vehicle with moves that drives or opens a door in this film."""
    from . import animation, lamps
    from ..core import lamps as core
    from ..core.vehicles import bus_frame
    if not _any(scene):
        return []
    fps, ways = animation.fps_of(k.anim), {}
    for name, f0, t in getattr(k, "vehicle_ways", ()):
        ways.setdefault(name, []).append((f0, t))
    for root in [o for o in scene.objects if DATA in o and is_made(o)]:
        sp = B.spec(root)
        if sp.get("kind") != "bus":
            continue
        doors = np.zeros(f_end, bool)
        for node, j in joints_of(scene, root).items():
            if bus_moves.door_of(node) and j.name in k.jkeys and not j.follows:
                doors |= np.abs(_dense(k.jkeys[j.name], f_end)) > .02
        mine = ways.get(root.name, [])
        if not mine and not doors.any():
            continue
        kerb = "right" if bus_frame.FRAME.layout(sp).s < 0 else "left"
        levels = lamp_levels(None, 1, f_end, fps, kerb, doors)
        for f0, t in mine:
            one = lamp_levels(t, f0, f_end, fps, kerb, doors)
            first = f0 == min(q[0] for q in mine)
            levels = one if first else {f: np.where(np.arange(f_end) >= f0 - 1, one[f], v) for f, v in levels.items()}
        for o in lamps._with_glow(root):
            used = {p.fn for p in lamps.lamps_of(o)} & set(levels)
            if not used:
                continue
            cb = animation._channelbag(o, "OBJECT")
            for fn in sorted(used):
                v = levels[fn]
                at = [0, *(np.nonzero(np.diff(v))[0] + 1)]
                animation._write(cb, f'["{core.prop(fn)}"]', 0, [(int(f) + 1, float(v[f]), "CONSTANT", "AUTO") for f in at])
    return []


def after_clear(scene) -> None:
    """The lamps shine as the vehicle's own state says again."""
    from . import lamps
    if not _any(scene):
        return
    for root in [o for o in scene.objects if DATA in o and is_made(o)]:
        if lamps.state_of(root):
            lamps.set_state(root, lamps.state_of(root))


# ---------------------------------------------------------------------------------------------------------------------

def register() -> None:
    from . import drive, vehicle_ride, vehicle_rig as VR
    hooks = drive.BAKE_HOOKS.setdefault("*", [])
    if after_drive not in hooks:
        hooks.append(after_drive)
    if after_ride not in vehicle_ride.AFTER:
        vehicle_ride.AFTER.append(after_ride)
    if after_set_up not in VR.AFTER_SET_UP:
        VR.AFTER_SET_UP.append(after_set_up)


def unregister() -> None:
    from . import drive, vehicle_ride, vehicle_rig as VR
    if after_drive in drive.BAKE_HOOKS.get("*", ()):
        drive.BAKE_HOOKS["*"].remove(after_drive)
    if after_ride in vehicle_ride.AFTER:
        vehicle_ride.AFTER.remove(after_ride)
    if after_set_up in VR.AFTER_SET_UP:
        VR.AFTER_SET_UP.remove(after_set_up)
