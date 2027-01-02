"""The hoist rope reeved in its falls (task 0232, Lifting lane L5): 8 Lifting plan > Equipment > Reeve the rope.

A placed crane's rope runs from its winch drum over the head's lead sheave, down and up through the hook block's
sheaves (``core/lifting_reeve.path``) to the dead end. The app draws it itself:

* **The rope**: one object "FR rope <crane>" – a polyline mesh whose points belong to three vertex groups (drum, head,
  block); a **Hook** modifier per group ties them to the motion empty of the joint that carries that frame (the slew,
  the hook swing, the hoist), and Geometry Nodes sweep a round tube along it. Raising or lowering the hook, luffing,
  telescoping or slewing moves the hooked points: the falls get longer or shorter by themselves, in the view, in a
  Build, in renders and in the render queue – no Python runs per frame, and scripts may be off.
* **The sheaves**: "FR head sheaves <crane>" (child of the hook swing's motion) and "FR block sheaves <crane>" (child
  of the hoist's motion), one disc per sheave (7 + 7 on the AT-100).
* **The drum**: a joint "<crane> · Hoist drum" (moves nothing of the CAD model, sits on the slew) that follows the
  hoist by a table from ``core/spool.py``'s layers (``lifting_reeve.drum_table``): hook 1 m up = falls metres wound on.
  "FR drum <crane>" (barrel, flanges, spokes) turns with it; "FR drum rope <crane>" is the rope on it, its outside
  radius driven by the same table.

Task 0833e: a big crane's block hangs on **two ropes** ("FR rope <crane>" and "FR rope <crane> 2") from two winches on one
shaft, so one drum joint turns both; a rope that runs over guide rollers on its way along the boom (the file's ``guides``) has
a vertex group more for every joint such rollers ride on.

Task 1023d: built-in wheel centres follow the joints. Geometry Nodes place the moving tangents and arcs
between the winding layer and the first fall. The remaining falls stay on the head and block hooks.

Task 0858d: the drum turns with **all the rope paid out**: the hoist's value, an A-frame's payout and what a winch at sea gives
and takes (``follow_winch``: one driver that adds them up before the table). A drum that is a part of the crane's own model
(the file's ``own``, its name ``part``) is moved by the drum joint too.

The CAD's one-piece "HOIST ROPE" part is hidden for good (excluded) and its cable (4 Motion > Cables and paths) goes.
New cranes are reeved when they are placed; cranes of older projects keep their one-piece rope until Reeve the rope.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting_reeve as RV
from . import joints, lifting, logic, swing

ROPE = "FR rope "
HEAD = "FR head sheaves "
BLOCK = "FR block sheaves "
DRUM = "FR drum "
COIL = "FR drum rope "
TAG = "fr_reeved"          # on every object the reeving made: the crane's name
DRUM_JOINT = "Hoist drum"
OWNER = "lifting:rope"


# ---------------------------------------------------------------------------------------------------------------------
# what the crane's file says (or a guess for a crane whose file has no reeving)

def falls_of(data: dict) -> int:
    hb = (data.get("hook_blocks") or [{}])[0]
    n = hb.get("falls") or (data.get("rig") or {}).get("hook", {}).get("falls") or hb.get("sheaves") or 1
    return max(1, int(n))


def ropes_of(data: dict) -> int:
    """How many ropes the crane's block hangs on (1 or 2, task 0833e)."""
    return RV.ropes_in(data.get("reeving") or {}, falls_of(data))


def spec(data: dict, rig, in_model=False) -> dict:
    """The crane file's ``reeving`` table, or one guessed from its rig (an own crane set up before task 0232)."""
    rv = data.get("reeving")
    if isinstance(rv, dict) and "head_r" in rv:
        return rv
    sp = RV.guess(rig)
    if in_model and falls_of(data) == 1 and not getattr(rig, "frame", False):
        # A plain slide gives no route along the boom. A compact winch on
        # the last swing keeps the entire lead under the nose, including
        # when the elbow folds. The dead end stays on the picked axis.
        j = rig.role["hoist"]
        carrier = rig.by[j].get("rides_on")
        if carrier and rig.by[carrier].get("role") == "swing":
            pin = np.asarray(rig._p[j], float)
            gap = float((pin - np.asarray(rig.rig_data["hook"]["point"])) @ rig.up)
            out = pin - rig._p[rig.role["luff"]]
            out -= (out @ rig.up) * rig.up
            if gap > 300 and np.linalg.norm(out) > 1:
                out /= np.linalg.norm(out)
                r = min(110., gap / 10.)
                sp.update(head_r=r, block_r=r, rope_d=r / 10, block_above_hook=.53 * gap,
                          pendant=out.tolist(), drum=dict(joint=carrier, r=r, w=3*r))
                sp["drum"]["centre"] = (pin - 4*r*out - 2*r*rig.up).tolist()
    return sp


# ---------------------------------------------------------------------------------------------------------------------
# small meshes

