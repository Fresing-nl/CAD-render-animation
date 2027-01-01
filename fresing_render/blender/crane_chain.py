"""The load chain and the trailing cable of a workshop crane (task 0831a; shapes: ``core/workshop_crane_light.py``).

Three kinds of a crane's parts change their shape with a joint. Each is a mesh that stands as at the rig's zero, a **Hook
modifier** that holds some of its points on a joint's motion (as the crane's rope, task 0803c – no Python, no driver, so it
works with scripts off) and, for the first two, a Geometry Nodes modifier that draws from where those points are:

* **chain** – the falls of a chain hoist (and the hand chain): thin tubes. The falls of the load chain hang on the hoist
  joint by ``workshop_crane.hang_rope``, so they lean when the load swings. The nodes draw real **links** along them while the
  active camera is near (nearer than a third of the scene's "Light beyond", 10 m to begin with; Detail "Detailed" /
  "Light" of the props for scale: always / never) and leave the tubes alone when it is far. The links are counted from the
  hook, so they go down with it.
* **feed** – the trailing cable: its last ring hangs on the trolley's (the bridge's) joint; the nodes draw its loops between
  the first ring and the last one, as deep as the cable's length lets them (``core.workshop_crane_light.feed_points``).
* **carry** – the carriers the cable hangs from: held by the same joint with a weight of 0 … 1, so each goes its share of
  the way.

What a part is, is stored on it (``TAG``, JSON): enough to hang it again after a copy or a remake.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np

from . import joints

TAG = "fr_crane_draw"                    # on a part: {"what": "chain" / "feed" / "carry", …}
END = "fr_crane_end"                     # on its points: which end of which fall (chain), of the cable (feed)
HOOK, GROUP = "FR crane cable", "way"    # the Hook modifier of a cable and its carriers, and the points it holds
LINKS, LOOPS = "FR crane chain", "FR crane cable loops"          # the two Geometry Nodes modifiers and their groups
VERSION = 1
NEAR = 1.0 / 3.0                         # links nearer than this share of the scene's "Light beyond"
FINE = 20                                # pieces of the cable's line in one loop, as drawn
RING, WIRE = 8, 5                        # a link's points round its middle line and round its wire


def told(ob) -> dict:
    """What the part is ({} = no chain, cable or carrier)."""
    try:
        d = json.loads(ob.get(TAG) or "{}")
    except (TypeError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


# ----------------------------------------------------------------------------------------------------------------------
# the mesh of a part
# ----------------------------------------------------------------------------------------------------------------------

def wanted(piece) -> bool:
    """Does the core's piece change its shape with a joint (beside the rope's own ends)?"""
    return any(getattr(piece, k, None) is not None for k in ("chain", "feed", "carry"))


def shape(ob, piece) -> None:
    """After a crane's part got its mesh: what the piece is, on the object and on its points. A piece that is none of these
    (any more) loses it all."""
    chain, feed, carry = (getattr(piece, k, None) for k in ("chain", "feed", "carry"))
    n = len(ob.data.vertices)
    for name in (HOOK, *((LINKS,) if chain is None else ()), *((LOOPS,) if feed is None else ())):
        m = ob.modifiers.get(name)
        if m is not None:
            ob.modifiers.remove(m)
    if chain is None and feed is None and carry is None:
        if TAG in ob:
            del ob[TAG]
        if ob.vertex_groups.get(GROUP) is not None:
            ob.vertex_groups.remove(ob.vertex_groups[GROUP])
        return
    if carry is not None:
        ob[TAG] = json.dumps({"what": "carry", "key": carry["key"]})
        _weights(ob, np.asarray(carry["share"], dtype=float))
        return
    from ..core import workshop_crane_light as light
    end = np.zeros(n, dtype=np.int32)
    if chain is not None:                                        # a fall: its upper ring, then its lower one
        ob[TAG] = json.dumps({"what": "chain", "d": float(chain["d"]), "falls": int(chain["falls"])})
        end[:] = 1 + np.arange(n) // 8
    else:
        ob[TAG] = json.dumps({"what": "feed", "key": feed.key, "n": int(feed.n), "cable": float(feed.cable), "r": float(feed.r),
                              "sag": light.SAG})
        rings = feed.n * light.PER + 1
        ring = np.arange(n) // light.SIDES
        ring = np.where(ring < rings, ring, np.where(ring == rings, 0, rings - 1))        # (then its two end caps)
        end[ring == 0], end[ring == rings - 1] = 1, 2
        _weights(ob, (end == 2).astype(float))
    at = ob.data.attributes.get(END) or ob.data.attributes.new(END, "INT", "POINT")
    at.data.foreach_set("value", end)


def _weights(ob, w: np.ndarray) -> None:
    vg = ob.vertex_groups.get(GROUP) or ob.vertex_groups.new(name=GROUP)
    vg.remove(range(len(ob.data.vertices)))
    for v in np.unique(w):
        if v > 0.0:
            vg.add([int(i) for i in np.nonzero(w == v)[0]], float(v), "REPLACE")


# ----------------------------------------------------------------------------------------------------------------------
# hanging it on the joints
# ----------------------------------------------------------------------------------------------------------------------

def hang(scene, ob, joint_of) -> bool:
    """The part's modifiers as they belong. ``joint_of(key)``: the crane's joint "trolley" / "bridge". True when a Hook
    modifier was made or changed."""
    t = told(ob)
    what = t.get("what")
    changed = False
    if what in ("feed", "carry"):
        j = joint_of(t.get("key", ""))
        if j is not None and joints.is_valid(j) and ob.vertex_groups.get(GROUP) is not None:
            inverse = joints.world_of(scene, j.frame).inverted() @ joints.world_of(scene, ob)
            m = ob.modifiers.get(HOOK)
            if m is None or m.type != "HOOK":
                m = ob.modifiers.new(HOOK, "HOOK")
                m.show_in_editmode = m.show_expanded = False
            if (m.object is not j.motion or m.vertex_group != GROUP
                    or max(abs(x - y) for a, b in zip(m.matrix_inverse, inverse) for x, y in zip(a, b)) > 1e-5):
                m.object, m.vertex_group, m.falloff_type, m.strength = j.motion, GROUP, "NONE", 1.0
                m.matrix_inverse = inverse
                changed = True
    if what == "chain":
        m = _nodes(ob, LINKS, _links_group)
        _put(m, "Wire", float(t["d"]))
        _put(m, "Falls", int(t["falls"]))
        detail(ob, scene)
    elif what == "feed":
        m = _nodes(ob, LOOPS, _loops_group)
        for name, v in (("Loops", int(t["n"])), ("Cable", float(t["cable"])), ("Radius", float(t["r"])), ("Sag", float(t["sag"]))):
            _put(m, name, v)
    return changed


def _nodes(ob, name: str, group):
    """The part's nodes modifier, last of the app's (behind the Hook)."""
    m = ob.modifiers.get(name)
    if m is None or m.type != "NODES":
        m = ob.modifiers.new(name, "NODES")
        m.show_expanded = False
    ng = group()
    if m.node_group is not ng:
        m.node_group = ng
    last = max((i for i, x in enumerate(ob.modifiers) if x.type == "HOOK" and x.name.startswith("FR ")), default=-1)
    here = ob.modifiers.find(name)
    if here < last:
        ob.modifiers.move(here, last)
        m = ob.modifiers.get(name)
    return m


def _put(m, name: str, value) -> None:
    from . import props_scale
    props_scale._set(m, m.node_group, name, value)


def detail(ob, scene) -> None:
    """The scene's detail setting on a chain (``props_scale.apply_detail`` calls it too)."""
    from . import props_scale
    m = ob.modifiers.get(LINKS)
    if m is None or m.node_group is None:
        return
    s = scene.fresing
    _put(m, "Mode", props_scale.MODES.get(s.props_detail, 0))
    _put(m, "Distance", float(s.props_far) * NEAR)


