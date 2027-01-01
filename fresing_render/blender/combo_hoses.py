"""The hoses and cables between a truck and its trailer (task 0884c).

One object per pair, "FR hoses <pair>": its Geometry Nodes read two empties – one on the truck, one on the trailer – and draw every hose between
them, so it follows whatever moves either of them and nothing runs in Python while a film plays. Behind a cab the air and light lines are
coiled: they stretch and shrink by their windings, whose length stays the same; at a drawbar or a tow ball they are plain and hang.

*Never through the cab or the trailer:* every line leaves the wall straight (``OFF``), and when the trailer is folded so far that the straight way
would cut its front corner, it goes round that corner (the taut-string way: it changes without a jump).
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from ..core import vehicle_combos as C
from . import build, logic
from . import vehicle_rig as VR
from .lamps import HELPER_KIND

TAG = "fr_hoses"                    # on the object and its two empties: the pair's name
GROUP = "FR hose"
OFF = 0.12                          # m a line leaves a wall straight
COIL = 0.045                        # m: a winding's radius when nothing pulls
VERSION = 1
# (name, colour, how thick) of the lines of a semi-trailer, a drawbar trailer and a car's trailer
RED, YELLOW, BLACK = ("red", (0.55, 0.02, 0.02)), ("yellow", (0.75, 0.42, 0.01)), ("black", (0.015, 0.015, 0.016))
LINES = {C.FIFTH: [(RED, 0.0065), (YELLOW, 0.0065), (BLACK, 0.0075), (BLACK, 0.006)],
         C.EYE: [(RED, 0.0085), (YELLOW, 0.0085), (BLACK, 0.0095)], C.BALL: [(BLACK, 0.006)]}


def of(scene, c):
    return next((o for o in scene.objects if o.type == "MESH" and o.get(TAG) == c.name), None)


def remove(scene, c) -> None:
    for o in [o for o in scene.objects if o.get(TAG) == c.name]:
        tree = next((m.node_group for m in o.modifiers if m.type == "NODES"), None) if o.type == "MESH" else None
        me = o.data if o.type == "MESH" else None
        bpy.data.objects.remove(o)
        if me is not None and not me.users:
            bpy.data.meshes.remove(me)
        if tree is not None and not tree.users:
            bpy.data.node_groups.remove(tree)


def sweep(scene) -> None:
    """Hoses whose pair is gone (a vehicle was deleted)."""
    from . import vehicle_combos as VC
    names = {c.name for c in VC.living(scene)}
    for name in {o.get(TAG) for o in scene.objects if o.get(TAG)} - names:
        remove(scene, type("Gone", (), {"name": name}))


def seen(scene) -> None:
    """Hoses are shown while the two vehicles are: hidden or deleted, theirs are not seen either. Only the switches of what is there (a live update)."""
    from . import vehicle_combos as VC
    mine = _own(scene)
    alive = {c.name: c for c in VC.living(scene)} if mine else {}
    for ob in mine:
        if ob.animation_data is not None and ob.animation_data.action is not None:      # a film shows and hides them
            continue
        c = alive.get(ob.get(TAG))
        there = c is not None and c.on
        view = there and not any(o.hide_viewport or o.hide_get() for o in (c.puller, c.trailer))
        render = there and not any(o.hide_render for o in (c.puller, c.trailer))
        if ob.hide_viewport == view:
            ob.hide_viewport = not view
        if ob.hide_render == render:
            ob.hide_render = not render


def _own(scene) -> list:
    """The scene's hoses: looked up in the collection's few names, never through every object."""
    names = [f"FR hoses {c.name}" for c in scene.fresing.combos]
    return [o for o in (scene.objects.get(n) for n in names) if o is not None and o.type == "MESH" and TAG in o]


def show(ob, on: bool) -> None:
    if ob is not None:
        ob.hide_viewport = ob.hide_render = not on


def make(scene, c):
    """The pair's hoses, made anew from where the two stand. None = the shapes give no place for them."""
    from . import vehicle_combos as VC
    remove(scene, c)
    sweep(scene)
    pull, rig = VC.rig_of(scene, c.puller), VC.rig_of(scene, c.trailer)
    cp, ht = VC.coupling(pull), VC.hitch(rig)
    q = VC.trailer_of(scene, c)
    ends = _ends(scene, pull, rig, cp, ht, q)
    a, b, carrier, wide, limit = ends
    A = _empty(scene, c, "truck", c.puller, np.array(logic.world(pull.top), float) @ np.array(VR.frame(pull), float), a)
    F = np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float)
    if carrier != rig.top:                                          # on the drawbar: along it
        turn = -C.read(c.data)["angles"][-1] if C.read(c.data)["angles"] else 0.0
        px = float(ht["at"][0]) - q.bar
        R = np.array(Matrix.Translation((px, 0, 0)) @ Matrix.Rotation(turn, 4, "Z") @ Matrix.Translation((-px, 0, 0)))
        F = F @ R
    B = _empty(scene, c, "trailer", carrier, F, b)
    lines = LINES[cp["kind"]]
    ob = bpy.data.objects.new(f"FR hoses {c.name}", bpy.data.meshes.new("FR hoses"))
    ob[TAG], ob[build.PROP_KIND] = c.name, HELPER_KIND
    ob.hide_select = True
    (scene.collection if not c.puller.users_collection else c.puller.users_collection[0]).objects.link(ob)
    long = C.longest(np.array(a) - cp["at"], np.array(b) - ht["at"], None, limit) + 2 * OFF
    if cp["kind"] == C.FIFTH:
        long = max(long, wide / 2 + 0.2 + math.hypot(*(np.array(a) - cp["at"])[:2]))
    tree = _tree(c, A, B, lines, wide, long, cp["kind"] == C.FIFTH)
    ob.modifiers.new("FR hoses", "NODES").node_group = tree
    for (name, rgb), _r in lines:
        m = _material(name, rgb)
        if ob.data.materials.find(m.name) < 0:
            ob.data.materials.append(m)
    show(ob, c.on)
    return ob