def _disc(vs, fs, c, u, v, w, r, half, n=24):
    """A closed round disc (cylinder) about axis w through c, radius r, half its width along w."""
    base = len(vs)
    for side in (-half, half):
        for k in range(n):
            a = 2 * math.pi * k / n
            vs.append(c + w * side + r * (u * math.cos(a) + v * math.sin(a)))
    for k in range(n):
        k2 = (k + 1) % n
        fs.append((base + k, base + k2, base + n + k2, base + n + k))
    fs.append(tuple(base + k for k in reversed(range(n))))
    fs.append(tuple(base + n + k for k in range(n)))


def _mesh_object(name: str, vs, fs, coll, material=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, p)) for p in vs], [], fs)
    me.update()
    for p in me.polygons:
        p.use_smooth = False
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if material is not None:
        ob.data.materials.append(material)
    return ob


def _keep_on(ob, target) -> None:
    """Parent ``ob`` to ``target`` and keep where it is now."""
    ob.parent = target
    ob.matrix_parent_inverse = target.matrix_world.inverted()


def _material(kind: str):
    from . import materials
    try:
        if kind == "rope":
            return materials.ensure_material("Hoist rope", "galvanized", "")
        if kind == "sheave":
            return materials.ensure_material("Sheaves", "steel_machined", "")
        return materials.ensure_material("Winch drum", "paint_satin", "RAL 9005")
    except Exception:  # noqa: BLE001 - a look is not worth a failed reeving
        return None


