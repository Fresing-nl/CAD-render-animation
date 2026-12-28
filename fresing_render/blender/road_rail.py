"""Rail gear in the scene: its arms, wheels and rams on a vehicle, and the whole way onto the track and off (task 0907a).

The numbers are ``core/rail_gear.py``'s, the way ``core/road_rail.py``'s. A truck or van with the things "Rail gear" has the four moving pieces per end
as parts of its own (``core/vehicles/rail_parts.py``); any other vehicle – the user's own – gets them with ``fit_on``. ``rows`` and ``joint_values`` say where
everything stands at many moments at once: a step's Build keys them (task 0905e2), ``put`` shows one moment. Nothing runs while playing.
The note: ``tasks/0907/ROADRAIL-API.md``.
"""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix

from ..core import rail_gear as G, road_rail as R
from . import build

TEXT = "fr_rail_gear"                            # on a vehicle that got its gear with ``fit_on``: the gear's numbers
LIGHT = "fr_rail_light"
TAGS = ("rail_f", "rail_r")
BEAMS = "rail_beams"                             # what stays fixed of a gear from ``fit_on``; it carries the vehicle's frame
DROOP = {"truck": .03, "van": .02}               # m a front wheel sinks on its springs, a keeper holds the axle (estimate)


# --------------------------------------------------------------------------------------------- which gear a vehicle has
def nodes(root) -> dict:
    """{"rail_f": object, "rail_f_axle": …} of the vehicle; {} = it has no rail gear."""
    from .vehicles import PART
    return {ob[PART]: ob for ob in root.children_recursive if str(ob.get(PART, "")).startswith((*TAGS, BEAMS))}


def gear_of(root) -> G.Gear | None:
    """The rail gear of a vehicle in the scene; None = it has none."""
    import json
    if root.get(TEXT):
        return G.from_data(json.loads(root[TEXT]))
    from . import vehicles
    if not vehicles.is_vehicle(root):
        return None
    return of_spec(vehicles.spec(root), root.name)


def why_not(root) -> str:
    """Why this vehicle cannot go on the rails, in words, or ""."""
    gear = gear_of(root)
    if gear is not None:
        return gear.why_not()
    have = nodes(root)
    for tag, missing in (("rail_f", "rear"), ("rail_r", "front")):
        if tag in have:
            return f"its rail gear has no {missing} axle – choose it too"
    return "it has no rail gear"


def of_spec(sp: dict, name: str = "") -> G.Gear | None:
    """… of a truck's or a van's text of choices."""
    from ..core.vehicles import spec as SP
    d = SP.design_of(sp)
    if d is None or d.frame is None or sp["kind"] not in DROOP:
        return None
    lay = d.frame.layout(sp)
    at = {p.thing.id: p for p in lay.puts}
    if "rail_front" not in at or "rail_rear" not in at:                      # one end alone: ``why_not`` says so
        return None
    k, tyres = sp["kind"], []
    for i, a in enumerate(lay.axle_list()):
        one, y, two = lay.wheel_at(i)
        tyres.append(G.Tyre(a.x, a.r, y, one, round(2 * a.y - y, 4) if two else 0.0, bool(a.steered)))
    way = at["rail_rear"].own.get("drive") or "tyres"
    return G.Gear(G.size(k + "_front", at["rail_front"].at[0], 1), G.size(k + "_rear", at["rail_rear"].at[0], -1), tuple(tyres), way, droop=DROOP[k], name=name or "The vehicle")


def fit_on(scene, top, gear: G.Gear, frame=None, carrier: str = "beam", level: str = "near", colour: str = "yellow", holes: bool = True) -> list:
    """Rail gear for a vehicle that has none, as parts under ``top``. ``frame`` (4x4) = the vehicle's own frame (x ahead, its front axle x = 0, the road z = 0)
    in ``top``'s coordinates; None = they are the same. There already: made again. ``colour`` = one of
    ``rail_parts.COLOURS``, ``holes`` = in the rail wheels. Returns the objects."""
    import json
    from ..core.vehicles import rail_parts as RP
    from ..core.vehicles.chassis._kit import Bench
    from . import vehicles

    class V:
        near, close, _got = level != "light", level == "close", {}
    take_off(top)
    col, made = (top.users_collection or (scene.collection,))[0], {}
    from ..core.vehicles import kit
    with kit.at_level(level):
        b = Bench(V)
        for tag, e in zip(TAGS, (gear.front, gear.rear)):
            RP.draw(b, e, tag, carrier=carrier, motor=gear.way == "own", paint=RP.COLOURS[colour], holes=holes)
        m = b.done()
    by = {}
    for p in m.parts:
        by.setdefault(p.node if p.node != "body" else BEAMS, []).append(p)
    for node, parts in by.items():
        pivot = np.array(m.doors[node].pivot if node in m.doors else (0.0, 0.0, 0.0))
        ob = bpy.data.objects.new(f"{top.name} {RP.words(node)}", _mesh(node, parts, pivot))
        ob[vehicles.PART], ob[build.PROP_KIND], ob[build.PROP_UID] = node, "part", f"{top.get(build.PROP_UID, top.name)} {node}"
        col.objects.link(ob)
        made[node] = (ob, pivot)
    for node, (ob, pivot) in made.items():
        on = node[:-5] if node.endswith("_axle") else ""
        base = made[BEAMS][0]
        ob.parent = made[on][0] if on else base if ob is not base else top
        ob.location = pivot - (made[on][1] if on else 0.0)
        if ob is base:
            ob.matrix_basis = Matrix(np.asarray(frame, float).tolist()) if frame is not None else Matrix()
    top[TEXT] = json.dumps(gear.to_data())
    return [ob for ob, _p in made.values()]


