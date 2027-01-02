"""How falling water is drawn (task 0850a): the node trees that play it from the time, and its materials. What stands
where is ``maker_falls``'s, the numbers are ``core/falls.py``'s.

**Played from the time.** Three Geometry Nodes trees read the scene's time (Scene Time: any frame, backwards, the render
queue; no bake, no driver, no Python):

- ``DROPS``: a point's place = start + speed x age + gravity. Every point has a period of its own, so nothing repeats as
  a whole. ``gate`` – a slow noise of (place across the lip, the moment it left) – lets a point through or not: ropes and
  holes that wander. Only what the camera sees is made; far away fewer, larger drops.
- ``MIST``: few large soft cards that face the camera.
- ``WATER``: the unbroken water. It reads the **same** gate, so its holes are the drops' holes; it works out per mesh
  point how whole and how white the water is there (``fr_fall_a``) and where its pattern has moved to (``fr_p``) – the
  material only adds the fine grain, which keeps it cheap.

**The water's material** is a copy of the river's own with foam and holes in front of its output, so the river's colour
runs on without an edge. Cycles and EEVEE read the same nodes; no refraction, no volume."""

from __future__ import annotations

import math

import bpy

from ..core import falls as F
from ..core import water as W

VERSION = 6                     # raise it when a tree or a material here changes
DROPS, MIST, WATER = "FR falls drops", "FR falls mist", "FR falls water"
MATS = {"rock": "FR falls rock", "concrete": "FR falls concrete", "steel": "FR falls steel", "drops": "FR falls spray",
        "mist": "FR falls mist"}
VER_KEY = "fr_falls_ver"
RIVER_KEY = "fr_falls_river"    # on a fall's water material: the river material's key it was copied from
PAD, TICK = 4096, 0.00005       # ``_own_count``: at most so many loose points; two moments are told apart from 0.05 ms on
NEAR = 10.0                     # m from the camera: every drop; further away fewer, larger ones