def _tube_tree(name: str, radius: float):
    from . import flex
    ng = bpy.data.node_groups.get(name)
    if ng is not None:
        bpy.data.node_groups.remove(ng)
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = flex._Nodes(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    curve = b.new("GeometryNodeMeshToCurve")
    # Hook weights and interpolation fields live on the centreline only.
    # Do not copy each one eight times to the surface of the tube.
    clear = b.new("GeometryNodeRemoveAttribute")
    clear.inputs["Pattern Mode"].default_value = "Wildcard"
    clear.inputs["Name"].default_value = "*"
    b.link(gin.outputs[0], clear.inputs["Geometry"])
    b.link(clear.outputs[0], curve.inputs["Mesh"])
    circle = b.new("GeometryNodeCurvePrimitiveCircle")
    circle.inputs["Resolution"].default_value = 8
    circle.inputs["Radius"].default_value = float(radius)
    # task 0807c: each point knows its metres from the rope's fixed end (the line's last point): a worn rope's rust
    # and dirt stay where they are on the rope while the hook goes up and down
    from ..core import condition as CO
    par, length = b.new("GeometryNodeSplineParameter"), b.new("GeometryNodeSplineLength")
    back = b.new("ShaderNodeMath")
    back.operation = "SUBTRACT"
    b.link(length.outputs["Length"], back.inputs[0])
    b.link(par.outputs["Length"], back.inputs[1])
    one = b.new("ShaderNodeMath")
    one.operation = "ADD"
    b.link(back.outputs[0], one.inputs[0])
    one.inputs[1].default_value = 1.0
    vec = b.new("ShaderNodeCombineXYZ")
    b.link(one.outputs[0], vec.inputs[0])
    keep = b.new("GeometryNodeStoreNamedAttribute")
    keep.data_type, keep.domain = "FLOAT_VECTOR", "POINT"
    keep.inputs["Name"].default_value = CO.ROPE_ATTR
    b.link(curve.outputs[0], keep.inputs["Geometry"])
    b.link(vec.outputs[0], keep.inputs["Value"])
    tube = b.new("GeometryNodeCurveToMesh")
    b.link(keep.outputs[0], tube.inputs["Curve"])
    b.link(circle.outputs["Curve"], tube.inputs["Profile Curve"])
    tube.inputs["Fill Caps"].default_value = True
    # Curve to Mesh already marks the two cap rims sharp. Smoothing
    # the faces alone avoids recomputing every edge angle on every move.
    smooth = b.new("GeometryNodeSetShadeSmooth", domain="FACE")
    b.link(tube.outputs[0], smooth.inputs[0])
    b.link(flex._slot(b, smooth.outputs[0]), gout.inputs[0])
    return ng


# ---------------------------------------------------------------------------------------------------------------------
# reeving a crane

def is_reeved(crane) -> bool:
    return bool(crane.reeved) and any(r.obj is not None for r in crane.rope_objects)


def _motion(scene, crane, name: str):
    j = joints.find(scene, lifting.prefix(crane) + name)
    if j is None or j.motion is None:
        raise RuntimeError(f"{crane.name}: its joint '{name}' is gone – the rope cannot be reeved.")
    return j


def _frames(scene, crane, rig, sp, vals):
    """World matrices (m) of the frames now: their origins on the head axle, the block axle, the drum's and each guide
    roller's (a roller on a joint the crane does not have is left out: ``reeve`` then takes the way without rollers)."""
    hoist = rig.role["hoist"]
    head_joint = rig.by[hoist].get("rides_on") or hoist
    drum_joint = (sp.get("drum") or {}).get("joint") or rig.role.get("slew")
    if drum_joint not in rig.by:
        drum_joint = rig.role.get("slew")
    # task 0858b: an A-frame stands in its own plane (x = outboard, y = its hinges' line), its winch on deck
    frame = getattr(rig, "frame", False)
    turn = np.column_stack([rig.out, rig.n, rig.up]) if frame else np.eye(3)
    if frame and head_joint == rig.payout_joint:
        head_joint = rig.by[head_joint].get("rides_on") or head_joint
    root = np.array(crane.root.matrix_world)
    head_c = np.asarray(rig._p[hoist], float)
    hook = np.asarray(rig.rig_data["hook"]["point"], float)
    block_c = hook + (rig.up if frame else np.array([0.0, 0.0, 1.0])) * float(sp.get("block_above_hook", 800.0))
    if sp.get("pendant"):
        r = sp["head_r"]
        out = np.asarray(sp["pendant"])
        turn = np.column_stack([out, np.cross(rig.up, out), rig.up])
        head_c = head_c - r * out - 2*r * rig.up
        block_c = hook - r * out + sp["block_above_hook"] * rig.up
    drum_c = np.asarray(sp["drum"]["centre"], float)
    out = {}
    rows = [("head", head_joint, head_c), ("block", hoist, block_c), ("drum", drum_joint, drum_c)]
    rows += [(f"guide {k}", str(q["joint"]), np.asarray(q["centre"], float)) for k, q in enumerate(sp.get("guides") or [], 1)
             if q["joint"] in rig.by]
    for key, jn, c in rows:
        M = rig.motion(jn, vals)                         # mm, model frame, relative to the CAD pose
        F = np.eye(4)
        F[:3, :3] = M[:3, :3] @ turn
        F[:3, 3] = (M[:3, :3] @ c + M[:3, 3]) / 1000.0
        out[key] = (root @ F, jn)
    return out


@swing.hangs_straight
def reeve(scene, crane) -> dict:
    """Reeve the crane's rope (again): the objects, the drum joint and its table. Returns a summary dict."""
    from . import lifting_hook_choice as HC
    if lifting.old_rope(crane):                          # task 0833e: the new falls do not fit through its old head
        raise ValueError(lifting.old_rope(crane))
    fixed = HC.in_use(crane)
    if fixed:                                            # task 0833e: the rope is drawn with its own hook on it
        HC.hang(scene, crane, False)
    try:
        return _reeve(scene, crane)
    finally:
        if fixed:
            HC.hang(scene, crane, True)


def _reeve(scene, crane) -> dict:
    rig = lifting.rig_of(crane)
    data = lifting.item_at(lifting.path_of(crane)).data
    sp = spec(data, rig, crane.in_ship)
    falls = falls_of(data)
    rv = RV.from_data(sp, falls)
    unreeve(scene, crane, keep_cad=True)
    # Installing the drum table clears the bake (joints.set_table).
    # Do that before reading the wheel frames, so the hook inverses,
    # drum and node offsets are all bound in the same pose.
    from . import animation
    if not joints.in_batch(scene) and animation.has_keys(scene):
        animation.clear_keys(scene)
    lifting._update()
    vals = lifting.values(scene, crane)
    fr = _frames(scene, crane, rig, sp, vals)
    if len(fr) < 3 + len(rv.guides):
        rv.guides = ()
        fr = {k: v for k, v in fr.items() if k in ("head", "block", "drum")}
    targets = {k: _motion(scene, crane, jn).motion if jn else crane.root for k, (_M, jn) in fr.items()}
    H, B, D = (fr[k][0] for k in ("head", "block", "drum"))
    s = float(np.linalg.norm(H[:3, 0]))                  # the root's scale (1 for the built-ins)

    def local(M, p):
        return (np.linalg.inv(M) @ np.r_[p, 1.0])[:3] / s
    coll = crane.root.users_collection[0] if crane.root.users_collection else scene.collection
    made = []
    # the rope – or two, task 0833e
    tube = _tube_tree("FR rope tube " + crane.name, rv.rope_d / 2.0 * s)
    drums = _drum(scene, crane, rig, rv, D, s, targets["drum"], coll)
    n_pts = 0
    for k in range(rv.ropes):
        pts = RV.path(rv, local(H, D[:3, 3]), local(D, H[:3, 3]), rope=k, frames={key: m for key, (m, _) in fr.items()})
        n_pts += len(pts)
        made.append(_draw_rope(ROPE + crane.name + (f" {k + 1}" if k else ""), pts, fr, targets, s, tube, coll, rv, k, drums[-1]))
    # the sheaves: one disc per sheave, a little bigger than the rope's middle
    smat = _material("sheave")
    for key, M, prefix_ in (("head", H, HEAD), ("block", B, BLOCK)):
        vs, fs = [], []
        u, v, w = M[:3, 0] / s, M[:3, 2] / s, M[:3, 1] / s
        for fr_, y, r in RV.sheave_list(rv):
            if fr_ != key:
                continue
            c = (M @ np.r_[0.0, y * s, 0.0, 1.0])[:3]
            pitch = rv.head_pitch if key == "head" else rv.block_pitch
            _disc(vs, fs, c, u, v, w, (r + rv.rope_d * 0.9) * s, 0.42 * pitch * s)
        if key == "head" and sp.get("pendant"):
            # A yoke from the slide pin to both axles, outside the flanges.
            r = rv.head_r * s
            pin = M[:3, 3] + r*(u + 2*v)
            for axle in (M[:3, 3], D[:3, 3]):
                _disc(vs, fs, axle, u, v, w, .19*r, 2.25*r, n=12)
                arm = pin - axle
                length = np.linalg.norm(arm)
                axis = arm / length
                for sign in (-1, 1):
                    _disc(vs, fs, axle + .5*arm + sign*2.15*r*w, w, np.cross(axis, w), axis, .13*r, length/2, n=12)
            _disc(vs, fs, pin, u, v, w, .23*r, 2.3*r, n=12)
        if vs:
            ob = _mesh_object(prefix_ + crane.name, vs, fs, coll, smat)
            _keep_on(ob, targets[key])
            made.append(ob)
    # the drum: a joint that turns with the hoist by a table, the barrel and the rope on it
    made += drums
    for ob in made:
        ob[TAG] = crane.name
        ob.hide_select = True
    for ob in made:
        r = crane.rope_objects.add()
        r.obj = ob
    _hide_cad_rope(scene, crane, data)
    crane.reeved = True
    crane.falls = falls
    from . import lifting_hook_choice
    lifting_hook_choice.show(scene, crane)
    from . import condition                            # task 0807b: a worn crane's rope is greasy and a little rusty
    condition.follow(scene, crane.root)
    lifting._update()
    return {"falls": falls, "head": rv.ropes * rv.head, "block": rv.ropes * rv.block, "dead_end": rv.dead_end, "points": n_pts, "ropes": rv.ropes,
            "guessed": bool(sp.get("guessed"))}


def _tangents(rope, pts, fr, targets, rv, which, coil, s):
    """Solve the common tangents after the hooks, before sweeping the tube.

    Object transforms and winding radius are single values. Only the choice
    of wheel and the interpolation along its arc are fields. No Python
    handlers, driver expressions or per-frame mesh rebuilds are needed.
    """
    from . import flex
    wheels = list(RV.lead_wheels(rv, which, rv.drum_r))
    end = next(i for i, (k, _) in enumerate(pts) if k == "block")
    slots = {key: i for i, (key, *_) in enumerate(wheels)}
    ids = [slots[k] for k, _ in pts[:end]]
    # Keep a fixed topology. First and last points are always the two contacts.
    times = np.zeros(len(pts))
    for k in range(1, len(wheels)):
        first, count = ids.index(k), ids.count(k)
        times[first:first+count] = np.linspace(0., 1., count)
    for name, kind, values in (("fr_wheel", "INT", ids + [0] * (len(pts) - end)),
                               ("fr_arc", "FLOAT", times)):
        attr = rope.data.attributes.new(name, kind, "POINT")
        attr.data.foreach_set("value", np.asarray(values, np.int32 if kind == "INT" else np.float32))

    ng = bpy.data.node_groups.new("FR tangents " + rope.name, "GeometryNodeTree")
    for io in ("INPUT", "OUTPUT"):
        ng.interface.new_socket("Geometry", in_out=io, socket_type="NodeSocketGeometry")
    b = flex._Nodes(ng)

    def wire(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            b.link(value, socket)
        else:
            socket.default_value = value

    def math_node(op, *args):
        node = b.new("ShaderNodeMath", operation=op)
        for arg, socket in zip(args, node.inputs):
            wire(arg, socket)
        return node.outputs[0]

    def vec(op, a, other=None):
        node = b.new("ShaderNodeVectorMath", operation=op)
        wire(a, node.inputs[0])
        if other is not None:
            wire(other, node.inputs["Scale" if op == "SCALE" else 1])
        return node.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]

    info = {}
    for ob in {targets[key] for key, *_ in wheels} | {coil}:
        node = b.new("GeometryNodeObjectInfo", transform_space="RELATIVE")
        node.inputs["Object"].default_value = ob
        info[ob] = node.outputs

    def transform(key, direction=None):
        ob = targets[key]
        kind = "Direction" if direction is not None else "Point"
        node = b.new("FunctionNodeTransform" + kind)
        M = np.linalg.inv(np.array(ob.matrix_world)) @ fr[key][0]
        node.inputs[0].default_value = M[:3, 3 if direction is None else direction]
        b.link(info[ob]["Transform"], node.inputs["Transform"])
        return node.outputs[0]

    axis = vec("NORMALIZE", transform("head", 1))
    plumb = vec("NORMALIZE", transform("head", 0))

    def rotate(v, angle):
        node = b.new("ShaderNodeVectorRotate", rotation_type="AXIS_ANGLE")
        b.link(v, node.inputs["Vector"])
        b.link(axis, node.inputs["Axis"])
        b.link(angle, node.inputs["Angle"])
        return node.outputs[0]

    # The winding frame (X, Z, Y) is reflected. Blender decomposes the
    # transform with signed scales. Its X magnitude is the outside radius.
    split = b.new("ShaderNodeSeparateXYZ")
    b.link(info[coil]["Scale"], split.inputs[0])
    rd = math_node("MAXIMUM", (rv.drum_r + rv.rope_d/2) * s,
                   math_node("SUBTRACT", math_node("ABSOLUTE", split.outputs[0]), rv.rope_d/2 * s))
    centres = [transform(key) for key, *_ in wheels]
    radii = [rd] + [r*s for _, r, _, _ in wheels[1:]]
    normals = []
    for i, (a, z) in enumerate(zip(centres, centres[1:])):
        delta = vec("SUBTRACT", z, a)
        if i and radii[i] == radii[i+1]:
            normal = vec("NORMALIZE", vec("CROSS_PRODUCT", delta, axis))
        else:
            # In the wheel plane rotate the line of centres by acos((r1-r2)/distance).
            diff = math_node("SUBTRACT", radii[i+1], radii[i])
            angle = math_node("ARCCOSINE", math_node("DIVIDE", diff, vec("LENGTH", delta)))
            normal = vec("SCALE", rotate(vec("NORMALIZE", delta), angle), -1.)
        normals.append(normal)
    # Interpolate by angle, taking the short arc across the atan2 seam.
    normals.append(plumb)
    start = [normals[0], *normals[:-1]]

    def field(name, kind):
        node = b.new("GeometryNodeInputNamedAttribute", data_type=kind)
        node.inputs["Name"].default_value = name
        return node.outputs["Attribute"]

    wheel = field("fr_wheel", "INT")

    def select(values, kind="VECTOR"):
        node = b.new("GeometryNodeIndexSwitch", data_type=kind)
        while len(node.index_switch_items) < len(values):
            node.index_switch_items.new()
        b.link(wheel, node.inputs[0])
        for arg, socket in zip(values, list(node.inputs)[1:]):
            wire(arg, socket)
        return node.outputs[0]

    a, z = select(start), select(normals)
    sine = vec("DOT_PRODUCT", axis, vec("CROSS_PRODUCT", a, z))
    sweep = math_node("ARCTAN2", sine, vec("DOT_PRODUCT", a, z))
    angle = math_node("MULTIPLY", field("fr_arc", "FLOAT"), sweep)
    offset = vec("SCALE", rotate(a, angle), select(radii, "FLOAT"))
    lane = vec("SCALE", axis, select([y*s for _, _, y, _ in wheels], "FLOAT"))
    pos = vec("ADD", select(centres), vec("ADD", offset, lane))
    move = b.new("GeometryNodeSetPosition")
    b.link(b.new("NodeGroupInput").outputs[0], move.inputs["Geometry"])
    b.link(math_node("LESS_THAN", b.new("GeometryNodeInputIndex").outputs[0], end), move.inputs["Selection"])
    b.link(pos, move.inputs["Position"])
    b.link(move.outputs[0], b.new("NodeGroupOutput").inputs[0])
    mod = rope.modifiers.new("FR rope tangents", "NODES")
    mod.node_group = ng


def _draw_rope(name: str, pts, fr: dict, targets: dict, s: float, tube, coll, rv, which, coil):
    """One rope's object: its line (``core/lifting_reeve.path``), a hook on every joint that carries points of it, the tube."""
    world = [fr[f][0] @ np.r_[p * s, 1.0] for f, p in pts]
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, w[:3])) for w in world], [(i, i + 1) for i in range(len(world) - 1)], [])
    me.update()
    rope = bpy.data.objects.new(name, me)
    coll.objects.link(rope)
    mat = _material("rope")
    if mat is not None:
        # on the object: the tube its nodes make brings an empty slot of its own that hides the mesh's (task 0807b: the
        # rope was plain white)
        rope.data.materials.append(None)
        rope.material_slots[0].link = "OBJECT"
        rope.material_slots[0].material = mat
    # rollers that ride on one joint share one hook (each hook goes over the whole line at every frame)
    first = {}
    for f in sorted((k for k in fr if k.startswith("guide")), key=lambda k: int(k.split()[1])):
        first.setdefault(targets[f], f)
    group = {f: first.get(targets[f], f) if f.startswith("guide") else f for f in fr}
    for key in dict.fromkeys(["drum", "head", "block"] + list(first.values())):
        vg = rope.vertex_groups.new(name=key)
        vg.add([i for i, (f, _p) in enumerate(pts) if group[f] == key], 1.0, "REPLACE")
        m = rope.modifiers.new(f"FR hook {key}", "HOOK")
        m.object = targets[key]
        m.vertex_group = key
        m.falloff_type = "NONE"
        m.matrix_inverse = targets[key].matrix_world.inverted() @ rope.matrix_world
    if rv.head_centre and rv.guides:
        _tangents(rope, pts, fr, targets, rv, which, coil, s)
    gn = rope.modifiers.new("FR rope tube", "NODES")
    gn.node_group = tube
    return rope


