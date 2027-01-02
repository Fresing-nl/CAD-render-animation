"""How a jet of water is drawn (task 0898c): three Geometry Nodes trees and three materials. What is drawn where is worked
out by ``core/jets.py`` and written on three small meshes per nozzle by ``jets.py``.

- ``DROPS``: every point of the mesh is a *lump* (place, speed, how wide and long it lies). In a render it becomes up to
  ``FINER`` drops, each a short streak along its way (what a camera sees in 1/300 s); far away fewer and thicker, about the
  same white. In the 3D view a lump is a few round points, which cost next to nothing.
- ``PUFFS``: soft cards that face the camera: fine water no eye can tell apart.
- ``TUBE``: the unbroken water near the nozzle; its pattern rides with the water.

Drops take light from all sides and let it through, so a jet glows against the sun and takes the colour of a blue lamp. No
refraction, no volume: Cycles and EEVEE read the same nodes."""

from __future__ import annotations

import bpy

VERSION = 9                          # raise it when a tree or a material here changes
DROPS, PUFFS = "FR jet drops", "FR jet puffs"
MATS = {"drops": "FR jet water", "puffs": "FR jet mist", "tube": "FR jet core", "wet": "FR jet wet"}
VER_KEY = "fr_jets_ver"
FINER = 300                           # drops a lump becomes in a render, close by
FINEST = 0.00022                     # m a drop is thick at least, per metre from the camera: about half a pixel of a 1080p picture
COVER = 0.35                         # how much of its outline a lump covers at most, by itself
STREAK = 1 / 600.0                   # s a drop is drawn along its way