def _empty(scene, c, end: str, parent, F, at):
    e = bpy.data.objects.new(f"FR hoses {c.name} {end}", None)
    e[TAG], e[build.PROP_KIND] = c.name, HELPER_KIND
    e.empty_display_size = 0.05
    e.hide_select = e.hide_render = True
    scene.collection.objects.link(e)
    W = np.array(F, float) @ np.array(Matrix.Translation(at))
    e.parent = parent
    e.matrix_basis = Matrix((np.linalg.inv(np.array(logic.world(parent), float)) @ W).tolist())
    e.hide_viewport = True
    return e


def _near(top, F, lo, hi) -> BVHTree | None:
    """The faces of a vehicle in one box of its own frame."""
    from . import vehicle_combos as VC
    inv, Vs, Fs, n = np.linalg.inv(F), [], [], 0
    for me, W in VC.meshes(top):
        M = inv @ W
        box = VC.corners(me) @ M.T
        if (box[:, :3].min(0) > hi).any() or (box[:, :3].max(0) < lo).any():
            continue
        P = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", P)
        me.calc_loop_triangles()
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        P, T = P.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3], T.reshape(-1, 3)
        keep = ((P[T].min(1) <= hi) & (P[T].max(1) >= lo)).all(1)
        Vs.append(P)
        Fs.append(T[keep] + n)
        n += len(P)
    return BVHTree.FromPolygons(np.concatenate(Vs).tolist(), np.concatenate(Fs).tolist()) if Vs else None


def _hit(tree, at, way, far: float):
    if tree is None:
        return None
    p = tree.ray_cast(Vector(at), Vector(way), far)[0]
    return np.array(p) if p is not None else None


def _ends(scene, pull, rig, cp, ht, q) -> tuple:
    """(on the truck, on the trailer – each in its vehicle's frame –, what carries the trailer's end, how wide the trailer's front is, the fold)."""
    FA = np.array(logic.world(pull.top), float) @ np.array(VR.frame(pull), float)
    FB = np.array(logic.world(rig.top), float) @ np.array(VR.frame(rig), float)
    a0, b0 = np.array(cp["at"], float), np.array(ht["at"], float)
    if cp["kind"] == C.FIFTH:
        tree = _near(pull.top, FA, a0 + [-0.5, -0.6, 0.1], a0 + [6.0, 0.6, 2.2])
        got = [p for p in (_hit(tree, a0 + [0.05, y, z], (1, 0, 0), 5.0) for z in (1.0, 0.8, 0.6) for y in (0.25, 0.0, -0.25)) if p is not None]
        walls = [p for p in got if p[0] - a0[0] > q.front + 0.25]     # not something on the frame that the trailer turns over
        a = np.array([min(p[0] for p in walls), 0.0, a0[2] + 0.8]) if walls else a0 + [q.front + 0.9, 0.0, 0.8]
        tree = _near(rig.top, FB, b0 + [-0.5, -0.4, 0.05], b0 + [q.front + 0.6, 0.4, 1.4])
        got = [p for p in (_hit(tree, b0 + [q.front + 0.5, y, z], (-1, 0, 0), 1.2) for z in (0.55, 0.35, 0.2) for y in (0.0, 0.2)) if p is not None]
        b = np.array([got[0][0], 0.0, got[0][2]]) if got else b0 + [q.front, 0.0, 0.25]
        return a, b, rig.top, q.width, q.fold
    tree = _near(pull.top, FA, a0 + [-0.6, -0.8, -0.3], a0 + [2.0, 0.8, 0.8])
    got = [p for p in (_hit(tree, a0 + [-0.5, 0.35, z], (1, 0, 0), 2.0) for z in (0.12, 0.05, 0.22)) if p is not None]
    a = got[0] if got else a0 + [0.05, 0.25, 0.1]
    back = min(0.9, 0.5 * (q.bar or 1.6))
    tree = _near(rig.top, FB, b0 + [-back - 0.3, -0.5, -0.4], b0 + [0.2, 0.5, 0.8])
    p = _hit(tree, b0 + [-back, 0.0, 0.7], (0, 0, -1), 1.2)
    b = p + [0.0, 0.0, 0.02] if p is not None else b0 + [-back, 0.0, 0.06]
    j = VR.joint(scene, rig, "dolly")
    carrier = j.motion if j is not None and j.motion is not None else rig.top
    return a, b, carrier, 0.3, min(q.bar_fold if q.kind == "drawbar" else q.fold, math.radians(80.0))