class plain:
    """``with plain(obs):`` the chains among ``obs`` are drawn as plain tubes, whatever the camera sees (the 3D page)."""

    def __init__(self, obs):
        self.obs = [ob for ob in obs if TAG in ob and ob.type == "MESH" and ob.modifiers.get(LINKS) is not None]
        self.was = []

    def __enter__(self):
        for ob in self.obs:
            m = ob.modifiers[LINKS]
            item = next(i for i in m.node_group.interface.items_tree if getattr(i, "in_out", "") == "INPUT" and i.name == "Mode")
            self.was.append(getattr(m.properties.inputs, item.identifier).value)
            _put(m, "Mode", 2)
        if self.obs:
            bpy.context.view_layer.update()
        return self

    def __exit__(self, *_):
        for ob, v in zip(self.obs, self.was):
            _put(ob.modifiers[LINKS], "Mode", v)


def is_feed(ob) -> bool:
    """A trailing cable or its carriers, hung on a joint and with no modifier of the user's own."""
    if ob.type != "MESH" or TAG not in ob:
        return False
    m = ob.modifiers.get(HOOK)
    return (m is not None and m.object is not None and told(ob).get("what") in ("feed", "carry")
            and all(x.name in (HOOK, LOOPS) for x in ob.modifiers))


def page_numbers(ob, j) -> tuple:
    """For the 3D page (``core/web3d_doors.py`` "feed"): (the cable's numbers, the joint's way in the part's own
    coordinates)."""
    t = told(ob)
    way = ob.matrix_world.to_3x3().inverted() @ j.frame.matrix_world.to_3x3().col[2]
    way = [round(float(v), 7) for v in way.normalized()]
    if t["what"] == "carry":
        return {"n": 0, "long": 0.0, "cable": 0.0, "sag": 0.0}, way
    v = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", v)
    end = np.empty(len(ob.data.vertices), np.int32)
    ob.data.attributes[END].data.foreach_get("value", end)
    a, b = (v.reshape(-1, 3)[end == k].mean(axis=0) for k in (1, 2))
    return {"n": int(t["n"]), "long": float(np.linalg.norm(b - a)), "cable": float(t["cable"]), "sag": float(t["sag"])}, way


