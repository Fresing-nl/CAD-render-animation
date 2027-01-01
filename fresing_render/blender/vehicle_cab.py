"""A truck's cab on its own springs (task 0886): it nods, leans and bobs on a drive, shakes while the engine idles, and tilts forward.
The sums: ``core/vehicle_cab.py``; which part is what: ``core/vehicles/cab_move.py``; the joints ``cab.up``, ``.nod``, ``.lean``, ``.tilt``, ``.hatch``,
``.mirror.L`` / ``.R``: ``core/vehicle_rig.plan``.

* ``bake(k)`` at Build, after every step: where the truck's frame is by then -> keys on those joints. Nothing runs while it plays.
* ``tie(links, cab, rest)``: springs, dampers, tilt cylinder and hoses follow the cab by Geometry Nodes ("FR cab links"), the rule of ``cab_move.follow``.
* ``tilt_moves`` / ``in_the_way``: the ready move, for the button here and for a list of ready moves (task 0884j).

It hangs on what 0847c gives: only a vehicle that rides on its springs on a drive (``k.rides``) moves its cab."""
from __future__ import annotations

import math
import time
import zlib

import bpy
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from ..core import vehicle_cab as C
from ..core.vehicles import cab_move as CM
from . import joints
from . import vehicle_rig as VR

GROUP = "FR cab links"
VERSION = 3
KEYS = ("cab.up", "cab.nod", "cab.lean")
MIRRORS = ("cab.mirror.L", "cab.mirror.R")
HATCH_S, TILT_S, LAP_S = 2.5, 10.0, .4        # seconds: the hatch opens, the pump lifts the cab, between the two
STATS: dict = {}                              # what the last Build's cabs cost


# ------------------------------------------------------------------------------------------------ the settings

def has(rig) -> bool:
    """Does this vehicle have a cab on springs of its own?"""
    return bool((VR.spec(rig).get("cab") or {}).get("parts"))


def _setting(what: str):
    from . import vehicle_ride as RD
    return (lambda rig: float(getattr(C.feel_of(VR.spec(rig)), "firm" if what == "cab_firm" else what))), (lambda rig, v: RD._set(rig, what, v))


get_firm, set_firm = _setting("cab_firm")
get_idle, set_idle = _setting("idle")


# ------------------------------------------------------------------------------------------------ Build

def _level(rig) -> int:
    """0 = by its size in the picture, 1 Near, 2 Traffic, 3 Far."""
    from . import vehicles
    for ob in vehicles._own_objects(rig.top) if vehicles.is_vehicle(rig.top) else ():
        mod = ob.modifiers.get(vehicles.GROUP)
        if mod is not None:
            return int(vehicles._slot(mod, "Level").value)
    return 0


def bake(k) -> None:
    """Keys on the cab's joints for the whole film."""
    from . import animation, vehicle_drive as VD, vehicle_ride as RD
    t0, n_cabs = time.perf_counter(), 0
    fps, end = animation.fps_of(k.anim), RD._film_end(k)
    frames = np.arange(1, max(end, 1) + 1)
    for rig in list(VR.rigs(k.scene)):
        if not VR.is_made(rig) or rig.top is None or not has(rig) or _level(rig) >= 2:
            continue
        sp, js = VR.spec(rig), VR.joints_of(k.scene, rig)
        mine = [js.get(key) for key in KEYS]
        if None in mine or any(j.name in k.jkeys or j.follows for j in mine):       # taken off, or moved by steps of the user's own
            continue
        feel = C.feel_of(sp)
        ob = rig.top
        while ob is not None and ob.name not in k.__dict__.get("rides", {}):
            ob = ob.parent
        rows, speed = np.zeros((5, len(frames))), None
        if ob is not None:
            G = VD._places(k, ob, rig, frames)
            cab = sp["cab"]
            m = C.solve(G, fps, cab, feel)
            rows[:3] = m.up, m.nod, m.lean
            step = np.linalg.norm(np.diff(G[:, :3, 3], axis=0, prepend=G[:1, :3, 3]), axis=1) * fps
            speed = np.where(step > C.JUMP, 0.0, step)
        elif feel.idle <= 0.0:
            continue
        if feel.idle > 0.0:
            rows += C.idling(frames, fps, feel.idle, speed, zlib.crc32(rig.uid.encode()))
        for j, v in zip([*mine, *(js.get(key) for key in MIRRORS)], rows):
            if j is not None and j.name not in k.jkeys and not j.follows:
                _keys(k, j, frames, v)
        n_cabs += 1
    STATS.update(seconds=time.perf_counter() - t0, cabs=n_cabs, frames=len(frames))