class N:
    """Writes a node tree: ``n("ShaderNodeMath", a, b, operation="ADD")`` -> its first output."""

    def __init__(self, nt):
        self.nt, self.count = nt, 0

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif v is not None:
            sock.default_value = v

    def node(self, kind, *args, ins=None, **props):
        nd = self.nt.nodes.new(kind)
        nd.location = (180 * (self.count % 12), -220 * (self.count // 12))
        self.count += 1
        for k, v in props.items():
            setattr(nd, k, v)
        for i, v in enumerate(args):
            self.put(nd.inputs[i], v)
        for k, v in (ins or {}).items():
            self.put(nd.inputs[k], v)
        return nd

    def __call__(self, kind, *args, **kw):
        return self.node(kind, *args, **kw).outputs[0]

    def m(self, op, *a, clamp=False):
        return self("ShaderNodeMath", *a, operation=op, use_clamp=clamp)

    def v(self, op, *a):
        nd = self.node("ShaderNodeVectorMath", *a, operation=op)
        return nd.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else nd.outputs[0]

    def scale(self, a, f):
        return self.node("ShaderNodeVectorMath", a, operation="SCALE", ins={"Scale": f}).outputs[0]

    def ramp(self, x, a, b, c=0.0, d=1.0):
        return self("ShaderNodeMapRange", x, a, b, c, d, interpolation_type="SMOOTHSTEP")

    def noise(self, vec, scale, detail=3.0, rough=0.55, dist=0.0):
        return self("ShaderNodeTexNoise", ins={"Vector": vec, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})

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

    def store(self, geo, name, value, kind="FLOAT", domain="POINT"):
        return self("GeometryNodeStoreNamedAttribute", data_type=kind, domain=domain, ins={"Geometry": geo, "Name": name, "Value": value})

    def less(self, a, b):
        return self("FunctionNodeCompare", a, b, data_type="FLOAT", operation="LESS_THAN")

    def switch(self, on, no, yes, kind="FLOAT"):
        return self("GeometryNodeSwitch", input_type=kind, ins={"Switch": on, "False": no, "True": yes})

    def chance(self, seed, key, lo=None, hi=None):
        """A vector of chances (``lo`` given) or one chance 0 … 1, by the piece's own number."""
        nd = self.node("FunctionNodeRandomValue", data_type="FLOAT_VECTOR" if lo is not None else "FLOAT", ins={"ID": key, "Seed": seed})
        if lo is not None:
            nd.inputs[0].default_value, nd.inputs[1].default_value = lo, hi
            return nd.outputs["Value"]
        return nd.outputs["Value"]


def _tree(name: str, *inputs):
    """The node group ``name``, emptied to be written (a kept datablock), or (group, None) when it is up to date."""
    from . import live_made
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get(VER_KEY) == VERSION:
        return ng, None
    if ng is None:
        ng = live_made.made("node_groups", bpy.data.node_groups.new(name, "GeometryNodeTree"))
    ng.nodes.clear()
    have = {(i.name, i.in_out) for i in ng.interface.items_tree}
    for nm, io, ty in (("Geometry", "INPUT", "NodeSocketGeometry"), *((n, "INPUT", ty) for n, ty in inputs),
                       ("Geometry", "OUTPUT", "NodeSocketGeometry")):
        if (nm, io) not in have:
            ng.interface.new_socket(nm, in_out=io, socket_type=ty)
    ng[VER_KEY] = VERSION
    return ng, N(ng)


def drops_tree():
    ng, n = _tree(DROPS, ("Material", "NodeSocketMaterial"))
    if n is None:
        return ng
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    view = n("GeometryNodeIsViewport")
    vel = n.at("velocity")
    rad, wide, long = n.xyz(n.at("fr_size"))
    kind, there, _rnd = n.xyz(n.at("fr_tone"))
    key = n.at("fr_key", "INT")
    cam = n.node("GeometryNodeObjectInfo", n("GeometryNodeInputActiveCamera"), transform_space="ORIGINAL")
    dist = n.v("DISTANCE", n("GeometryNodeInputPosition"), cam.outputs["Location"])
    # far away: fewer, thicker drops, about the same white
    share = n.m("MINIMUM", n.m("POWER", n.m("DIVIDE", 9.0, n.m("MAXIMUM", dist, 1.0)), 0.22), 1.0)
    many = n.m("MULTIPLY", n.m("MULTIPLY", there, FINER), share)
    # … and never so many that a lump fills up: far away its drops are as thick as a pixel, and it would be a white slab
    mean = n.m("MAXIMUM", n.m("MULTIPLY", rad, n.m("MULTIPLY", n.m("POWER", share, -0.55), 0.8)), n.m("MULTIPLY", dist, FINEST))
    one = n.m("MULTIPLY", mean, n.m("ADD", n.m("MULTIPLY", n.v("LENGTH", vel), STREAK * 2), n.m("MULTIPLY", mean, 4.0)))
    most = n.m("DIVIDE", n.m("MULTIPLY", n.m("MULTIPLY", wide, long), COVER * 3.0), n.m("MAXIMUM", one, 1e-9))
    many = n.m("MINIMUM", many, n.m("MAXIMUM", most, 1.0))
    many = n.switch(view, many, n.m("MULTIPLY", there, 7.0))
    pts = n("GeometryNodeMeshToPoints", gi.outputs[0], None, n("GeometryNodeInputPosition"), 0.01)
    dup = n.node("GeometryNodeDuplicateElements", domain="POINT", ins={"Geometry": pts, "Amount": n.m("MULTIPLY", n.m("MAXIMUM", n.m("ADD", many, 0.5), 1.0), n.m("GREATER_THAN", there, 0.0))})
    geo, idx = dup.outputs[0], dup.outputs[1]
    # A float cannot distinguish consecutive copies of high-numbered splash
    # groups. Use integer IDs and leave room for every copy of a group.
    own = n("FunctionNodeIntegerMath", n("FunctionNodeIntegerMath", key, 311, operation="MULTIPLY"), idx, operation="ADD")
    a, b, c = (n.chance(q, own, (-1, -1, -1), (1, 1, 1)) for q in (1, 2, 4))
    ball = n.scale(n.v("ADD", n.v("ADD", a, b), c), 0.55)                   # round, and denser in its middle (two chances make a box)
    way = n.v("NORMALIZE", vel)
    along = n.v("DOT_PRODUCT", ball, way)
    off = n.v("ADD", n.scale(ball, wide), n.scale(way, n.m("MULTIPLY", along, n.m("SUBTRACT", long, wide))))
    size = n.chance(3, own)
    r = n.m("MULTIPLY", rad, n.m("ADD", 0.35, n.m("MULTIPLY", n.m("POWER", size, 3.0), 1.9)))
    r = n.m("MULTIPLY", r, n.m("POWER", share, -0.55))
    r = n.m("MAXIMUM", r, n.m("MULTIPLY", dist, n.switch(view, FINEST, 0.0008)))                # (never thinner than a third of a pixel …
    r = n.m("MINIMUM", r, n.m("MULTIPLY", dist, n.switch(view, 0.004, 0.002)))                  # … nor a white ball before the lens)
    geo = n("GeometryNodeSetPosition", geo, ins={"Offset": off})
    # each drop flies a little its own way
    geo = n.store(geo, "velocity", n.v("ADD", vel, n.scale(b, n.m("MULTIPLY", n.v("LENGTH", vel), 0.05))), "FLOAT_VECTOR")
    geo = n.store(geo, "fr_r", r)
    # the 3D view: points. A render: a streak from where the drop was to where it is
    seen = n("GeometryNodeSetPointRadius", geo, None, n.at("fr_r", "FLOAT"))
    line = n.node("GeometryNodeDuplicateElements", domain="POINT", ins={"Geometry": n.store(geo, "fr_g", n("GeometryNodeInputIndex"), "INT"), "Amount": 2})
    end = line.outputs[1]
    back = n.scale(n.at("velocity"), n.m("MULTIPLY", n.m("SUBTRACT", end, 0.5), STREAK))
    pair = n("GeometryNodeSetPosition", line.outputs[0], ins={"Offset": back})
    # (a drop at rest is still a drop: at least as long as it is thick)
    curves = n("GeometryNodePointsToCurves", pair, n.at("fr_g", "INT"), end)
    # (Cycles 5.2.3 drew nothing of curves made by nodes on a mesh object: thin three-sided slivers instead)
    edge = n("GeometryNodeCurvePrimitiveCircle", 3, ins={"Radius": 1.0})
    sliver = n("GeometryNodeCurveToMesh", curves, edge, ins={"Scale": n.at("fr_r", "FLOAT")})
    out = n.switch(view, n("GeometryNodeSetShadeSmooth", sliver), seen, "GEOMETRY")
    n.put(go.inputs[0], n("GeometryNodeSetMaterial", out, ins={"Material": gi.outputs[1]}))
    return ng


def puffs_tree():
    ng, n = _tree(PUFFS, ("Material", "NodeSocketMaterial"))
    if n is None:
        return ng
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")
    size, thick, rnd = n.xyz(n.at("fr_puff"))
    geo = n.store(gi.outputs[0], "fr_fade", thick)
    geo = n.store(geo, "fr_rnd", rnd)
    pts = n("GeometryNodeMeshToPoints", geo, None, n("GeometryNodeInputPosition"), 0.01)
    quad = n("GeometryNodeMeshCircle", ins={"Vertices": 10, "Radius": 1.05}, fill_type="NGON")      # (no corners: Solid view shows the card)
    quad = n.store(quad, "fr_card", n("GeometryNodeInputPosition"), "FLOAT_VECTOR")
    cam = n.node("GeometryNodeObjectInfo", n("GeometryNodeInputActiveCamera"), transform_space="ORIGINAL")
    ins = n("GeometryNodeInstanceOnPoints", pts, ins={"Selection": n.less(0.0, thick), "Instance": quad, "Rotation": cam.outputs["Rotation"], "Scale": size})
    n.put(go.inputs[0], n("GeometryNodeSetMaterial", n("GeometryNodeRealizeInstances", ins), ins={"Material": gi.outputs[1]}))
    return ng


def tree(kind: str):
    return {"drops": drops_tree, "puffs": puffs_tree}[kind]()


# ------------------------------------------------------------------------------------------------------ materials

def _material(name: str):
    from . import live_made
    m = bpy.data.materials.get(name)
    if m is not None and m.get(VER_KEY) == VERSION:
        return m, None, None
    if m is None:
        m = live_made.made("materials", bpy.data.materials.new(name))
    m.node_tree.nodes.clear()
    m.surface_render_method = "DITHERED"
    m[VER_KEY] = VERSION
    n = N(m.node_tree)
    return m, n, n.node("ShaderNodeOutputMaterial")


def _white(n, c, through, normal=None):
    ins = {"Normal": normal} if normal is not None else {}
    return n("ShaderNodeMixShader", through, n("ShaderNodeBsdfDiffuse", c, ins=ins), n("ShaderNodeBsdfTranslucent", c, ins=ins))


def _spray(n, through=1.5):
    """White from every side. Light from the side one looks from comes back, light from behind comes through – and more of
    it, as fine water throws light mostly onward: that is why a jet glows against the sun. (The two never add up: the
    normal decides which of them a lamp gets.) Lit like a cloud, not like a ball, or a white jet turns grey."""
    up = n.v("NORMALIZE", n.v("ADD", n.scale(n.node("ShaderNodeNewGeometry").outputs["Normal"], 0.45), (0.0, 0.0, 0.7)))
    return n("ShaderNodeAddShader", n("ShaderNodeBsdfDiffuse", (0.93, 0.94, 0.95, 1), ins={"Normal": up}),
             n("ShaderNodeBsdfTranslucent", (0.93 * through, 0.94 * through, 0.95 * through, 1), ins={"Normal": up}))


def drops():
    m, n, out = _material(MATS["drops"])
    if n is None:
        return m
    # (never see-through: behind a jet lie a hundred drops, and Cycles shows black when it runs out of layers)
    n.put(out.inputs[0], _spray(n))
    m.diffuse_color = (0.9, 0.93, 0.95, 1)
    return m


def puffs():
    m, n, out = _material(MATS["puffs"])
    if n is None:
        return m
    uv, rnd, fade = n.attr("fr_card", vector=True), n.attr("fr_rnd"), n.attr("fr_fade")
    tex = n.noise(n.v("ADD", uv, n.vec(n.m("MULTIPLY", rnd, 91.0), n.m("MULTIPLY", rnd, 37.0), n.m("MULTIPLY", fade, 0.6))), 1.4, 2, 0.6)
    a = n.m("MULTIPLY", n.ramp(n.v("LENGTH", uv), 1.0, 0.0), n.m("ADD", 0.12, n.m("MULTIPLY", n.ramp(tex, 0.28, 0.80), 0.88)))
    a = n.m("MULTIPLY", n.m("MULTIPLY", a, fade), 0.38)
    s = _spray(n, 1.8)
    n.put(out.inputs[0], n("ShaderNodeMixShader", a, n("ShaderNodeBsdfTransparent"), s))
    m.diffuse_color = (0.93, 0.945, 0.955, 0.045)
    return m


def tube():
    """Glassy at the nozzle, white threads after a metre or two, then it tears."""
    m, n, out = _material(MATS["tube"])
    if n is None:
        return m
    along, across, left = n.xyz(n.attr("fr_p", vector=True))
    turn = n.m("MULTIPLY", across, 6.28318)
    p = n.vec(n.m("MULTIPLY", along, 1.0), n.m("MULTIPLY", n.m("SINE", turn), 1.6), n.m("MULTIPLY", n.m("COSINE", turn), 1.6))
    thread = n.noise(n.v("MULTIPLY", p, (0.9, 3.2, 3.2)), 1.0, 4, 0.65, 0.4)
    fine = n.noise(n.v("MULTIPLY", p, (5.0, 14.0, 14.0)), 1.0, 3, 0.6)
    white = n.ramp(n.m("ADD", n.m("MULTIPLY", thread, 0.7), n.m("ADD", n.m("MULTIPLY", fine, 0.3), n.m("MULTIPLY", n.m("SUBTRACT", 1.0, left), 1.3))), 0.40, 0.62)
    bump = n("ShaderNodeBump", ins={"Height": n.m("ADD", n.m("MULTIPLY", thread, 0.02), n.m("MULTIPLY", fine, 0.006)), "Distance": 1.0, "Strength": 0.9})
    clear = n("ShaderNodeBsdfPrincipled", ins={"Base Color": (0.42, 0.50, 0.52, 1), "Roughness": 0.08, "IOR": 1.333, "Alpha": 0.55, "Normal": bump})
    s = n("ShaderNodeMixShader", white, clear, _white(n, (0.88, 0.895, 0.905, 1), 0.45, bump))
    whole = n.ramp(n.m("SUBTRACT", n.m("ADD", left, n.m("MULTIPLY", n.m("SUBTRACT", thread, 0.5), 1.4)), n.m("MULTIPLY", n.m("SUBTRACT", 0.6, fine), 0.7)), 0.12, 0.42)
    n.put(out.inputs[0], n("ShaderNodeMixShader", whole, n("ShaderNodeBsdfTransparent"), s))
    m.diffuse_color = (0.85, 0.9, 0.93, 1)
    return m


def wet():
    """A wet skin over what the water lands on: it darkens what is under it, shines like water where one looks along it, and
    stands in pools; foam on it is white and lumpy. ``fr_wet`` = (how wet, pool or running sheen, m of foam)."""
    m, n, out = _material(MATS["wet"])
    if n is None:
        return m
    how, pool, foam = n.xyz(n.attr("fr_wet", vector=True))
    geo = n.node("ShaderNodeNewGeometry")
    P, up = geo.outputs["Position"], n.xyz(geo.outputs["Normal"])[2]
    rag = n.noise(P, 5.0, 5, 0.65)                                  # a ragged rim, not the grid's
    w = n.ramp(n.m("ADD", how, n.m("MULTIPLY", n.m("SUBTRACT", rag, 0.5), 0.9)), 0.30, 0.52)
    w = n.m("MULTIPLY", w, n.ramp(how, 0.0, 0.12))
    # Keep the gradual fall in coverage across the outer fans. The usual
    # puddle threshold makes this light fringe look like a hard edge.
    w = n.m("ADD", w, n.m("MULTIPLY", n.attr("fr_bar"), n.m("SUBTRACT", how, w)))
    # the ground's own unevenness: water stands in its hollows first
    low = n.noise(P, 1.3, 6, 0.6)
    stands = n.ramp(n.m("ADD", pool, n.m("MULTIPLY", n.m("SUBTRACT", low, 0.5), 1.1)), 0.42, 0.56)
    stands = n.m("MULTIPLY", stands, n.ramp(up, 0.9, 0.98))
    dark = n.mix(w, (1, 1, 1, 1), n.mix(stands, (0.46, 0.45, 0.44, 1), (0.36, 0.36, 0.35, 1)))
    grain = n("ShaderNodeBump", ins={"Height": n.noise(P, 60.0, 3, 0.6), "Distance": 0.002, "Strength": n.m("SUBTRACT", 0.55, n.m("MULTIPLY", stands, 0.45))})
    ripple = n("ShaderNodeBump", ins={"Height": n.noise(P, 7.0, 2, 0.5), "Distance": 0.004, "Strength": n.m("MULTIPLY", stands, 0.25), "Normal": grain})
    f = n("ShaderNodeFresnel", ins={"IOR": 1.33, "Normal": ripple})
    shine = n.m("MULTIPLY", w, n.m("MULTIPLY", f, n.m("ADD", 0.30, n.m("MULTIPLY", stands, 0.70))), clamp=True)
    gloss = n("ShaderNodeBsdfGlossy", (1, 1, 1, 1), n.m("SUBTRACT", 0.30, n.m("MULTIPLY", stands, 0.27)), ins={"Normal": ripple})
    s = n("ShaderNodeMixShader", shine, n("ShaderNodeBsdfTransparent", dark), gloss)
    # Narrow moving highlights from the film of water still running down.
    glint = n.m("MULTIPLY", pool, n.ramp(up, .75, .45))
    s = n("ShaderNodeMixShader", n.m("MULTIPLY", glint, .40), s, _white(n, (.53, .68, .79, 1), .15))
    lump = n.m("ADD", n.m("MULTIPLY", n.noise(P, 9.0, 5, 0.7), 0.7), n.m("MULTIPLY", n.noise(P, 45.0, 3, 0.7), 0.3))
    white = n("ShaderNodeBsdfDiffuse", (0.90, 0.905, 0.90, 1), ins={"Normal": n("ShaderNodeBump", ins={"Height": lump, "Distance": 0.06, "Strength": 0.9})})
    lies = n.ramp(n.m("ADD", n.m("MULTIPLY", foam, 22.0), n.m("MULTIPLY", n.m("SUBTRACT", lump, 0.5), 1.3)), 0.35, 0.55)
    n.put(out.inputs[0], n("ShaderNodeMixShader", n.m("MULTIPLY", lies, n("ShaderNodeMath", foam, 0.0005, operation="GREATER_THAN")), s, white))
    m.diffuse_color = (0.12, 0.13, 0.14, 0.45)
    return m


def material(kind: str):
    return {"drops": drops, "puffs": puffs, "tube": tube, "wet": wet}[kind]()


def check() -> None:
    """What an older version of this file made is written again."""
    for kind, name in (("drops", DROPS), ("puffs", PUFFS)):
        ng = bpy.data.node_groups.get(name)
        if ng is not None and ng.get(VER_KEY) != VERSION:
            tree(kind)
    for kind in ("drops", "puffs", "tube", "wet"):
        m = bpy.data.materials.get(MATS[kind])
        if m is not None and m.get(VER_KEY) != VERSION:
            material(kind)