def page_rest(ob) -> np.ndarray:
    """For the 3D page: per point as drawn (its share of the joint's way, how far down its loop it hangs, 0)."""
    t = told(ob)
    if t["what"] == "carry":
        g = ob.vertex_groups[GROUP].index
        share = [next((e.weight for e in v.groups if e.group == g), 0.0) for v in ob.data.vertices]
        return np.column_stack([share, np.zeros((len(share), 2))]).astype(np.float32)
    from ..core import workshop_crane_light as light
    total = int(t["n"]) * FINE
    i = np.repeat(np.arange(total + 1), light.SIDES)
    u = (i % FINE) / FINE
    return np.column_stack([i / total, 4.0 * u * (1.0 - u), np.zeros(len(i))]).astype(np.float32)


# ----------------------------------------------------------------------------------------------------------------------
# the node groups
# ----------------------------------------------------------------------------------------------------------------------

def _group(name: str, sockets) -> tuple:
    """(the group, whether it must be drawn again) – cleared, with its sockets, when it is new or older."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_version") == VERSION:
        return ng, False
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    for label, kind, value in sockets:
        s = ng.interface.new_socket(label, in_out="INPUT", socket_type=kind)
        s.default_value = value
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng["fr_version"] = VERSION
    return ng, True


class _B:
    """Short hands on ``flex._Nodes``: maths on sockets and numbers."""

    def __init__(self, ng):
        from . import flex
        self.b = flex._Nodes(ng)
        self.new, self.link = self.b.new, self.b.link

    def _in(self, sock, v):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, tuple):
            sock.default_value = v
        else:
            self.link(v, sock)

    def math(self, op, *a):
        n = self.new("ShaderNodeMath", operation=op)
        for i, v in enumerate(a):
            self._in(n.inputs[i], v)
        return n.outputs[0]

    def vec(self, op, *a, out="Vector"):
        n = self.new("ShaderNodeVectorMath", operation=op)
        for i, v in enumerate(a):
            self._in(n.inputs["Scale"] if op == "SCALE" and i == 1 else n.inputs[i], v)
        return n.outputs[out]

    def equal(self, sock, value):
        n = self.new("FunctionNodeCompare", data_type="INT", operation="EQUAL")
        self.link(sock, n.inputs["A"])
        n.inputs["B"].default_value = value
        return n.outputs[0]

    def end(self, geometry, value):
        """Where the points of the end ``value`` are: their middle."""
        from . import flex
        named = self.new("GeometryNodeInputNamedAttribute", data_type="INT")
        named.inputs["Name"].default_value = END
        stat = self.new("GeometryNodeAttributeStatistic", data_type="FLOAT_VECTOR", domain="POINT")
        self.link(geometry, stat.inputs["Geometry"])
        self.link(self.equal(flex._sock(named.outputs, "Attribute"), value), stat.inputs["Selection"])
        self.link(self.new("GeometryNodeInputPosition").outputs[0], flex._sock(stat.inputs, "Attribute"))
        return flex._sock(stat.outputs, "Mean")

    def near(self, gin, middle):
        """Whether links are drawn: Mode 1, or Mode 0 with the active camera nearer to ``middle`` than Distance."""
        cam = self.new("GeometryNodeInputActiveCamera")
        info = self.new("GeometryNodeObjectInfo", transform_space="RELATIVE")
        self.link(cam.outputs[0], info.inputs["Object"])
        far = self.vec("DISTANCE", info.outputs["Location"], middle, out="Value")
        there = self.math("GREATER_THAN", self.vec("LENGTH", info.outputs["Location"], out="Value"), 1e-6)
        far = self.math("MULTIPLY", far, there)                  # (no camera yet: near, as the props for scale)
        close = self.new("FunctionNodeCompare", data_type="FLOAT", operation="LESS_THAN")
        self.link(far, close.inputs["A"])
        self.link(gin.outputs["Distance"], close.inputs["B"])
        both = self.new("FunctionNodeBooleanMath", operation="AND")
        self.link(self.equal(gin.outputs["Mode"], 0), both.inputs[0])
        self.link(close.outputs[0], both.inputs[1])
        either = self.new("FunctionNodeBooleanMath", operation="OR")
        self.link(self.equal(gin.outputs["Mode"], 1), either.inputs[0])
        self.link(both.outputs[0], either.inputs[1])
        return either.outputs[0]


def _smooth(b: _B, geometry):
    n = b.new("GeometryNodeSetShadeSmooth", domain="FACE")
    b.link(geometry, n.inputs[0])
    return n.outputs[0]


def _links_group():
    ng, fresh = _group(LINKS, (("Wire", "NodeSocketFloat", 0.005), ("Falls", "NodeSocketInt", 1), ("Mode", "NodeSocketInt", 0),
                               ("Distance", "NodeSocketFloat", 10.0)))
    if not fresh:
        return ng
    from . import flex
    b = _B(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    d = gin.outputs["Wire"]
    # --- one link, long in z: a circle of 1.175 d stretched by 0.825 d either way (core.workshop_crane_light.link)
    ring = b.new("GeometryNodeCurvePrimitiveCircle", mode="RADIUS")
    ring.inputs["Resolution"].default_value = RING
    b.link(b.math("MULTIPLY", d, 1.175), flex._sock(ring.inputs, "Radius"))
    turn = b.new("GeometryNodeTransform")                        # into the xz-plane, a corner of it on neither axis
    b.link(ring.outputs[0], turn.inputs["Geometry"])
    turn.inputs["Rotation"].default_value = (math.pi / 2.0, math.pi / RING, 0.0)
    part = b.new("ShaderNodeSeparateXYZ")
    b.link(b.new("GeometryNodeInputPosition").outputs[0], part.inputs[0])
    pull = b.new("ShaderNodeCombineXYZ")
    b.link(b.math("MULTIPLY", b.math("SIGN", part.outputs["Z"]), b.math("MULTIPLY", d, 0.825)), pull.inputs["Z"])
    longer = b.new("GeometryNodeSetPosition")
    b.link(turn.outputs[0], longer.inputs["Geometry"])
    b.link(pull.outputs[0], longer.inputs["Offset"])
    wire = b.new("GeometryNodeCurvePrimitiveCircle", mode="RADIUS")
    wire.inputs["Resolution"].default_value = WIRE
    b.link(b.math("MULTIPLY", d, 0.5), flex._sock(wire.inputs, "Radius"))
    solid = b.new("GeometryNodeCurveToMesh")
    b.link(longer.outputs[0], solid.inputs["Curve"])
    b.link(wire.outputs[0], solid.inputs["Profile Curve"])
    one = _smooth(b, solid.outputs[0])
    # --- along every fall, counted from its lower end
    out = b.new("GeometryNodeJoinGeometry")
    mids = []
    for fall in range(2):
        top, low = b.end(gin.outputs["Geometry"], 2 * fall + 1), b.end(gin.outputs["Geometry"], 2 * fall + 2)
        way = b.vec("SUBTRACT", top, low)
        ln, unit = b.vec("LENGTH", way, out="Value"), b.vec("NORMALIZE", way)
        pitch = b.math("MULTIPLY", d, 3.0)
        n = b.math("ADD", b.math("FLOOR", b.math("DIVIDE", ln, pitch)), 1.0)
        if fall:                                                 # only a hoist on two falls has the second one
            n = b.math("MULTIPLY", n, b.math("GREATER_THAN", gin.outputs["Falls"], 1.5))
        line = b.new("GeometryNodeMeshLine", mode="OFFSET")
        b.link(n, line.inputs["Count"])
        b.link(b.vec("ADD", low, b.vec("SCALE", unit, b.math("MULTIPLY", pitch, 0.5))), line.inputs["Start Location"])
        b.link(b.vec("SCALE", unit, pitch), line.inputs["Offset"])
        odd = b.math("MODULO", b.new("GeometryNodeInputIndex").outputs[0], 2.0)
        spin = b.new("ShaderNodeCombineXYZ")
        b.link(b.math("MULTIPLY_ADD", odd, math.pi / 2.0, math.pi / 4.0), spin.inputs["Z"])
        euler = b.new("FunctionNodeEulerToRotation")
        b.link(spin.outputs[0], euler.inputs[0])
        lean = b.new("FunctionNodeAlignRotationToVector", axis="Z")
        b.link(euler.outputs[0], lean.inputs["Rotation"])
        b.link(unit, lean.inputs["Vector"])
        on = b.new("GeometryNodeInstanceOnPoints")
        b.link(line.outputs["Mesh"], on.inputs["Points"])
        b.link(one, on.inputs["Instance"])
        b.link(lean.outputs[0], on.inputs["Rotation"])
        b.link(on.outputs[0], out.inputs[0])
        if not fall:
            mids = b.vec("SCALE", b.vec("ADD", top, low), 0.5)
    real = b.new("GeometryNodeRealizeInstances")
    b.link(out.outputs[0], real.inputs[0])
    pick = b.new("GeometryNodeSwitch", input_type="GEOMETRY")
    b.link(b.near(gin, mids), pick.inputs[0])
    b.link(gin.outputs["Geometry"], flex._sock(pick.inputs, "False"))
    b.link(flex._slot(b.b, real.outputs[0]), flex._sock(pick.inputs, "True"))
    b.link(pick.outputs[0], gout.inputs[0])
    return ng


def _loops_group():
    from ..core import workshop_crane_light as light
    ng, fresh = _group(LOOPS, (("Loops", "NodeSocketInt", 4), ("Cable", "NodeSocketFloat", 1.0),
                               ("Radius", "NodeSocketFloat", 0.0045), ("Sag", "NodeSocketFloat", light.SAG)))
    if not fresh:
        return ng
    from . import flex
    b = _B(ng)
    gin, gout = b.new("NodeGroupInput"), b.new("NodeGroupOutput")
    a, z = b.end(gin.outputs["Geometry"], 1), b.end(gin.outputs["Geometry"], 2)
    way = b.vec("SUBTRACT", z, a)
    n = gin.outputs["Loops"]
    total = b.math("MULTIPLY", n, float(FINE))
    wide = b.math("DIVIDE", b.vec("LENGTH", way, out="Value"), n)
    left = b.math("MAXIMUM", b.math("SUBTRACT", b.math("POWER", gin.outputs["Cable"], 2.0), b.math("POWER", wide, 2.0)), 0.0)
    sag = b.math("ADD", b.math("MULTIPLY", gin.outputs["Sag"], b.math("SQRT", left)), 0.01)
    line = b.new("GeometryNodeMeshLine", mode="OFFSET")
    b.link(b.math("ADD", total, 1.0), line.inputs["Count"])
    i = b.new("GeometryNodeInputIndex").outputs[0]
    u = b.math("DIVIDE", b.math("MODULO", i, float(FINE)), float(FINE))
    down = b.new("ShaderNodeCombineXYZ")
    b.link(b.math("MULTIPLY", b.math("MULTIPLY", sag, -4.0), b.math("MULTIPLY", u, b.math("SUBTRACT", 1.0, u))), down.inputs["Z"])
    at = b.vec("ADD", b.vec("ADD", a, b.vec("SCALE", way, b.math("DIVIDE", i, total))), down.outputs[0])
    put = b.new("GeometryNodeSetPosition")
    b.link(line.outputs["Mesh"], put.inputs["Geometry"])
    b.link(at, put.inputs["Position"])
    curve = b.new("GeometryNodeMeshToCurve")
    b.link(put.outputs[0], curve.inputs[0])
    ring = b.new("GeometryNodeCurvePrimitiveCircle", mode="RADIUS")
    ring.inputs["Resolution"].default_value = light.SIDES
    b.link(gin.outputs["Radius"], flex._sock(ring.inputs, "Radius"))
    solid = b.new("GeometryNodeCurveToMesh")
    b.link(curve.outputs[0], solid.inputs["Curve"])
    b.link(ring.outputs[0], solid.inputs["Profile Curve"])
    b.link(flex._slot(b.b, _smooth(b, solid.outputs[0])), gout.inputs[0])
    return ng