def _keys(k, j, frames, v) -> None:
    lo, hi = (j.slide_min, j.slide_max) if j.kind == "SLIDE" else (j.rot_min, j.rot_max)
    v = np.clip(v, lo, hi) if j.use_limits else v
    same = np.abs(np.diff(v)) < 1e-7                                    # where it hangs still, only the first and the last picture
    keep = np.ones(len(v), bool)
    keep[1:-1] = ~(same[:-1] & same[1:])
    if not np.ptp(v) > 1e-7 and abs(v[0] - joints.get_value(j)) < 1e-7:
        return
    k.jkeys[j.name] = [(int(f), float(x), "LINEAR", "AUTO") for f, x in zip(frames[keep], v[keep])]
    k.jkeys[j.name][-1] = (int(frames[-1]), float(v[-1]), "CONSTANT", "AUTO")
    k.jstate[j.name] = float(v[-1])


# ------------------------------------------------------------------------------------------------ what stands between cab and frame

def node_group():
    """``cab_move.follow`` as nodes: every point by its own ``tie0`` (foot), ``tie1`` (head), ``tie2`` (kind, share of the way up, lets go)."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == VERSION and ng.library is None:
        return ng
    if ng is None or ng.library is not None:
        ng = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Cab", in_out="INPUT", socket_type="NodeSocketObject")
        ng.interface.new_socket("Rest", in_out="INPUT", socket_type="NodeSocketVector")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links

    def n(kind, ins=None, **kw):
        nd = N.new(kind)
        for a, v in kw.items():
            setattr(nd, a, v)
        for a, v in (ins or {}).items():
            if hasattr(v, "node"):
                L.new(v, nd.inputs[a])
            else:
                nd.inputs[a].default_value = v
        return nd

    def m(op, a, b=0.0, clamp=False):
        return n("ShaderNodeMath", {0: a, 1: b}, operation=op, use_clamp=clamp).outputs[0]

    def v(op, a, b=(0.0, 0.0, 0.0)):
        nd = n("ShaderNodeVectorMath", {0: a, 1: b}, operation=op)
        return nd.outputs["Value" if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else "Vector"]

    def by(a, s):
        return n("ShaderNodeVectorMath", {0: a, "Scale": s}, operation="SCALE").outputs["Vector"]

    def attr(name):
        return n("GeometryNodeInputNamedAttribute", {"Name": name}, data_type="FLOAT_VECTOR").outputs["Attribute"]
    gi = n("NodeGroupInput").outputs
    there = n("GeometryNodeObjectInfo", {"Object": gi["Cab"]}, transform_space="RELATIVE").outputs
    T, turned = there["Transform"], n("FunctionNodeRotationToAxisAngle", {0: there["Rotation"]}).outputs["Angle"]
    P, A, B, how = n("GeometryNodeInputPosition").outputs[0], attr("tie0"), attr("tie1"), n("ShaderNodeSeparateXYZ", {0: attr("tie2")}).outputs
    kind, s, off = how[0], how[1], how[2]

    def go(p):
        return n("FunctionNodeTransformPoint", {0: v("SUBTRACT", p, gi["Rest"]), 1: T}).outputs[0]
    lo, hi = (math.radians(q) for q in CM.LETS_GO)
    held = m("SUBTRACT", 1.0, m("MULTIPLY", off, m("DIVIDE", m("SUBTRACT", turned, lo), hi - lo, True)))
    # A service tilt leaves the pivot still. On the road the carrier
    # follows the cab. Legacy spring meshes keep their release interval.
    service = m("LESS_THAN", v("DISTANCE", go(gi["Rest"]), gi["Rest"]), .00001)
    def choose(test, yes, no):
        return n("GeometryNodeSwitch", {0: test, 1: no, 2: yes}, input_type="FLOAT").outputs[0]
    held = choose(m("LESS_THAN", off, 0.), m("SUBTRACT", 1., service), held)
    held = choose(m("GREATER_THAN", kind, CM.STAGE-.1), choose(m("LESS_THAN", kind, CM.STAGE+.1), 1., held), held)
    shift = v("SUBTRACT", go(B), B)
    head = v("ADD", B, by(shift, held))
    d0, d1 = v("SUBTRACT", B, A), v("SUBTRACT", head, A)
    L0, L1 = v("LENGTH", d0), v("LENGTH", d1)
    u, w = v("NORMALIZE", d0), v("NORMALIZE", d1)
    r = v("SUBTRACT", v("SUBTRACT", P, A), by(d0, s))
    x, c = v("CROSS_PRODUCT", u, w), v("DOT_PRODUCT", u, w)
    q = v("ADD", v("ADD", by(r, c), v("CROSS_PRODUCT", x, r)), by(x, m("DIVIDE", v("DOT_PRODUCT", x, r), m("ADD", 1.0, c))))

    def hang(d):                                                # ``cab_move.hang``: where a hose's middle line is, and which way it goes
        deep = m("SQRT", m("MULTIPLY", m("MAXIMUM", m("SUBTRACT", m("MULTIPLY", off, off), v("DOT_PRODUCT", d, d)), 0.0), 3 / 16))
        z = m("MULTIPLY", deep, m("MULTIPLY", -4.0, m("MULTIPLY", s, m("SUBTRACT", 1.0, s))))
        dz = m("MULTIPLY", deep, m("MULTIPLY", -4.0, m("SUBTRACT", 1.0, m("MULTIPLY", 2.0, s))))
        return v("ADD", v("ADD", A, by(d, s)), n("ShaderNodeCombineXYZ", {2: z}).outputs[0]), v("NORMALIZE", v("ADD", d, n("ShaderNodeCombineXYZ", {2: dz}).outputs[0]))
    barrel = v("ADD", v("ADD", A, by(w, m("MINIMUM", m("MULTIPLY", s, L0), m("SUBTRACT", L1, CM.STUFF)))), q)
    rod = v("ADD", v("ADD", A, by(d1, s)), q)
    stage = v("ADD", v("ADD", A, by(w, m("ADD", m("MULTIPLY", s, L0), m("MULTIPLY", off, m("SUBTRACT", L1, L0))))), q)
    fat = m("MINIMUM", m("MAXIMUM", m("POWER", m("DIVIDE", L0, L1), .35), .8), 1.12)
    along = m("MINIMUM", m("MAXIMUM", s, 0.0), 1.0)
    bulge = m("SINE", m("MULTIPLY", along, math.pi))
    spring = v("ADD", v("ADD", A, by(d1, s)), by(r, m("ADD", 1.0, m("MULTIPLY", m("SUBTRACT", fat, 1.0), bulge))))
    rigid = v("ADD", P, by(v("SUBTRACT", go(P), P), held))
    withdraw = m("MULTIPLY", service, m("DIVIDE", turned, math.radians(.12), True))
    pawl = v("ADD", rigid, by((-.047, 0., 0.), withdraw))
    (h0, t0), (h1, t1) = hang(d0), hang(v("ADD", d0, shift))
    r, x, c = v("SUBTRACT", P, h0), v("CROSS_PRODUCT", t0, t1), v("DOT_PRODUCT", t0, t1)
    q = v("ADD", v("ADD", by(r, c), v("CROSS_PRODUCT", x, r)), by(x, m("DIVIDE", v("DOT_PRODUCT", x, r), m("ADD", 1.0, c))))
    hose = v("ADD", h1, q)
    out = P
    for k, to in ((CM.BARREL, barrel), (CM.ROD, rod), (CM.SPRING, spring), (CM.HEAD, rigid), (CM.HOSE, hose), (CM.STAGE, stage), (CM.PAWL, pawl)):
        out = n("GeometryNodeSwitch", {0: n("ShaderNodeMath", {0: kind, 1: k, 2: .1}, operation="COMPARE").outputs[0], 1: out, 2: to}, input_type="VECTOR").outputs[0]
    real = n("GeometryNodeRealizeInstances", {0: gi["Geometry"]}).outputs[0]
    n("NodeGroupOutput", {0: n("GeometryNodeSetPosition", {"Geometry": real, "Position": out}).outputs[0]})
    for i, nd in enumerate(N):
        nd.location = (190 * (i % 10), -170 * (i // 10))
    ng["fr_version"] = VERSION
    return ng


def tie(links, cab, rest) -> None:
    """``links`` (the object with springs, dampers, hoses) follows ``cab``, which stands at ``rest`` from it when it hangs still."""
    mod = links.modifiers.get(GROUP) or links.modifiers.new(GROUP, "NODES")
    mod.node_group = node_group()
    at = {i.name: i.identifier for i in mod.node_group.interface.items_tree if getattr(i, "in_out", "") == "INPUT"}
    getattr(mod.properties.inputs, at["Cab"]).value = cab
    getattr(mod.properties.inputs, at["Rest"]).value = [float(q) for q in rest]
    mod.show_expanded = False
    links["fr_v_at"], links["fr_v_sg"] = tuple(float(q) for q in links.location), (0.0, 0.0, 0.0)       # (its shapes are one mesh now: the paint asks the object)


# ------------------------------------------------------------------------------------------------ tilted forward

def tilt_moves(scene, rig, up: bool = True) -> list:
    """[(joint, value, seconds, starts at)]: the hatch opens, the cab goes over – or back and shut."""
    js, q = VR.joints_of(scene, rig), VR.spec(rig).get("cab") or {}
    tilt, hatch = js.get("cab.tilt"), js.get("cab.hatch")
    if tilt is None or not q.get("tilt", 0) > 0:
        return []
    out, t = [], 0.0
    if up:
        if hatch is not None:
            out.append((hatch, q["hatch"]["far"], HATCH_S, t))
            t += HATCH_S + LAP_S
        out.append((tilt, q["tilt"], TILT_S, t))
    else:
        out.append((tilt, 0.0, TILT_S, t))
        if hatch is not None:
            out.append((hatch, 0.0, HATCH_S, TILT_S + LAP_S))
    return out


def why_not(scene, rig) -> str:
    """Why this cab does not tilt, in words ("" = it does)."""
    if not has(rig):
        return f"'{rig.name}' has no cab on springs of its own"
    if not VR.spec(rig)["cab"].get("tilt"):
        return "This cab stands on rubber mounts and does not tilt: its bonnet opens"
    return "" if tilt_moves(scene, rig) else "Set it up again first: its cab joint is gone"


def _drawn(dg, objs: set) -> list:
    """[(object, shared shape, V, T)] in the world, as shown now."""
    out = []
    for i in dg.object_instances:
        ob = i.object
        owner = i.parent.original if i.is_instance and i.parent is not None else ob.original
        if owner not in objs or ob.type != "MESH" or not len(ob.data.polygons):
            continue
        me = ob.data
        me.calc_loop_triangles()
        V, T = np.empty(3 * len(me.vertices), "f4"), np.empty(3 * len(me.loop_triangles), "i4")
        me.vertices.foreach_get("co", V)
        me.loop_triangles.foreach_get("vertices", T)
        M = np.array(i.matrix_world, float)
        out.append((owner, ob.original, V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], T.reshape(-1, 3)))
    return out


def in_the_way(scene, rig, poses: int = 8) -> list:
    """What the cab would go through on its way over: names, an open door first. Asked with the cab down."""
    from . import build, lamps, vehicles
    bpy.context.view_layer.update()
    sp, js = VR.spec(rig), VR.joints_of(scene, rig)
    q, tilt = sp["cab"], js.get("cab.tilt")
    said = []
    own = {o.get(vehicles.PART): o for o in vehicles._own_objects(rig.top) if vehicles.PART in o}
    for n, words in (("door_fl", "the driver's door is open"), ("door_fr", "the passenger's door is open")):
        d = own.get(n)
        if d is not None and "cab" in own:
            R = (own["cab"].matrix_world.inverted() @ d.matrix_world).to_3x3().normalized()
            if R.to_quaternion().angle > math.radians(1.5):
                said.append(words)
    F = np.array(rig.top.matrix_world, float) @ np.array(VR.frame(rig), float)
    movers = {o for n, o in own.items() if n in ("cab", "door_fl", "door_fr", "mirror_l", "mirror_r", "hatch")}
    if tilt is None or not movers:
        return said
    dg = bpy.context.evaluated_depsgraph_get()
    mine = _drawn(dg, movers)
    if not mine:
        return said
    V = np.concatenate([m[2] for m in mine])
    T = np.concatenate([m[3] + n for m, n in zip(mine, np.cumsum([0, *(len(m[2]) for m in mine[:-1])]))])
    inv = np.linalg.inv(F)
    local = V @ inv[:3, :3].T + inv[:3, 3]
    now = joints.get_value(tilt)
    from ..core.vehicle_rig import turn_about

    def at(a):
        W = F @ turn_about(np.asarray(q["pivot"], float), np.array([0, 1.0, 0]), a - now)
        return local @ W[:3, :3].T + W[:3, 3]
    ways = [at(a) for a in np.linspace(0, q["tilt"], poses + 1)[1:]]
    lo, hi = np.min([w.min(0) for w in ways], 0), np.max([w.max(0) for w in ways], 0)
    links = own.get("cab_links")
    others = {}
    for o in scene.objects:
        if o in movers or o == links or o.type != "MESH" or not o.visible_get() or o.get(vehicles.PART) == "steer" or o.get(build.PROP_KIND) in (lamps.HELPER_KIND, *build.JOINT_KINDS):
            continue
        others[o] = o
    trees = []
    for owner, shape, W, tri in _drawn(dg, set(others)):
        if (W.min(0) > hi).any() or (W.max(0) < lo).any():
            continue
        if owner == own.get("body") and str(shape.get("fr_vehicle_of", "")).startswith("cab") or _rests_on(shape, "cab"):
            continue                                                     # its own bumper and steps: made to clear it
        trees.append((owner, shape, BVHTree.FromPolygons(W.tolist(), tri.tolist())))
    start = BVHTree.FromPolygons(at(now).tolist(), T.tolist())
    trees = [(o, s, t) for o, s, t in trees if not start.overlap(t)]     # what it touches as it stands is no news
    for w in ways:
        if not trees:
            break
        cab = BVHTree.FromPolygons(w.tolist(), T.tolist())
        for o, s, t in [x for x in trees if cab.overlap(x[2])]:
            name = str(s.name).split(" ", 2)[-1].rsplit(" ", 1)[0] if o in own.values() else str(o.get(build.PROP_NAME) or o.name)
            if name not in said:
                said.append(name)
            trees = [x for x in trees if x[2] is not t]
    return said


def _rests_on(shape, kind: str) -> bool:
    return str(shape.get("fr_vehicle_of", "")).startswith(kind)


def add_steps(scene, rig, up: bool = True) -> list:
    """The move as ordinary Move joint steps at the end of the current animation. -> the steps' names."""
    from . import animation
    a = animation.active(scene)
    if a is None:
        a = scene.fresing.animations.add()
        a.name = animation.unique_name(scene, f"{rig.name} cab")
        scene.fresing.animations_index = len(scene.fresing.animations) - 1
    t0 = max((b.start + b.duration + LAP_S for b in a.blocks), default=0.0)
    out = []
    for j, v, seconds, at in tilt_moves(scene, rig, up):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", j.name, round(t0 + at, 2), seconds, "SMOOTH"
        b.name = ("Cab tilts forward" if up else "Cab goes back") if j.name == VR.joints_of(scene, rig)["cab.tilt"].name else "Front hatch opens" if up else "Front hatch shuts"
        b.to_angle = v
        out.append(b.name)
    a.blocks_index = len(a.blocks) - 1
    return out