def _mesh(name: str, parts: list, pivot):
    from . import vehicles
    mats = sorted({p.mat for p in parts})
    P = np.concatenate([p.V for p in parts]) - pivot
    N = np.concatenate([p.N for p in parts])
    n = np.cumsum([0] + [len(p.V) for p in parts])
    T = np.concatenate([np.asarray(p.T) + k for p, k in zip(parts, n)])
    which = np.concatenate([np.full(len(p.T), mats.index(p.mat), np.int32) for p in parts])
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(P)), me.loops.add(3 * len(T)), me.polygons.add(len(T))
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", which)
    for m in mats:
        me.materials.append(vehicles.material(m))
    me.update(calc_edges=True)
    me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    return me


def take_off(top) -> None:
    """What ``fit_on`` made goes."""
    if TEXT not in top:
        return
    from .vehicles import PART
    for ob in [o for o in top.children_recursive if str(o.get(PART, "")).startswith("rail_")]:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me is not None and not me.users:
            bpy.data.meshes.remove(me)
    del top[TEXT]


# --------------------------------------------------------------------------------------------- where everything stands
def _turned(at, angle) -> np.ndarray:
    """(n, 4, 4): at these places (x, z), turned about the axis across the vehicle."""
    c, s = np.cos(angle), np.sin(angle)
    M = np.tile(np.eye(4), (len(c), 1, 1))
    M[:, 0, 0], M[:, 0, 2], M[:, 2, 0], M[:, 2, 2] = c, s, -s, c
    M[:, 0, 3], M[:, 2, 3] = at[0], at[1]
    return M


def gear_rows(gear: G.Gear, pose: R.Pose) -> dict:
    """{node: (n, 4, 4)} of the moving pieces, each against what carries it: the vehicle's frame, the wheels against their arm."""
    out = {}
    for tag, e, a, roll in ((TAGS[0], gear.front, pose.front, pose.rail_f), (TAGS[1], gear.rear, pose.rear, pose.rail_r)):
        n, o = len(a), np.ones(len(a))
        out[tag] = _turned((e.hinge[0] * o, e.hinge[1] * o), -e.way * (a - e.up))
        hub = np.array(e.at(e.up)) - e.hinge
        out[tag + "_axle"] = _turned((hub[0] * o, hub[1] * o), roll)
        lean = np.array([e.ram(q)[1] for q in a]) - e.ram(e.up)[1]
        out[tag + "_ram"] = _turned((e.foot[0] * o, e.foot[1] * o), -e.way * lean)
        eye = np.array([e.at(q, *e.eye) for q in a]).reshape(n, 2)
        out[tag + "_rod"] = _turned((eye[:, 0], eye[:, 1]), -e.way * lean)
    return out


def rows(root, gear: G.Gear, pose: R.Pose) -> dict:
    """{object: (n, 4, 4)}: the vehicle in the world, its gear's pieces against their parents – what a step keys."""
    there = nodes(root)
    F = np.array(there[BEAMS].matrix_basis) if BEAMS in there else np.eye(4)
    return {root: pose.place @ np.linalg.inv(F), **{there[n]: M for n, M in gear_rows(gear, pose).items() if n in there}}


def joint_values(scene, root, pose: R.Pose) -> dict:
    """{joint: (n,)}: steering, tyres, the springs of the vehicle's set-up (0847); {} = it was not put on its wheels."""
    from . import vehicle_rig as VR
    rig = VR.of_top(scene, root)
    if rig is None or not VR.is_made(rig):
        return {}
    js, out = VR.joints_of(scene, rig), {}
    if "steer" in js:
        out["steer"] = pose.steer
    for n, a in pose.rolls.items():
        if n + ".roll" in js:
            out[n + ".roll"] = a * VR.roll_sign(js[n + ".roll"])
        if n + ".travel" in js:
            out[n + ".travel"] = -pose.hangs[:, int(n[:-1]) - 1]
    return {js[k].name: v for k, v in out.items()}


def put(scene, root, done: R.Done, t: float, lamps: bool = True) -> R.Pose:
    """The vehicle and everything on it as at ``t`` seconds."""
    from . import joints
    pose = done.at([t])
    for ob, M in rows(root, done.gear, pose).items():
        ob.matrix_basis = Matrix(M[0].tolist())
    by = {j.name: j for j in scene.fresing.joints}
    for name, v in joint_values(scene, root, pose).items():
        if name in by:
            joints.set_value(by[name], float(v[0]))
    if lamps:
        now = [w for at, w in done.lamps if at <= t + 1e-9][-1]
        light(root, now)
    return pose


def light(root, what: str) -> None:
    """Its lamps: "road", "ahead" (white in front, red behind, lit by day too), "back" (its white reversing lamps as well). The amber beacon turns all along."""
    from . import lamps
    if root.get(LIGHT) == what:
        return
    root[LIGHT] = what
    lamps.set_state(root, "DRIVING")
    for fn, v in {"beacon": 1.0, **({} if what == "road" else {"low": 1.0, "pos": 1.0}), "reverse": 1.0 if what == "back" else 0.0}.items():
        lamps.set_function(root, fn, v)


def raised(root, gear: G.Gear | None = None) -> None:
    """The gear up, as on the road."""
    gear = gear or gear_of(root)
    if gear is None:
        return
    z = np.zeros(1)
    pose = R.Pose(z, np.eye(4)[None], z, {}, z[None], np.array([gear.front.up]), np.array([gear.rear.up]), z, z, z)
    there = nodes(root)
    for n, M in gear_rows(gear, pose).items():
        if n in there:
            there[n].matrix_basis = Matrix(M[0].tolist())