def travel_limit(scene, crane, hoist):
    """Usable travel in metres, with the three reserve turns left on the drum."""
    hj = joints.find(scene, lifting.prefix(crane) + hoist)
    return min(max(joints.limits(hj)[1] if hj.use_limits else 60., 1.), 300.)


def _drum(scene, crane, rig, rv, D, s, carrier, coll) -> list:
    hoist = rig.role["hoist"]
    hmax = travel_limit(scene, crane, hoist)
    table = RV.drum_table(rv, hmax)
    origin = Vector(tuple(D[:3, 3]))
    axis = Vector(tuple(D[:3, 1])).normalized()
    name = lifting.prefix(crane) + DRUM_JOINT
    old = joints.find(scene, name)
    if old is not None:
        _remove_joint(scene, name)
    own = own_drum_part(scene, crane, spec(lifting.item_at(lifting.path_of(crane)).data, rig)["drum"]) if rv.own_drum else None
    j = joints.create(scene, "ROTATE", [own] if own is not None else [], origin, axis, name=name, base=carrier, allow_empty=True)
    j = joints.find(scene, name)
    j.use_limits = False
    joints.set_table(scene, j, lifting.prefix(crane) + hoist, table.hoist, table.angle, OWNER)
    j = joints.find(scene, name)
    lifting._update()
    turn = j.motion
    u, v, w = D[:3, 0] / s, D[:3, 2] / s, D[:3, 1] / s
    c = D[:3, 3]
    vs, fs = [], []
    mids = (0.0,) if rv.ropes < 2 else (-rv.drum_y, rv.drum_y)                   # two winches side by side on one shaft
    for ym in mids:
        cy = c + w * ym * s
        _disc(vs, fs, cy, u, v, w, rv.drum_r * s, rv.drum_w / 2 * s)             # barrel
        for side in (-1, 1):                                                     # flanges
            _disc(vs, fs, cy + w * side * (rv.drum_w / 2 + 0.02) * s, u, v, w,
                  (float(table.outside.max()) + rv.rope_d) * s, 0.02 * s)
        for k in range(4):                                                       # spokes on the flanges: it turns
            a = k * math.pi / 2
            d = u * math.cos(a) + v * math.sin(a)
            for side in (-1, 1):
                p = cy + w * side * (rv.drum_w / 2 + 0.045) * s + d * rv.drum_r * 0.6 * s
                _disc(vs, fs, p, u, v, w, 0.03 * s + 0.08 * rv.drum_r * s, 0.008 * s, n=8)
    drum = []                                                # (task 0858b: the crane's own drum is a part of its model)
    if not rv.own_drum:
        drum = [_mesh_object(DRUM + crane.name, vs, fs, coll, _material("drum"))]
        _keep_on(drum[0], turn)
    # the rope on the drum: a unit cylinder about local z, scaled out to the rope's outside radius by a table driver
    vs, fs = [], []
    for ym in mids:
        _disc(vs, fs, np.array([0.0, 0.0, ym * s]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0]), np.array([0, 0, 1.0]), 1.0,
              rv.drum_w / 2 * s * 0.98, n=32)
    coil = _mesh_object(COIL + crane.name, vs, fs, coll, _material("rope"))
    F = np.eye(4)
    F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = u, v, w, c
    coil.matrix_world = Matrix(F.tolist())
    lifting._update()
    _keep_on(coil, turn)
    src = joints.find(scene, lifting.prefix(crane) + hoist).motion      # look it up again: the joint list grew
    for i in (0, 1):
        fc = coil.driver_add("scale", i)
        joints._table_driver(fc, src, joints.Map(xs=table.hoist, ys=table.outside * s), 0.0)
    crane.rope_objects.add().obj = coil                     # (for ``follow_winch``; ``_reeve`` lists what it made itself)
    follow_winch(scene, crane)
    crane.rope_objects.remove(len(crane.rope_objects) - 1)
    return drum + [coil]