def _material(name: str, rgb):
    m = bpy.data.materials.get(f"FR hose {name}")
    if m is None:
        m = bpy.data.materials.new(f"FR hose {name}")
        p = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        p.inputs["Base Color"].default_value = (*rgb, 1.0)
        p.inputs["Roughness"].default_value = 0.42
        m.diffuse_color = (*rgb, 1.0)
    return m


# --------------------------------------------------------------------------------------------------------- the nodes

class _Nodes:
    """A few words to write a node tree in."""

    def __init__(self, tree):
        self.t = tree

    def add(self, kind: str, **props):
        n = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def put(self, sock, v) -> None:
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            sock.default_value = v

    def m(self, op: str, a, b=0.0, c=0.0, clamp=False):
        n = self.add("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(n.inputs, (a, b, c)):
            self.put(s, v)
        return n.outputs[0]

    def v(self, op: str, a, b=(0, 0, 0), scale=None):
        n = self.add("ShaderNodeVectorMath", operation=op)
        self.put(n.inputs[0], a)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        else:
            self.put(n.inputs[1], b)
        return n.outputs["Value" if op in ("LENGTH", "DOT_PRODUCT") else "Vector"]

    def xyz(self, a):
        n = self.add("ShaderNodeSeparateXYZ")
        self.put(n.inputs[0], a)
        return n.outputs

    def vec(self, x, y, z):
        n = self.add("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)):
            self.put(s, v)
        return n.outputs[0]

    def pick(self, on, no, yes, kind="FLOAT"):
        n = self.add("GeometryNodeSwitch", input_type=kind)
        for s, v in zip(n.inputs, (on, no, yes)):
            self.put(s, v)
        return n.outputs[0]


SOCKETS = [("Truck end", "Vector", (0, 0, 0)), ("Truck ahead", "Vector", (1, 0, 0)), ("Trailer side", "Float", 0.0), ("Half width", "Float", 1.25),
           ("Long", "Float", 3.0), ("Windings", "Float", 14.0), ("Thick", "Float", 0.007), ("Lift", "Float", 0.0)]


def _group():
    """One hose, in the trailer end's own coordinates: x ahead, its wall at x = 0."""
    g = bpy.data.node_groups.get(GROUP)
    if g is not None and g.get("fr_version") == VERSION:
        return g
    g = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
    g["fr_version"] = VERSION
    for name, kind, value in SOCKETS:
        s = g.interface.new_socket(name, in_out="INPUT", socket_type=f"NodeSocket{kind}")
        s.default_value = value
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = _Nodes(g)
    i, o = N.add("NodeGroupInput").outputs, N.add("NodeGroupOutput")
    a0 = i["Truck end"]
    a1 = N.v("SUBTRACT", a0, N.v("SCALE", i["Truck ahead"], scale=OFF))
    b0 = N.vec(0.0, i["Trailer side"], i["Lift"])
    b1 = N.vec(OFF, i["Trailer side"], i["Lift"])
    ax, ay, az = N.xyz(a1)
    side = N.m("SIGN", ay)
    cy = N.m("MULTIPLY", side, N.m("ADD", i["Half width"], OFF))
    f = N.m("DIVIDE", N.m("SUBTRACT", cy, i["Trailer side"]), N.pick(N.m("LESS_THAN", N.m("ABSOLUTE", N.m("SUBTRACT", ay, i["Trailer side"])), 1e-3),
                                                                     N.m("SUBTRACT", ay, i["Trailer side"]), 1.0))
    f = N.m("MINIMUM", N.m("MAXIMUM", f, 0.02), 0.95)
    bent = N.m("LESS_THAN", ax, OFF)
    straight = N.v("ADD", b1, N.v("SCALE", N.v("SUBTRACT", a1, b1), scale=f))
    down = N.m("DIVIDE", N.m("ABSOLUTE", N.m("SUBTRACT", cy, i["Trailer side"])),
               N.m("ADD", N.m("ABSOLUTE", N.m("SUBTRACT", cy, i["Trailer side"])),
                   N.v("LENGTH", N.v("SUBTRACT", N.vec(ax, ay, 0.0), N.vec(OFF, cy, 0.0)))))
    corner = N.vec(OFF, cy, N.m("ADD", i["Lift"], N.m("MULTIPLY", N.m("SUBTRACT", az, i["Lift"]), down)))
    via = N.pick(bent, straight, corner, "VECTOR")
    line = N.add("GeometryNodeMeshLine", mode="OFFSET")
    line.inputs["Count"].default_value = 5
    curve = N.add("GeometryNodeMeshToCurve")
    N.put(curve.inputs[0], line.outputs[0])
    which = N.add("GeometryNodeIndexSwitch", data_type="VECTOR")
    while len(which.index_switch_items) < 5:
        which.index_switch_items.new()
    N.put(which.inputs[0], N.add("GeometryNodeInputIndex").outputs[0])
    for s, v in zip(list(which.inputs)[1:6], (a0, a1, via, b1, b0)):
        N.put(s, v)
    put = N.add("GeometryNodeSetPosition")
    N.put(put.inputs["Geometry"], curve.outputs[0])
    N.put(put.inputs["Position"], which.outputs[0])
    soft = N.add("GeometryNodeFilletCurve")
    N.put(soft.inputs["Curve"], put.outputs[0])
    for s in soft.inputs:
        if s.name == "Mode":
            s.default_value = "Poly"
    soft.inputs["Radius"].default_value = 0.10
    soft.inputs["Limit Radius"].default_value = True
    soft.inputs["Count"].default_value = 6
    even = N.add("GeometryNodeResampleCurve")
    N.put(even.inputs["Curve"], soft.outputs[0])
    even.inputs["Count"].default_value = 224
    whole = N.add("GeometryNodeCurveLength")
    N.put(whole.inputs[0], even.outputs[0])
    s = whole.outputs[0]
    t = N.add("GeometryNodeSplineParameter").outputs["Factor"]
    tan = N.add("GeometryNodeInputTangent").outputs[0]
    keep = N.add("GeometryNodeCaptureAttribute")                    # the way as it is before it hangs
    N.put(keep.inputs[0], even.outputs[0])
    keep.capture_items.new("FLOAT", "t")
    keep.capture_items.new("VECTOR", "tan")
    N.put(keep.inputs["t"], t)
    N.put(keep.inputs["tan"], tan)
    t, tan = keep.outputs["t"], keep.outputs["tan"]
    # windings: the length of the line stays what it is
    n = N.m("MULTIPLY", i["Windings"], 2.0 * math.pi)
    spare = N.m("SQRT", N.m("MAXIMUM", N.m("SUBTRACT", N.m("MULTIPLY", i["Long"], i["Long"]), N.m("MULTIPLY", s, s)), 0.0))
    r = N.m("MINIMUM", N.m("DIVIDE", spare, N.m("MAXIMUM", n, 1.0)), COIL)
    r = N.m("MULTIPLY", r, N.m("MINIMUM", i["Windings"], 1.0))
    inner = N.m("DIVIDE", N.m("SUBTRACT", t, 0.16), 0.68, clamp=True)
    edge = N.m("MULTIPLY", N.m("DIVIDE", N.m("SUBTRACT", t, 0.13), 0.05, clamp=True), N.m("DIVIDE", N.m("SUBTRACT", 0.87, t), 0.05, clamp=True))
    r = N.m("MULTIPLY", r, edge)
    phi = N.m("MULTIPLY", inner, n)
    n1 = N.v("NORMALIZE", N.v("CROSS_PRODUCT", tan, (0.0, 0.0, 1.0)))
    n2 = N.v("CROSS_PRODUCT", n1, tan)
    ring = N.v("ADD", N.v("SCALE", n1, scale=N.m("MULTIPLY", r, N.m("COSINE", phi))), N.v("SCALE", n2, scale=N.m("MULTIPLY", r, N.m("SINE", phi))))
    # and it hangs: a coil a little, a plain hose as far as its length lets it
    slack = N.m("MAXIMUM", N.m("SUBTRACT", i["Long"], s), 0.0)
    plain = N.m("SQRT", N.m("MULTIPLY", N.m("MULTIPLY", slack, s), 0.375))
    coil = N.m("MULTIPLY", slack, 0.14)
    sag = N.pick(N.m("GREATER_THAN", i["Windings"], 0.5), N.m("MINIMUM", plain, 0.35), N.m("MINIMUM", coil, 0.30))
    hang = N.m("MULTIPLY", N.m("MULTIPLY", N.m("MULTIPLY", t, N.m("SUBTRACT", 1.0, t)), -4.0), sag)
    done = N.add("GeometryNodeSetPosition")
    N.put(done.inputs["Geometry"], keep.outputs[0])
    N.put(done.inputs["Offset"], N.v("ADD", ring, N.vec(0.0, 0.0, hang)))
    circle = N.add("GeometryNodeCurvePrimitiveCircle")
    circle.inputs["Resolution"].default_value = 8
    N.put(circle.inputs["Radius"], i["Thick"])
    tube = N.add("GeometryNodeCurveToMesh")
    N.put(tube.inputs["Curve"], done.outputs[0])
    N.put(tube.inputs["Profile Curve"], circle.outputs[0])
    tube.inputs["Fill Caps"].default_value = True
    # a hose whose truck or trailer is gone, or that was torn apart, is not drawn
    far = N.v("LENGTH", N.v("SUBTRACT", a0, b0))
    ok = N.m("MULTIPLY", N.m("LESS_THAN", far, N.m("ADD", N.m("MULTIPLY", i["Long"], 1.3), 0.3)), N.m("GREATER_THAN", far, 0.02))
    N.put(o.inputs[0], _only(N, ok, tube.outputs[0]))
    return g


def _only(N, on, geo):
    n = N.add("GeometryNodeSwitch", input_type="GEOMETRY")
    N.put(n.inputs[0], on)
    N.put(n.inputs[2], geo)
    return n.outputs[0]


def _tree(c, A, B, lines, wide: float, long: float, coiled: bool):
    t = bpy.data.node_groups.new(f"FR hoses {c.name}", "GeometryNodeTree")
    t.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    t.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = _Nodes(t)
    out = N.add("NodeGroupOutput")
    info = []
    for e in (A, B):
        n = N.add("GeometryNodeObjectInfo", transform_space="RELATIVE")
        n.inputs["Object"].default_value = e
        info.append(n.outputs["Transform"])
    inv = N.add("FunctionNodeInvertMatrix")
    N.put(inv.inputs[0], info[1])
    both = N.add("FunctionNodeMatrixMultiply")
    N.put(both.inputs[0], inv.outputs[0])
    N.put(both.inputs[1], info[0])
    ahead = N.add("FunctionNodeTransformDirection")
    ahead.inputs[0].default_value = (1.0, 0.0, 0.0)
    N.put(ahead.inputs[1], both.outputs[0])
    join = N.add("GeometryNodeJoinGeometry")
    group = _group()
    for k, ((name, rgb), thick) in enumerate(lines):
        y = (k - (len(lines) - 1) / 2) * (0.13 if coiled else 0.07)
        p = N.add("FunctionNodeTransformPoint")
        p.inputs[0].default_value = (0.0, y, 0.0)
        N.put(p.inputs[1], both.outputs[0])
        h = N.add("GeometryNodeGroup")
        h.node_tree = group
        vals = {"Truck end": p.outputs[0], "Truck ahead": ahead.outputs[0], "Trailer side": y, "Half width": wide / 2,
                "Long": long * (1.12 + 0.05 * k), "Windings": 15.0 + k if coiled else 0.0, "Thick": thick, "Lift": 0.0}
        for s, v in vals.items():
            N.put(h.inputs[s], v)
        mat = N.add("GeometryNodeSetMaterial")
        N.put(mat.inputs["Geometry"], h.outputs[0])
        mat.inputs["Material"].default_value = _material(name, rgb)
        t.links.new(mat.outputs[0], join.inputs[0])
    smooth = N.add("GeometryNodeSetShadeSmooth")
    N.put(smooth.inputs["Geometry"], join.outputs[0])
    place = N.add("GeometryNodeTransform")
    for s in place.inputs:
        if s.name == "Mode":
            s.default_value = "Matrix"
    N.put(place.inputs["Geometry"], smooth.outputs[0])
    N.put(place.inputs["Transform"], info[1])
    N.put(out.inputs[0], place.outputs[0])
    return t