class N:
    """A node tree written as calls: ``n("ShaderNodeMath", a, b, operation="ADD")`` gives the first output."""

    def __init__(self, nt):
        self.nt, self.k = nt, 0

    def node(self, kind, *args, ins=None, **props):
        nd = self.nt.nodes.new(kind)
        nd.location = ((self.k % 14) * 180, -(self.k // 14) * 260)
        self.k += 1
        for k, v in props.items():
            setattr(nd, k, v)
        for i, a in enumerate(args):
            if a is not None:
                self.put(nd.inputs[i], a)
        for k, a in (ins or {}).items():
            self.put(nd.inputs[k], a)
        return nd

    def put(self, sock, a):
        if isinstance(a, bpy.types.NodeSocket):
            self.nt.links.new(a, sock)
        else:
            sock.default_value = a

    def __call__(self, kind, *args, **kw):
        return self.node(kind, *args, **kw).outputs[0]

    def m(self, op, *a, clamp=False):
        return self("ShaderNodeMath", *a, operation=op, use_clamp=clamp)

    def mad(self, a, b, c):
        return self.m("MULTIPLY_ADD", a, b, c)

    def v(self, op, *a):
        nd = self.node("ShaderNodeVectorMath", *a, operation=op)
        return nd.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else nd.outputs[0]

    def scale(self, a, f):
        return self.node("ShaderNodeVectorMath", a, operation="SCALE", ins={"Scale": f}).outputs[0]

    def ramp(self, x, a, b, c=0.0, d=1.0, smooth=True):
        return self("ShaderNodeMapRange", x, a, b, c, d, interpolation_type="SMOOTHSTEP" if smooth else "LINEAR")

    def noise(self, vec, scale, detail=4.0, rough=0.55, w=None, dist=0.0, colour=False):
        nd = self.node("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D",
                       ins={"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})
        if w is not None:
            self.put(nd.inputs["W"], w)
        return nd.outputs[1 if colour else 0]

    def xyz(self, v):
        nd = self.node("ShaderNodeSeparateXYZ", v)
        return nd.outputs[0], nd.outputs[1], nd.outputs[2]

    def vec(self, x, y, z):
        return self("ShaderNodeCombineXYZ", x, y, z)

    def attr(self, name, vector=False):                                # (materials)
        nd = self.node("ShaderNodeAttribute", attribute_name=name, attribute_type="GEOMETRY")
        return nd.outputs["Vector" if vector else "Fac"]

    def mix(self, f, a, b):
        nd = self.node("ShaderNodeMix", data_type="RGBA")
        for i, q in ((0, f), (6, a), (7, b)):
            self.put(nd.inputs[i], q)
        return nd.outputs[2]

    # geometry nodes
    def at(self, name, kind="FLOAT_VECTOR"):
        return self("GeometryNodeInputNamedAttribute", name, data_type=kind)

    def store(self, geo, name, value, kind="FLOAT"):
        return self("GeometryNodeStoreNamedAttribute", data_type=kind, domain="POINT",
                    ins={"Geometry": geo, "Name": name, "Value": value})

    def less(self, a, b):
        return self("FunctionNodeCompare", a, b, data_type="FLOAT", operation="LESS_THAN")

    def both(self, a, b):
        return self("FunctionNodeBooleanMath", a, b, operation="AND")


def _tree(name: str, *inputs):
    """The node group ``name``, emptied to be written (kept datablock), or (group, None) when it is up to date."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get(VER_KEY) == VERSION:
        return ng, None
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.nodes.clear()
    have = {(i.name, i.in_out) for i in ng.interface.items_tree}
    for nm, io, ty in (("Geometry", "INPUT", "NodeSocketGeometry"), *((n, "INPUT", ty) for n, ty in inputs),
                       ("Geometry", "OUTPUT", "NodeSocketGeometry")):
        if (nm, io) not in have:
            ng.interface.new_socket(nm, in_out=io, socket_type=ty)
    ng[VER_KEY] = VERSION
    return ng, N(ng)


def _gate(n, across, born):
    """0 … 1: how much water leaves the lip at ``across`` at the moment ``born`` – the slow field everything shares."""
    a = n.noise(n.vec(n.m("MULTIPLY", across, 1.05), n.m("MULTIPLY", born, 0.62), 3.7), 1.0, 1.5, 0.5)
    b = n.noise(n.vec(n.m("MULTIPLY", across, 3.1), n.m("MULTIPLY", born, 1.9), 8.2), 1.0, 1.0, 0.5)
    return n.ramp(n.m("ADD", n.m("MULTIPLY", a, 0.68), n.m("MULTIPLY", b, 0.32)), 0.36, 0.60)


def _seen(n, pos, reach):
    """(is this point within ``reach`` m of the camera's picture, its distance to the camera)."""
    cam = n("GeometryNodeInputActiveCamera")
    info = n.node("GeometryNodeObjectInfo", cam, transform_space="ORIGINAL")
    ci = n.node("GeometryNodeCameraInfo", cam)
    inv = n("FunctionNodeInvertMatrix", info.outputs["Transform"])
    pc = n("FunctionNodeTransformPoint", pos, inv)
    proj = ci.outputs["Projection Matrix"]
    nx, ny, _z = n.xyz(n("FunctionNodeProjectPoint", pc, proj))
    depth = n.m("MULTIPLY", n.xyz(pc)[2], -1.0)
    room = n.m("ADD", 1.0, n.m("DIVIDE", n.m("MULTIPLY", reach, 2.6), n.m("MAXIMUM", depth, 0.05)))
    ok = n.both(n.both(n.less(n.m("ABSOLUTE", nx), room), n.less(n.m("ABSOLUTE", ny), room)), n.less(0.0, depth))
    has = n.less(0.0, ci.outputs["Clip End"])                               # no camera: everything
    return n("FunctionNodeBooleanMath", ok, n("FunctionNodeBooleanMath", has, operation="NOT"), operation="OR"), \
        n.v("DISTANCE", pos, info.outputs["Location"])


def _played(n):
    """What both kinds of points share: (seconds, age, share of its life, start, speed, radius, slowing …)."""
    t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
    t0, life, per = n.xyz(n.at("fr_k"))
    ga, delay, th = n.xyz(n.at("fr_g"))
    rad, gf, slow = n.xyz(n.at("fr_r"))
    age = n.m("FLOORED_MODULO", n.m("SUBTRACT", t, t0), per)
    f = n.m("DIVIDE", age, life)
    trav = n.m("MULTIPLY", age, n.m("SUBTRACT", 1.0, n.m("MULTIPLY", n.m("MULTIPLY", slow, f), 0.5)))
    gz = n.m("MULTIPLY", gf, -9.81)
    v = n.at("fr_v")
    born = n.m("SUBTRACT", n.m("SUBTRACT", t, age), delay)
    pos = n.v("ADD", n("GeometryNodeInputPosition"), n.scale(v, trav))
    pos = n.v("ADD", pos, n.vec(0.0, 0.0, n.m("MULTIPLY", gz, n.m("MULTIPLY", n.m("MULTIPLY", age, age), 0.5))))
    vel = n.v("ADD", n.scale(v, n.m("SUBTRACT", 1.0, n.m("MULTIPLY", slow, f))), n.vec(0.0, 0.0, n.m("MULTIPLY", gz, age)))
    return dict(t=t, age=age, life=life, f=f, ga=ga, th=th, rad=rad, born=born, pos=pos, vel=vel)


def _own_count(n, geo, whole=None):
    """Loose points added so that two moments of one picture never have the same number of points. A mesh that tears (or
    loses puffs) differs each moment; when the two numbers were equal by chance, the renderer's motion blur took one
    moment's points for the other's and drew a grey veil over the whole fall (6 of 100 frames). The number of points,
    modulo ``PAD``, is the time in ``TICK``s. ``whole``: the mesh before the tearing – nothing torn: nothing added, it
    blurs as it should."""
    def count(g):
        return n("GeometryNodeAttributeDomainSize", g, component="MESH")
    have = count(geo)
    t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
    pad = n.m("FLOORED_MODULO", n.m("SUBTRACT", n.m("FLOOR", n.m("DIVIDE", t, TICK)), have), PAD)
    if whole is not None:
        pad = n("GeometryNodeSwitch", input_type="FLOAT", ins={"Switch": n.less(have, count(whole)), "False": 0.0, "True": pad})
    at = n("GeometryNodeSampleIndex", geo, n("GeometryNodeInputPosition"), 0, data_type="FLOAT_VECTOR")
    loose = n("GeometryNodePointsToVertices", n("GeometryNodePoints", pad, at))
    join = n.node("GeometryNodeJoinGeometry")
    n.nt.links.new(loose, join.inputs[0])
    n.nt.links.new(geo, join.inputs[0])
    return join.outputs[0]


def drops_tree():
    ng, n = _tree(DROPS, ("Material", "NodeSocketMaterial"))
    if n is None:
        return ng
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    p = _played(n)
    gate = _gate(n, p["ga"], p["born"])
    # gusts: whole ropes lean a little, each moment differently
    wind = n.noise(n.vec(n.m("MULTIPLY", p["ga"], 0.5), n.m("MULTIPLY", p["born"], 0.8), 1.3), 1.0, 1.0, colour=True)
    gx, gy, _ = n.xyz(n.v("SUBTRACT", wind, (0.5, 0.5, 0.5)))
    pos = n.v("ADD", p["pos"], n.scale(n.vec(gx, gy, 0.0), n.m("MULTIPLY", p["age"], 0.55)))
    alive = n.both(n.less(p["age"], p["life"]), n.less(p["th"], n.mad(gate, 0.90, 0.10)))
    # far away and in the 3D view: fewer and larger, about the same white
    ok, dist = _seen(n, pos, 0.25)
    view = n("GeometryNodeIsViewport")
    share = n.m("MINIMUM", n.m("POWER", n.m("DIVIDE", NEAR, n.m("MAXIMUM", dist, 0.5)), 1.25), 1.0)
    share = n("GeometryNodeSwitch", input_type="FLOAT", ins={"Switch": view, "False": share, "True": 0.30})
    share = n.m("MAXIMUM", share, 0.04)
    dice = n.node("FunctionNodeRandomValue", data_type="FLOAT", ins={"Seed": 5}).outputs["Value"]
    keep = n.both(alive, n.less(dice, share))
    keep = n.both(keep, n("FunctionNodeBooleanMath", ok, view, operation="OR"))
    env = n.m("MULTIPLY", n.ramp(p["f"], 0.0, 0.06, 0.35, 1.0), n.ramp(p["f"], 1.0, 0.92, 0.3, 1.0))
    size = n.m("MULTIPLY", n.m("MULTIPLY", p["rad"], env), n.m("POWER", share, -0.42))
    # a drop flying by the camera never becomes a white ball: at most ~3 pixels across at 1600 wide
    cap = n("GeometryNodeSwitch", input_type="FLOAT", ins={"Switch": view, "False": n.m("MULTIPLY", dist, 0.0009), "True": 1.0})
    size = n.m("MINIMUM", size, cap)
    geo = n("GeometryNodeDeleteGeometry", gi.outputs[0], n("FunctionNodeBooleanMath", keep, operation="NOT"))
    geo = n.store(geo, "velocity", p["vel"], "FLOAT_VECTOR")
    geo = n("GeometryNodeMeshToPoints", geo, None, pos, size)
    n.put(go.inputs[0], n("GeometryNodeSetMaterial", geo, ins={"Material": gi.outputs[1]}))
    return ng


def mist_tree():
    ng, n = _tree(MIST, ("Material", "NodeSocketMaterial"))
    if n is None:
        return ng
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    p = _played(n)
    gate = _gate(n, p["ga"], p["born"])
    env = n.m("MULTIPLY", n.m("MULTIPLY", n.ramp(p["f"], 0.0, 0.28), n.ramp(p["f"], 1.0, 0.40)), n.mad(gate, 0.7, 0.3))
    size = n.m("MULTIPLY", p["rad"], n.m("ADD", 0.45, n.m("MULTIPLY", p["f"], 1.0)))
    geo = n("GeometryNodeDeleteGeometry", gi.outputs[0], n.less(p["life"], p["age"]))
    geo = n.store(geo, "fr_fade", env)
    geo = n.store(geo, "fr_size", size)
    geo = n.store(geo, "fr_rnd", p["th"])
    pts = n("GeometryNodeMeshToPoints", geo, None, p["pos"], 0.01)
    quad = n("GeometryNodeMeshGrid", 2.0, 2.0, 2, 2)
    quad = n.store(quad, "fr_card", n("GeometryNodeInputPosition"), "FLOAT_VECTOR")
    cam = n.node("GeometryNodeObjectInfo", n("GeometryNodeInputActiveCamera"), transform_space="ORIGINAL")
    ins = n("GeometryNodeInstanceOnPoints", pts, ins={"Instance": quad, "Rotation": cam.outputs["Rotation"],
                                                      "Scale": n.at("fr_size", "FLOAT")})
    geo = _own_count(n, n("GeometryNodeRealizeInstances", ins))
    n.put(go.inputs[0], n("GeometryNodeSetMaterial", geo, ins={"Material": gi.outputs[1]}))
    return ng


def water_tree():
    ng, n = _tree(WATER)
    if n is None:
        return ng
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
    c1, c2, across = n.xyz(n.at("fr_c"))
    white, tear, q = n.xyz(n.at("fr_w"))
    rope, heave, age = n.xyz(n.at("fr_h"))
    along = n.m("SUBTRACT", c2, n.m("MULTIPLY", F.RATE, t))
    gate = _gate(n, c1, n.m("SUBTRACT", t, age))
    falling = n.less(age, 8.5)
    gate = n("GeometryNodeSwitch", input_type="FLOAT", ins={"Switch": falling, "False": 0.75, "True": gate})
    # threads drawn out along the way down
    thread = n.noise(n.vec(n.m("MULTIPLY", c1, 3.4), n.m("MULTIPLY", along, 0.55), n.m("MULTIPLY", t, 0.25)), 1.0, 3.0, 0.6, dist=0.25)
    strand = n.noise(n.vec(n.m("MULTIPLY", c1, 13.0), n.m("MULTIPLY", along, 1.7), n.m("MULTIPLY", t, 0.4)), 1.0, 3.0, 0.65)
    # broad tongues of whiter and greener water, carried down
    broad = n.noise(n.vec(n.m("MULTIPLY", c1, 1.1), n.m("MULTIPLY", along, 0.30), n.m("MULTIPLY", t, 0.2)), 1.0, 2.0, 0.55, dist=0.6)
    # the boil: lumps that come up, spread and go, carried along slowly
    place = n.vec(n.m("MULTIPLY", across, 1.9), n.m("MULTIPLY", along, 0.33), 0.0)
    lump = n.noise(place, 1.0, 2.0, 0.5, w=n.m("MULTIPLY", t, 0.95))
    small = n.noise(place, 4.2, 3.0, 0.6, w=n.m("MULTIPLY", t, 1.7))
    up = n.m("ADD", n.m("MULTIPLY", n.m("SUBTRACT", lump, 0.42), 1.9), n.m("MULTIPLY", n.m("SUBTRACT", small, 0.5), 1.1))
    off = n.vec(0.0, 0.0, n.m("MULTIPLY", up, heave))
    puff = n.m("MULTIPLY", rope, n.m("ADD", n.m("SUBTRACT", n.m("MULTIPLY", thread, 1.3), 0.65), n.m("MULTIPLY", n.m("SUBTRACT", gate, 0.5), 0.4)))
    puff = n.m("ADD", puff, n.m("MULTIPLY", rope, n.m("MULTIPLY", n.m("SUBTRACT", strand, 0.5), 0.75)))
    off = n.v("ADD", off, n.scale(n("GeometryNodeInputNormal"), puff))
    whole = n.m("ADD", n.m("ADD", n.m("MULTIPLY", q, 0.50), n.m("MULTIPLY", gate, 0.55)), n.m("MULTIPLY", n.m("SUBTRACT", thread, 0.5), 1.7))
    whole = n.m("ADD", whole, n.m("MULTIPLY", n.m("SUBTRACT", strand, 0.5), 1.3))
    whole = n.m("SUBTRACT", whole, n.m("MULTIPLY", tear, 1.05))
    whole = n("GeometryNodeSwitch", input_type="FLOAT", ins={"Switch": n.less(0.004, tear), "False": 1.0, "True": whole})
    foam = n.m("ADD", white, n.m("MULTIPLY", n.m("MULTIPLY", n.m("SUBTRACT", lump, 0.5), 0.9), n.m("MINIMUM", white, 0.6)))
    foam = n.m("ADD", foam, n.m("MULTIPLY", n.m("MULTIPLY", n.m("SUBTRACT", thread, 0.5), 0.9), n.m("MINIMUM", n.m("MULTIPLY", rope, 8.0), 1.0)))
    foam = n.m("ADD", foam, n.m("MULTIPLY", n.m("MULTIPLY", n.m("SUBTRACT", broad, 0.52), 2.0), n.m("MULTIPLY", n.m("MINIMUM", n.m("MULTIPLY", rope, 8.0), 1.0), n.m("MINIMUM", white, 1.0))))
    geo = n.store(gi.outputs[0], "fr_p", n.vec(c1, along, n.m("MULTIPLY", t, 0.35)), "FLOAT_VECTOR")
    geo = n.store(geo, "fr_fall_a", n.vec(whole, foam, n.m("MINIMUM", n.m("MULTIPLY", rope, 8.0), 1.0)), "FLOAT_VECTOR")
    # On a mapped cataract one quad can span several metres. Deleting it
    # clips a square out of the jet. Let the moving shader cut the exact
    # contour there and keep the topology stable for motion blur.
    mapped = n.node("GeometryNodeInputNamedAttribute", "fr_river_ring", data_type="FLOAT_VECTOR").outputs["Exists"]
    manual = n("FunctionNodeBooleanMath", mapped, operation="NOT")
    missing = n.less(n.xyz(n.at("fr_fall_a"))[0], -0.30)
    left = n("GeometryNodeDeleteGeometry", geo, n.both(manual, missing))
    n.put(go.inputs[0], _own_count(n, n("GeometryNodeSetPosition", left, ins={"Offset": off}), whole=geo))
    return ng


def tree(kind: str):
    return {"drops": drops_tree, "mist": mist_tree, "water": water_tree}[kind]()


# ------------------------------------------------------------------------------------------------------ materials

def _material(name: str):
    m = bpy.data.materials.get(name)
    if m is not None and m.get(VER_KEY) == VERSION:
        return m, None, None
    if m is None:
        m = bpy.data.materials.new(name)
    m.node_tree.nodes.clear()
    m.surface_render_method = "DITHERED"
    m[VER_KEY] = VERSION
    n = N(m.node_tree)
    return m, n, n.node("ShaderNodeOutputMaterial")


def rock():
    """Grey-brown broken rock, moss on its tops; dark and shiny where wet (``fr_wet``)."""
    m, n, out = _material(MATS["rock"])
    if n is None:
        return m
    geo = n.node("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    nz = n.xyz(geo.outputs["Normal"])[2]
    big, mid, fine = n.noise(pos, 1.1, 4), n.noise(pos, 5.0, 6, 0.65), n.noise(pos, 34.0, 5, 0.7)
    strata = n.noise(n.v("MULTIPLY", pos, (0.6, 0.6, 7.0)), 1.6, 5, 0.6, dist=0.6)
    vor = n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE",
            ins={"Vector": n.v("ADD", pos, n.scale(n.noise(pos, 3.0, 5.0, colour=True), 0.8)), "Scale": 1.1})
    crack = n.m("MULTIPLY", n.ramp(vor, 0.0, 0.022, 1.0, 0.0), n.ramp(n.noise(pos, 1.9, 3), 0.50, 0.62))
    col = n.mix(n.ramp(big, 0.35, 0.65), (0.105, 0.092, 0.078, 1), (0.215, 0.195, 0.170, 1))
    col = n.mix(n.m("MULTIPLY", n.ramp(strata, 0.42, 0.62), 0.6), col, (0.075, 0.068, 0.062, 1))
    col = n.mix(n.m("MULTIPLY", n.ramp(mid, 0.50, 0.72), 0.55), col, (0.30, 0.275, 0.24, 1))
    col = n.mix(n.m("MULTIPLY", crack, 0.55), col, (0.022, 0.020, 0.018, 1))
    moss = n.m("MULTIPLY", n.ramp(nz, 0.45, 0.85), n.ramp(n.noise(pos, 2.6, 6, 0.7), 0.47, 0.60))
    mosscol = n.mix(fine, (0.020, 0.036, 0.008, 1), (0.085, 0.115, 0.022, 1))
    col = n.mix(n.m("MULTIPLY", moss, 0.85), col, mosscol)
    wet = n.ramp(n.m("ADD", n.attr("fr_wet"), n.m("MULTIPLY", n.m("SUBTRACT", mid, 0.5), 0.5)), 0.25, 0.6)
    col = n.mix(wet, col, n.mix(0.62, col, (0.004, 0.004, 0.004, 1)))
    rough = n.m("SUBTRACT", n.ramp(fine, 0.3, 0.7, 0.72, 0.95), n.m("MULTIPLY", wet, 0.60))
    h = n.m("ADD", n.m("MULTIPLY", mid, 0.05), n.m("MULTIPLY", fine, 0.012))
    h = n.m("ADD", n.m("SUBTRACT", h, n.m("MULTIPLY", crack, 0.02)), n.m("MULTIPLY", strata, 0.03))
    bump = n("ShaderNodeBump", ins={"Height": h, "Distance": 1.0, "Strength": 0.75})
    n.put(out.inputs[0], n("ShaderNodeBsdfPrincipled", ins={"Base Color": col, "Roughness": rough, "Normal": bump}))
    m.diffuse_color = (0.17, 0.155, 0.135, 1)
    return m


def concrete():
    """Weathered concrete with form-board lines; dark, green and shiny where water runs."""
    m, n, out = _material(MATS["concrete"])
    if n is None:
        return m
    pos = n.node("ShaderNodeNewGeometry").outputs["Position"]
    z = n.xyz(pos)[2]
    big, fine = n.noise(pos, 1.3, 6, 0.65), n.noise(pos, 45.0, 4, 0.7)
    run = n.noise(n.v("MULTIPLY", pos, (5.0, 5.0, 0.5)), 1.0, 5, 0.6)
    col = n.mix(n.ramp(big, 0.3, 0.7), (0.20, 0.19, 0.17, 1), (0.36, 0.345, 0.315, 1))
    col = n.mix(n.m("MULTIPLY", n.ramp(run, 0.48, 0.68), 0.55), col, (0.09, 0.085, 0.072, 1))
    board = n.ramp(n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", n.m("MULTIPLY", z, 5.0)), 0.5)), 0.46, 0.5)
    wet = n.ramp(n.m("ADD", n.attr("fr_wet"), n.m("MULTIPLY", n.m("SUBTRACT", run, 0.5), 0.6)), 0.3, 0.6)
    col = n.mix(wet, col, n.mix(0.55, col, (0.010, 0.014, 0.005, 1)))
    h = n.m("SUBTRACT", n.m("MULTIPLY", fine, 0.006), n.m("MULTIPLY", board, 0.006))
    bump = n("ShaderNodeBump", ins={"Height": h, "Distance": 1.0, "Strength": 0.7})
    n.put(out.inputs[0], n("ShaderNodeBsdfPrincipled", ins={"Base Color": col, "Normal": bump,
                           "Roughness": n.m("SUBTRACT", 0.88, n.m("MULTIPLY", wet, 0.6))}))
    m.diffuse_color = (0.30, 0.285, 0.26, 1)
    return m


def steel():
    """A weir gate's painted steel: dull dark green-grey, rust at its edges and runs."""
    m, n, out = _material(MATS["steel"])
    if n is None:
        return m
    pos = n.node("ShaderNodeNewGeometry").outputs["Position"]
    run = n.noise(n.v("MULTIPLY", pos, (7.0, 7.0, 0.9)), 1.0, 5, 0.65)
    rust = n.ramp(run, 0.54, 0.70)
    col = n.mix(rust, (0.055, 0.075, 0.068, 1), (0.13, 0.055, 0.025, 1))
    bump = n("ShaderNodeBump", ins={"Height": n.noise(pos, 60.0, 3), "Distance": 0.002, "Strength": 0.5})
    n.put(out.inputs[0], n("ShaderNodeBsdfPrincipled", ins={"Base Color": col, "Normal": bump, "Roughness": n.mad(rust, 0.4, 0.45)}))
    m.diffuse_color = (0.07, 0.085, 0.075, 1)
    return m


def drops():
    """A drop: white, light comes through it – never see-through (that costs most of the render time)."""
    m, n, out = _material(MATS["drops"])
    if n is None:
        return m
    c = (0.90, 0.905, 0.91, 1)
    # lit like the foam under it, not like a ball: no dark side, so no dark dots over white water
    up = n.v("NORMALIZE", n.v("ADD", n.scale(n.node("ShaderNodeNewGeometry").outputs["Normal"], 0.45), (0.0, 0.0, 0.8)))
    s = n("ShaderNodeMixShader", 0.42, n("ShaderNodeBsdfDiffuse", c, ins={"Normal": up}), n("ShaderNodeBsdfTranslucent", c, ins={"Normal": up}))
    n.put(out.inputs[0], s)
    m.diffuse_color = c
    return m


def mist():
    """One soft puff on a card: thin at its rim, torn by a noise of its own."""
    m, n, out = _material(MATS["mist"])
    if n is None:
        return m
    uv, rnd = n.attr("fr_card", vector=True), n.attr("fr_rnd")
    tex = n.noise(n.v("ADD", uv, n.vec(n.m("MULTIPLY", rnd, 91.0), n.m("MULTIPLY", rnd, 37.0), n.m("MULTIPLY", n.attr("fr_fade"), 0.6))), 1.3, 3, 0.6)
    a = n.m("MULTIPLY", n.ramp(n.v("LENGTH", uv), 1.0, 0.05), n.ramp(tex, 0.34, 0.74))
    a = n.m("MULTIPLY", n.m("MULTIPLY", a, n.attr("fr_fade")), 0.46)
    c = (0.95, 0.96, 0.97, 1)
    s = n("ShaderNodeMixShader", 0.5, n("ShaderNodeBsdfDiffuse", c), n("ShaderNodeBsdfTranslucent", c))
    n.put(out.inputs[0], n("ShaderNodeMixShader", a, n("ShaderNodeBsdfTransparent"), s))
    m.diffuse_color = (*c[:3], 0.1)
    return m


def material(kind: str):
    return {"rock": rock, "concrete": concrete, "steel": steel, "drops": drops, "mist": mist}[kind]()


def shore(mat) -> None:
    """``maker_water.LOOKS``: a river with falls has no cut edge – its last few centimetres thin out over the wet bank, on
    an uneven line. The falls' water is a copy of it, so the line runs on beside them. And no light through its crests: on
    ripples a millimetre high it only makes pale flecks that lie on the water like rain and end where a fall begins."""
    n = N(mat.node_tree)
    for k in mat.node_tree.nodes:
        if k.bl_idname == "ShaderNodeMapRange" and abs(k.inputs["To Max"].default_value - 0.55) < 1e-5 and k.inputs["To Min"].default_value == 0.0:
            k.inputs["To Max"].default_value = 0.0
    for out in [o for o in mat.node_tree.nodes if o.bl_idname == "ShaderNodeOutputMaterial" and o.inputs["Surface"].links]:
        own = out.inputs["Surface"].links[0].from_socket
        n.put(out.inputs["Surface"], n("ShaderNodeMixShader", _there(n), n("ShaderNodeBsdfTransparent"), own))


def _there(n):
    """1 water … 0 none: thin at its bank; for light on its way to the bed also none where it is shallow – what one sees
    through its edge lies in the light."""
    t = n.nt.nodes.get("fr_time")
    laps = n.noise(n.node("ShaderNodeNewGeometry").outputs["Position"], 1.7, 3.0, 0.6,
                   w=n.m("MULTIPLY", t.outputs[0], 0.35) if t is not None else 0.0)
    deep = n.m("ADD", n.attr("fr_depth"), n.m("MULTIPLY", n.m("SUBTRACT", laps, 0.60), 0.10))
    lit = n.node("ShaderNodeLightPath").outputs["Is Shadow Ray"]
    return n.m("MINIMUM", n.ramp(deep, 0.0, 0.05), n.m("SUBTRACT", 1.0, n.m("MULTIPLY", lit, n.ramp(deep, 0.45, 0.20))))


def _joined(nt, n: "N", few) -> None:
    """The river's own surface made fit for water that bends, runs and heaves: its normals follow the shape, and where the
    flow ripples (``fr_fall_n``) small ripples carried along by the water take over from the river's own – at 0, at both ends of
    a fall's water, it is the river's surface to the last digit."""
    geo = n.node("ShaderNodeNewGeometry").outputs["Normal"]
    for k in [k for k in nt.nodes if k.bl_idname == "ShaderNodeVectorMath" and k.operation == "SUBTRACT"
              and not k.inputs[0].links and tuple(round(v, 6) for v in k.inputs[0].default_value) == (0.0, 0.0, 1.0)]:
        nt.links.new(geo, k.inputs[0])
    lean = {q.inputs["Normal"].links[0].from_socket for q in nt.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled" and q.inputs["Normal"].links}
    amount = n.attr("fr_fall_n")
    for sock in lean:
        users = [q.inputs["Normal"] for q in nt.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled"
                 and q.inputs["Normal"].links and q.inputs["Normal"].links[0].from_socket == sock]
        own = sock.node.inputs.get("Strength") if sock.node.bl_idname == "ShaderNodeBump" else None
        if own is not None:
            was = own.links[0].from_socket if own.links else own.default_value
            nt.links.new(n.m("MULTIPLY", was, n.m("SUBTRACT", 1.0, n.m("MINIMUM", amount, 1.0))), own)
        _x, y, w = n.xyz(n.attr("fr_p", vector=True))
        flat = n.vec(n.xyz(n.attr("fr_c", vector=True))[2], n.m("MULTIPLY", y, 0.17), n.m("MULTIPLY", w, 0.6))
        churned = n.ramp(n.xyz(n.attr("fr_fall_a", vector=True))[1], 0.0, 0.25, 0.022, 0.060)
        h = n.m("MULTIPLY", n.m("MULTIPLY", n.noise(flat, 4.6, few(5.0), 0.58), amount), churned)
        more = n("ShaderNodeBump", ins={"Height": h, "Distance": 1.0, "Strength": 1.0, "Normal": sock})
        for u in users:
            nt.links.new(more, u)


def water(river_mat, key: str, name: str, simple: bool = False, *, mapped=False):
    """A new material for a fall's water: the river's own (copied: its waves, colour, mirror and shallow edges) + foam and
    holes, so there is no other water anywhere on the way.

    Two halves, the river's surface and the falling water, mixed by ``rope``: a mix that is wholly one side never works out
    the other, so no spot pays for both patterns. Shadows and light thrown about see a plain surface with the same holes
    and tone. ``simple`` = fewer octaves in every pattern, one pattern to lean the light, the plain surface in mirrors too."""
    deep = tuple(river_mat.get("fr_deep", W.FRESH[0]))[:3]
    m = river_mat.copy()
    m.name = name
    for k in [k for k in m.keys() if k.startswith("fr_")]:
        del m[k]
    m[RIVER_KEY] = key
    m.surface_render_method = "DITHERED"
    nt = m.node_tree
    n = N(nt)
    few = (lambda d: max(1.0, d - 2.0)) if simple else (lambda d: d)
    _joined(nt, n, few)
    light, dark = (0.87, 0.885, 0.89, 1), (0.42, 0.49, 0.49, 1)
    if mapped:
        from . import water_look
        from ..core import water_kinds
        pick = water_kinds.read(river_mat.get(water_look.TAG, "").partition(" ")[2].rpartition(" ")[0])
        if pick and pick.kind == "PEAT":
            # Entrained air dilutes the stain in the impact foam.
            light = tuple(.45*c+.47 for c in water_kinds.KINDS[pick.kind].froth)+(1.,)
            dark = (.36, .25, .115, 1.)
    for out in [o for o in nt.nodes if o.bl_idname == "ShaderNodeOutputMaterial" and o.inputs["Surface"].links]:
        own = out.inputs["Surface"].links[0].from_socket
        p = n.attr("fr_p", vector=True)
        whole, foam, rope = n.xyz(n.attr("fr_fall_a", vector=True))
        x, y, w = n.xyz(p)

        def side(under, cover, h, tone, trans):
            """Water ``under``, milky green where air is in it, foam where ``cover`` is high."""
            fac = n.m("MULTIPLY", n.ramp(cover, 0.30, 0.88), n.ramp(foam, 0.0, 0.08))
            bump = n("ShaderNodeBump", ins={"Height": h, "Distance": 1.0, "Strength": 0.9})
            c = n.mix(tone, dark, light)
            white = n("ShaderNodeMixShader", trans, n("ShaderNodeBsdfDiffuse", c, ins={"Normal": bump}),
                      n("ShaderNodeBsdfTranslucent", c, ins={"Normal": bump}))
            if mapped:
                milk = n("ShaderNodeBsdfDiffuse", dark, ins={"Normal": bump})
            else:
                milk = n("ShaderNodeBsdfPrincipled", ins={"Base Color": (0.15, 0.225, 0.195, 1), "Roughness": 0.08, "Normal": bump})
            s = n("ShaderNodeMixShader", n.m("MULTIPLY", n.ramp(cover, -0.10, 0.55), n.ramp(foam, 0.02, 0.45, 0.0, 0.85)),
                  under or n("ShaderNodeBsdfPrincipled", ins={"Base Color": (*deep, 1), "Roughness": 0.06, "IOR": 1.333, "Normal": bump}),
                  milk)
            return n("ShaderNodeMixShader", fac, s, white)

        # below: bubbles and torn rafts, thin foam opens in round holes; farther on it lies in lanes, drawn out along the river
        place, lanes = n.xyz(n.attr("fr_c", vector=True))[2], n.attr("fr_l")
        flat = n.vec(place, n.m("MULTIPLY", y, 0.17), n.m("MULTIPLY", w, 0.35))
        clot = n.noise(flat, 2.6, few(6.0), 0.68, dist=0.5)
        lane = n.noise(n.vec(n.m("MULTIPLY", place, 1.5), n.m("MULTIPLY", y, 0.055), n.m("MULTIPLY", w, 0.25)), 1.0, few(4.0), 0.55, dist=0.9)
        fine = n.noise(flat, 34.0, few(3.0), 0.7)
        bent = n.v("ADD", flat, n.scale(n.noise(flat, 3.0, few(2.0), colour=True), 0.35))
        cell = n("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", ins={"Vector": bent, "Scale": 4.5})
        lies = n.m("ADD", n.m("MULTIPLY", clot, n.mad(lanes, -0.55, 1.0)), n.m("MULTIPLY", lane, n.m("MULTIPLY", lanes, 0.55)))
        cover = n.m("ADD", n.m("MULTIPLY", foam, 1.15), n.m("MULTIPLY", n.m("SUBTRACT", lies, 0.55), 2.4))
        cover = n.m("SUBTRACT", cover, n.m("MULTIPLY", n.ramp(foam, 0.75, 0.25), n.mad(n.ramp(cell, 0.03, 0.30), 0.36, 0.06)))
        cover = n.m("ADD", cover, n.m("MULTIPLY", n.m("SUBTRACT", fine, 0.5), 0.55))
        lean = n.m("MULTIPLY", n.noise(flat, 7.0, few(4.0), 0.6), 0.05)
        pool = side(own, cover, lean if simple else n.m("ADD", lean, n.m("MULTIPLY", fine, 0.022)),
                    n.ramp(n.m("ADD", n.m("MULTIPLY", clot, 0.6), n.m("MULTIPLY", fine, 0.4)), 0.38, 0.60), 0.12)

        # on the way down: threads
        run = n.noise(n.vec(n.m("MULTIPLY", x, 15.0), n.m("MULTIPLY", y, 1.6), w), 1.0, few(3.0), 0.65)
        hair = n.noise(n.vec(n.m("MULTIPLY", x, 60.0), n.m("MULTIPLY", y, 5.0), w), 1.0, few(2.0), 0.6)
        under = None
        if mapped:
            # One path through the jet, instead of down to a bed and back.
            # Blend away from the actual river at takeoff. Repeating the
            # entire river shader here would overflow Cycles' closure limit.
            depth = n.attr("fr_depth")
            loss = pick.optics().down if pick else water_kinds.pick("SPRING").optics().down
            tint = n.v("POWER", (math.e,)*3, n.scale(loss, n.m("MULTIPLY", depth, -1.)))
            through = n("ShaderNodeBsdfTransparent", tint)
            gloss = n("ShaderNodeBump", ins={"Height": run, "Distance": .035, "Strength": .52})
            # A tilted single surface refracts the sky straight into the
            # camera. As the lip rolls over, follow the two-sided sheet
            # instead. The water still reflects some sky at its front.
            normal = n.node("ShaderNodeNewGeometry").outputs["Normal"]
            tilt = n.ramp(n.xyz(normal)[2], .995, .74)
            flight = n.ramp(n.xyz(n.attr("fr_h", vector=True))[2], 8.5, 7.)
            rope = n.m("MAXIMUM", rope, n.m("MULTIPLY", tilt, flight))
            glint = n("ShaderNodeBsdfAnisotropic", ins={"Color": n.mix(.55, tint, (.9, .88, .78, 1.)),
                                                       "Roughness": .27, "Normal": gloss})
            under = n("ShaderNodeMixShader", n.ramp(run, .27, .73, .035, .25), through, glint)
            # Narrow heads stretch into tails. Use the same moving coordinates
            # as the point player, so openings run down the sheet.
            # A pointed tongue advances down the middle of each moving
            # patch. Noise in the feed breaks the regular spacing.
            feed = n.noise(n.vec(x, n.m("MULTIPLY", y, .42), w), 1.7, few(3.), .6)
            centre = n.mad(feed, 2.4, n.m("MULTIPLY", x, 5.))
            tip = n.mad(n.m("ABSOLUTE", n.m("SINE", centre)), .51, y)
            fleck = n.noise(n.vec(n.m("MULTIPLY", x, 2.8), n.m("MULTIPLY", tip, 2.1), w),
                            1., few(4.), .62, dist=.35)
            ragged = n.mad(fleck, 2.1, -1.05)
            whole = n.mad(n.ramp(whole, .95, .25), ragged, whole)
            # Bubbles gather on stretched edges and leave clearer centres.
            rim = n.m("MULTIPLY", n.ramp(whole, .78, .22), n.ramp(whole, .04, .27))
            foam = n.m("MAXIMUM", 0., n.mad(rim, .16, n.mad(ragged, .55, foam)))
            run = n.mad(run, .55, n.m("MULTIPLY", fleck, .45))
        down = side(under, n.m("ADD", foam, n.m("MULTIPLY", n.m("SUBTRACT", run, 0.5), 1.5)),
                    n.m("MULTIPLY", run, 0.07) if simple else n.m("ADD", n.m("MULTIPLY", run, 0.07), n.m("MULTIPLY", hair, 0.028)),
                    n.ramp(n.m("ADD", n.m("MULTIPLY", run, 0.55), n.m("MULTIPLY", hair, 0.45)), 0.36, 0.60), 0.42)
        torn = n.m("ADD", n.m("MULTIPLY", n.m("SUBTRACT", run, 0.5), 1.2), n.m("MULTIPLY", n.m("SUBTRACT", hair, 0.5), 1.1))
        clear = n("ShaderNodeBsdfTransparent")
        down = n("ShaderNodeMixShader", n.ramp(n.m("ADD", whole, torn), 0.08, 0.34), clear, down)
        s = n("ShaderNodeMixShader", rope, pool, down)

        lp = n.node("ShaderNodeLightPath")
        far = (n.m("SUBTRACT", 1.0, lp.outputs["Is Camera Ray"]) if simple                      # Simple: mirrored too
               else n.m("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]))
        dull = n("ShaderNodeBsdfDiffuse", n.mix(n.ramp(foam, 0.15, 0.75), (0.05, 0.09, 0.09, 1), (0.72, 0.75, 0.75, 1)))
        dull = n("ShaderNodeMixShader", n.m("MULTIPLY", n.ramp(whole, 0.08, 0.34), _there(n)), clear, dull)
        n.put(out.inputs["Surface"], n("ShaderNodeMixShader", far, s, dull))
    return m