def _inputs(scene, crane) -> list:
    """[(object, data path)] whose sum is the way the hook block has gone down by rope: the hoist first."""
    from . import winch_sea
    try:
        rig = lifting.rig_of(crane)
    except Exception:  # noqa: BLE001 - its file is gone: the hoist alone, as it was
        return []
    p = lifting.prefix(crane)
    hj = joints.find(scene, p + str(rig.role.get("hoist")))
    if hj is None or hj.motion is None:
        return []
    out = [(hj.motion, joints.COUPLING_PATH)]
    if winch_sea.is_on(hj.motion):
        out.append((hj.motion, f"{winch_sea.PATH}[{winch_sea.AXIS}]"))
    pay = joints.find(scene, p + rig.payout_joint) if getattr(rig, "frame", False) and rig.payout_joint else None
    if pay is not None and pay.motion is not None and pay.follows:
        out.append((pay.motion, "location[2]"))
    return out


def follow_winch(scene, crane) -> bool:
    """The drum and the rope on it read everything that pays rope out now. True: something was written."""
    j = joints.find(scene, lifting.prefix(crane) + DRUM_JOINT)
    if j is None or j.motion is None or j.couple_table != OWNER or joints.TABLE not in j.motion:
        return False
    src = _inputs(scene, crane)
    if not src:
        return False
    xs = np.array(j.motion[joints.TABLE], float).reshape(-1, 2)[:, 0]
    k = joints.table_keys(xs, xs)[2]
    curves = [fc for fc in (j.motion.animation_data.drivers if j.motion.animation_data else ())]
    for r in crane.rope_objects:
        if r.obj is not None and r.obj.name.startswith(COIL) and r.obj.animation_data is not None:
            curves += [fc for fc in r.obj.animation_data.drivers if fc.data_path == "scale"]
    done = False
    for fc in curves:
        now = [(v.targets[0].id, v.targets[0].data_path) for v in fc.driver.variables]
        if now == src or not len(fc.keyframe_points):
            continue
        keep = [tuple(m.coefficients) for m in fc.modifiers if m.type == "GENERATOR"]
        joints._scripted(fc, [ob for ob, _p in src], joints.expression([k] * len(src), joints.BIAS), [p for _ob, p in src])
        for c in keep:
            joints._take_off(fc, -c[0])
        done = True
    if done:
        j.motion.update_tag()
    return done


def joint_written(scene, j) -> None:
    """``joints`` wrote the drum joint's drivers anew: they read the hoist alone."""
    if not j.name.endswith(lifting.SEP + DRUM_JOINT):
        return
    c = lifting.crane_named(scene, j.name[:-len(lifting.SEP + DRUM_JOINT)])
    if c is not None and c.root is not None:
        follow_winch(scene, c)


def own_drum_part(scene, crane, drum: dict):
    """The winch drum that is a part of the crane's own model: by its name in the file, else (a file from before task 0858d) the
    part at the drum's middle with the drum's round face. None: not found, it stands still as before."""
    from . import build
    from . import setup_crane as SC
    at = lifting.to_world(crane, drum["centre"])
    want, best = str(drum.get("part") or ""), None
    vals = lifting.values(scene, crane)
    jn = drum.get("joint")
    rig = lifting.rig_of(crane)
    if jn in rig.by:
        M = rig.motion(jn, vals)
        at = lifting.to_world(crane, (M @ np.r_[np.asarray(drum["centre"], float), 1.0])[:3])
    for ob in lifting.crane_objects(scene, crane):
        if ob.get(TAG) is not None or (str(ob.get(build.PROP_NAME, ob.name)) != want if want else
                                       ob.type != "MESH" or ob.get(build.PROP_KIND) != "part"):
            continue
        parts = SC.parts_of([ob])
        if not parts:
            continue
        lo, hi = build.world_bounds(parts)
        off = float(np.linalg.norm((np.asarray(lo) + np.asarray(hi)) / 2.0 - at))
        if not want:
            r = float(drum.get("r") or 0.0) / 1000.0
            if off > r or r <= 0.0 or abs(SC.drum_size(ob)[0] - r) > 0.02 * r:
                continue
        if best is None or off < best[0]:
            best = (off, ob)
    return best[1] if best is not None else None


def _hide_cad_rope(scene, crane, data) -> None:
    from . import paths, sheet
    s = scene.fresing
    p = lifting.prefix(crane)
    for i in reversed(range(len(s.cables))):
        if s.cables[i].name.startswith(p):
            paths.remove(scene, i)
    m = sheet.Model(scene, lifting.sheet_of(data), root=crane.root, prefix=p)
    parts = []
    for cab in (data.get("rig") or {}).get("cables") or []:
        parts += m.by_name.get(cab.get("part", ""), [])
    if parts:
        logic.exclude(parts)


def _remove_joint(scene, name: str) -> None:
    s = scene.fresing
    j = joints.find(scene, name)
    if j is None:
        return
    for ob in (j.motion, j.frame):
        for ch in list(ob.children) if ob is not None else ():
            if ch.get(TAG):
                ch.parent = None
    if joints.members(j):                                    # (task 0858d: the crane's own drum goes back to what it sat on)
        joints.remove(scene, j)
        return
    for ob in (j.motion, j.frame):
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    idx = next(i for i, x in enumerate(s.joints) if x.name == name)
    s.joints.remove(idx)
    s.joints_index = max(0, min(s.joints_index, len(s.joints) - 1))


def unreeve(scene, crane, keep_cad: bool = False) -> int:
    """Take the reeving away: its objects, their node trees and the drum joint. ``keep_cad`` False: the CAD rope part
    shows again (it stays a plain part; Place again makes it a cable)."""
    n = 0
    trees = []
    for r in crane.rope_objects:
        ob = r.obj
        if ob is None:
            continue
        for m in ob.modifiers:
            if m.type == "NODES" and m.node_group is not None:
                trees.append(m.node_group)
        me = ob.data if ob.type == "MESH" else None
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
        n += 1
    for ng in trees:
        try:
            if ng.users == 0:
                bpy.data.node_groups.remove(ng)
        except ReferenceError:
            pass
    crane.rope_objects.clear()
    _remove_joint(scene, lifting.prefix(crane) + DRUM_JOINT)
    if not keep_cad and crane.root is not None:
        data = lifting.item_at(lifting.path_of(crane)).data
        from . import sheet
        m = sheet.Model(scene, lifting.sheet_of(data), root=crane.root, prefix=lifting.prefix(crane))
        back = [ob for cab in (data.get("rig") or {}).get("cables") or [] for ob in m.by_name.get(cab.get("part", ""), [])]
        if back:
            logic.exclude(back, excluded=False)
    crane.reeved = False
    return n


# ---------------------------------------------------------------------------------------------------------------------
# reading it back (PC check, tour, tests)

def rope_object(crane):
    return next(iter(rope_objects(crane)), None)


def rope_objects(crane) -> list:
    """The drawn rope, or both of a crane whose block hangs on two."""
    return [r.obj for r in crane.rope_objects if r.obj is not None and r.obj.name.startswith(ROPE)]


def evaluated_points(scene, crane) -> np.ndarray:
    """The first rope's centreline on this crane, in world metres."""
    return evaluated_line(rope_object(crane))


def evaluated_line(ob) -> np.ndarray:
    """Read one rope after hooks and moving tangents, before the tube is swept (world metres)."""
    tube = ob.modifiers["FR rope tube"]
    keep = tube.show_viewport
    tube.show_viewport = False
    try:
        lifting._update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        co = np.empty(len(ev.data.vertices) * 3, np.float32)
        ev.data.vertices.foreach_get("co", co)
        M = np.array(ev.matrix_world)
        return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    finally:
        tube.show_viewport = keep
        lifting._update()


def falls_drawn(scene, crane) -> int:
    """How many straight pieces of the drawn rope (of both, when there are two) run between a head and a block point."""
    n = 0
    for ob in rope_objects(crane):
        grp = {}
        for v in ob.data.vertices:
            for g in v.groups:
                grp[v.index] = ob.vertex_groups[g.group].name
        for i in range(len(ob.data.vertices) - 1):
            if {grp.get(i), grp.get(i + 1)} == {"head", "block"}:
                n += 1
    return n


def sheaves_drawn(crane) -> tuple[int, int]:
    """(head discs, block discs) of the drawn sheaves (24-sided discs: 26 faces each)."""
    out = []
    for prefix_ in (HEAD, BLOCK):
        ob = next((r.obj for r in crane.rope_objects if r.obj is not None and r.obj.name.startswith(prefix_)), None)
        out.append(len(ob.data.polygons) // 26 if ob is not None else 0)
    return out[0], out[1]


def drum_angle(scene, crane) -> float:
    j = joints.find(scene, lifting.prefix(crane) + DRUM_JOINT)
    return joints.get_value(j) if j is not None else 0.0


def check(scene, crane, travel: float = 1.0) -> str:
    """The reeving as drawn: its falls, its sheaves, and the rope wound on when the hook goes up ``travel`` m (the
    drum's turn x the rope's radius on it within a layer step of falls x travel). Raises ValueError."""
    if not is_reeved(crane):
        raise ValueError(f"{crane.name}: the rope is not reeved")
    data = lifting.item_at(lifting.path_of(crane)).data
    rig = lifting.rig_of(crane)
    falls = falls_of(data)
    rv = RV.from_data(spec(data, rig, crane.in_ship), falls)
    got = falls_drawn(scene, crane)
    if got != falls:
        raise ValueError(f"{got} falls drawn, the hook block has {falls}")
    hs, bs = sheaves_drawn(crane)
    if (hs, bs) != (rv.ropes * rv.head, rv.ropes * rv.block):
        raise ValueError(f"{hs} + {bs} sheaves drawn, the reeving needs {rv.ropes * rv.head} + {rv.ropes * rv.block}")
    hoist = rig.role["hoist"]
    was = lifting.values(scene, crane)
    h0 = float(was.get(hoist, 0.0))
    up = h0 - travel * 1000.0 if h0 - travel * 1000.0 >= 0 else h0 + travel * 1000.0
    try:
        p0 = evaluated_points(scene, crane)
        a0 = drum_angle(scene, crane)
        lifting.set_values(scene, crane, {hoist: up})
        p1 = evaluated_points(scene, crane)
        a1 = drum_angle(scene, crane)
    finally:
        lifting.set_values(scene, crane, {hoist: h0})
    length = lambda p: float(np.sum(np.linalg.norm(np.diff(p, axis=0), axis=1)))   # noqa: E731
    dl = abs(length(p1) - length(p0))                    # the rope between drum and dead end: falls x travel
    want = rv.falls * travel                             # (one rope's: each of two winds half of the falls)
    if abs(dl - want) > 0.01 * want + 0.05:
        raise ValueError(f"the drawn rope changed by {dl:.3f} m for {travel:g} m of hook travel, not {want:g} m")
    turned = abs(a1 - a0)
    r_lo = rv.drum_r + rv.rope_d / 2
    r_hi = r_lo + 60 * rv.rope_d
    if turned <= 0 or not (r_lo - 1e-6 <= want / turned <= r_hi):
        raise ValueError(f"the drum turned {math.degrees(turned):.0f}° for {want:g} m of rope")
    two = f" on {rv.ropes} ropes" if rv.ropes > 1 else ""
    return (f"{crane.name}: {falls} falls{two} over {hs} + {bs} sheaves, dead end on the {rv.dead_end}; hook "
            f"{travel:g} m: rope {dl:.3f} m, drum {math.degrees(abs(a1 - a0)):.0f}°")


def web_objects(scene) -> list:
    """Task 0613a / 0735, for the web 3D page (``web3d.hooks``): the sheaves and the drum with its rope. The rope between
    them hangs on hook modifiers: ``web3d_rope`` draws it."""
    return [ob for ob in scene.objects if ob.get(TAG) and ob.type == "MESH"
            and not any(m.type == "HOOK" for m in ob.modifiers)]


WEB_PARTS = web_objects
