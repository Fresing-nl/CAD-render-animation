"""The detailed ocean floor (task 0805): what ``core/ocean_floor.py`` says, in Blender.

``surroundings._build_under_water`` calls :func:`make` when "Detailed ocean floor" is on. It gives the seabed object
("FR Sea: seabed") and the things on it ("FR Sea: stones") a Geometry Nodes modifier each. Both objects slide with "FR
seabed motion" as before, so their own coordinates are the seabed's; the detail is made in a **window** round the
cut-away box that stays with the vessel. Its points and cells are counted in the seabed's coordinates, so the ground
slides through the window without a jump, new ground comes in for ever and no stone changes its place on it.

- "FR Sea: floor ways" – a hidden mesh at the window's middle: the clear ways of the cables and of what stands on the bed.
- "FR floor height" – the one height (waves, megaripples, hollows, ledges; flat on the ways; hollows at boulders and
  piles) the ground, the things, the soil section's top edge and the water's lower edge all read.
- "FR floor things" – pebbles and shells (near the camera, in a render), stones, boulders, seaweed, things people left.
- the shapes are in "FR floor shapes", a collection no scene shows.

Everything is derived: made again from the five settings (``sea_floor*``) at every build of the sea.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np

from ..core import ocean_floor as F
from . import build

VERSION = 2                                 # of the node groups and materials: raise it when one changes
SHAPES = "FR floor shapes"
WAYS = "FR Sea: floor ways"
MOD = "FR ocean floor"
RIM = "FR floor rim"                        # on the soil section and the water ring: their edges follow the floor
LIGHT = "fr_bed_light"                      # object property (RGB): core.ocean_floor.bed_light
BOX = "fr_bed_box_"                         # + o, u, s: object properties, the cut-away's walls (``set_light``)
BEHIND = (0.10, 0.70, 0.90)                 # the share of the bed's light behind them
GROW = "fr_bed_grow"                        # object property: 0 … 1, how much green and olive growth the light allows
LOOK = "fr_look"                            # point attribute of the ground: (coarse patches, clouds, the ripples' bend)
PLAIN = "fr_floor_ring"                     # point attribute of the plain square: (x ±1, y ±1, 1 = inner corner)
SINK = 0.08                                 # m: the window's edge ends this far under the plain square
OFF = 0.8                                   # m: the plain square reaches this far in under the window's edge
FAR = 6000.0
RIM_STEP = 0.25                             # m between the points of the soil section's and the water's edges on it


def wanted(s) -> bool:
    return bool(getattr(s, "sea_floor", False))


def key_of(s) -> list:
    return [s.sea_floor_kind, round(float(s.sea_floor_much), 3), int(bool(s.sea_floor_left))]


def light_of(s) -> tuple:
    return F.bed_light(float(s.sea_depth), float(s.sea_clarity))


# ---- node helpers -------------------------------------------------------------------------------------------------


def _nb(nt):
    from .surroundings import _NB

    class B(_NB):
        def noise(self, vec, scale, detail=2.0, rough=0.5, kind="ShaderNodeTexNoise"):
            n = self.new(kind)
            n.inputs["Scale"].default_value = scale
            n.inputs["Detail"].default_value = detail
            n.inputs["Roughness"].default_value = rough
            self.put(n.inputs["Vector"], vec)
            return n.outputs[0]

        def flat(self, *a, **k):
            """A noise in x and y only: the ground is nearly flat, and this is much less work per ray."""
            out = self.noise(*a, **k)
            out.node.noise_dimensions = "2D"
            return out

        def add(self, a, c):
            return self.math("ADD", a, c)

        def mul(self, a, c):
            return self.math("MULTIPLY", a, c)

        def clamp(self, v):
            return self.math("MINIMUM", self.math("MAXIMUM", v, 0.0), 1.0)

        def attr(self, name, kind="FLOAT"):
            n = self.new("GeometryNodeInputNamedAttribute", data_type=kind)
            n.inputs["Name"].default_value = name
            return n.outputs["Attribute"]

        def store(self, geo, name, value, kind="FLOAT", domain="POINT"):
            n = self.new("GeometryNodeStoreNamedAttribute", data_type=kind, domain=domain)
            n.inputs["Name"].default_value = name
            self.put(n.inputs["Geometry"], geo)
            self.put(n.inputs["Value"], value)
            return n.outputs[0]

        def switch(self, flag, no, yes, kind="GEOMETRY"):
            n = self.new("GeometryNodeSwitch", input_type=kind)
            self.put(n.inputs["Switch"], flag)
            self.put(n.inputs["False"], no)
            self.put(n.inputs["True"], yes)
            return n.outputs[0]

        def join(self, *geos):
            n = self.new("GeometryNodeJoinGeometry")
            for g in geos:
                self.nt.links.new(g, n.inputs[0])
            return n.outputs[0]

        def call(self, ng, **inputs):
            n = self.new("GeometryNodeGroup", node_tree=ng)
            for k, v in inputs.items():
                self.put(n.inputs[k.replace("_", " ")], v)
            return n.outputs

    return B(nt)


_KINDS = {"geo": "NodeSocketGeometry", "f": "NodeSocketFloat", "v": "NodeSocketVector", "i": "NodeSocketInt",
          "b": "NodeSocketBool", "ob": "NodeSocketObject", "col": "NodeSocketCollection", "mat": "NodeSocketMaterial"}


def _tree(name: str, ins, outs):
    """(node group, its B, the group's inputs, its output node), or (group, None, None, None) when it is there."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_floor_v") == VERSION:
        return ng, None, None, None
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.nodes.clear()
    ng.interface.clear()
    for k, n in ins:
        ng.interface.new_socket(n, in_out="INPUT", socket_type=_KINDS[k])
    for k, n in outs:
        ng.interface.new_socket(n, in_out="OUTPUT", socket_type=_KINDS[k])
    ng["fr_floor_v"] = VERSION
    ng["fr_env"] = "floor"
    b = _nb(ng)
    return ng, b, b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput")


def _coarse(b, xy, gravel):
    """Patches of coarser ground, 0 … 1 (where the stones lie; the ground's look reads it from :data:`LOOK`)."""
    n = b.noise(xy, 0.13, 3.0, 0.55)
    mid = b.math("MULTIPLY_ADD", gravel, -0.42, 0.71)
    return b.ramp(n, b.math("SUBTRACT", mid, 0.05), b.add(mid, 0.05), smooth=True)


def _ledge(b, xy):
    """The rock's own height 0 … 1 (terraces); under ~0.35 sand lies on it."""
    n = b.noise(xy, 0.10, 5.0, 0.52)
    return b.ramp(n, 0.30, 0.70)


# ---- the points of one kind ------------------------------------------------------------------------------------------


def _points_group():
    """One point per cell of a rectangle, counted in the seabed's coordinates: kept by its share, off the ways. Attributes
    ``size`` (m), ``r1`` / ``r2`` (0 … 1)."""
    ng, b, G, out = _tree("FR floor points", (
        ("geo", "Ways"), ("v", "Centre"), ("f", "Size X"), ("f", "Size Y"), ("f", "Cell"), ("i", "Seed"), ("f", "Share"),
        ("f", "Gravel"), ("f", "Size Min"), ("f", "Size Max"), ("f", "Reach"), ("b", "On"), ("f", "Group")), (("geo", "Points"),))
    if b is None:
        return ng
    cell = G["Cell"]
    c = b.sep(G["Centre"])

    def count(size):
        return b.add(b.math("CEIL", b.math("DIVIDE", size, cell)), 1.0)
    nx, ny = count(G["Size X"]), count(G["Size Y"])
    i0 = b.math("FLOOR", b.math("DIVIDE", b.math("SUBTRACT", c["X"], b.mul(G["Size X"], 0.5)), cell))
    j0 = b.math("FLOOR", b.math("DIVIDE", b.math("SUBTRACT", c["Y"], b.mul(G["Size Y"], 0.5)), cell))
    index = b.new("GeometryNodeInputIndex").outputs[0]
    i = b.add(i0, b.math("MODULO", index, nx))
    j = b.add(j0, b.math("FLOOR", b.math("DIVIDE", b.add(index, 0.25), nx)))

    def whole(v):
        n = b.new("FunctionNodeFloatToInt", rounding_mode="ROUND")
        b.put(n.inputs[0], v)
        return n.outputs[0]

    def hashed(v, seed):
        n = b.new("FunctionNodeHashValue", data_type="INT")
        b.put(next(s for s in n.inputs if s.enabled and s.name == "Value"), v)
        b.put(n.inputs["Seed"], seed)
        return n.outputs[0]
    ident = hashed(whole(i), hashed(whole(j), G["Seed"]))

    def rand(seed):
        n = b.new("FunctionNodeRandomValue", data_type="FLOAT")
        b.put(n.inputs["ID"], ident)
        n.inputs["Seed"].default_value = seed
        return n.outputs["Value"]
    x = b.mul(b.add(i, b.math("MULTIPLY_ADD", rand(1), 0.86, 0.07)), cell)
    y = b.mul(b.add(j, b.math("MULTIPLY_ADD", rand(2), 0.86, 0.07)), cell)
    pts = b.new("GeometryNodePoints")
    b.put(pts.inputs["Count"], b.switch(G["On"], 0, whole(b.mul(nx, ny)), "INT"))
    b.put(pts.inputs["Position"], b.comb(x, y, 0.0))
    geo = pts.outputs[0]
    # (the numbers are kept before any point goes: they come from the cell, by the point's index)
    ratio = b.math("DIVIDE", G["Size Max"], G["Size Min"])
    geo = b.store(geo, "size", b.mul(G["Size Min"], b.math("POWER", ratio, b.math("POWER", rand(3), 2.0))))
    geo = b.store(geo, "r1", rand(4))
    geo = b.store(geo, "r2", rand(5))
    geo = b.store(geo, "cell", b.add(b.mul(i, 3.0), b.mul(j, 5.0)))      # (picks a shape no neighbouring cell has)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    p = b.sep(pos)
    odds = b.mul(G["Share"], b.math("MULTIPLY_ADD", _coarse(b, pos, G["Gravel"]), 0.9, 0.55))
    heaps = b.ramp(b.noise(b.vec("ADD", pos, (31.0, 7.0, 0.0)), 0.30, 1.0), 0.40, 0.60, 0.25, 1.75, True)
    odds = b.mul(odds, b.add(b.mul(G["Group"], b.math("SUBTRACT", heaps, 1.0)), 1.0))
    near = b.new("GeometryNodeProximity", target_element="FACES")
    b.put(near.inputs[0], G["Ways"])
    clear = b.math("GREATER_THAN", near.outputs["Distance"], b.mul(b.attr("size"), G["Reach"]))
    inside = b.mul(b.math("LESS_THAN", b.math("ABSOLUTE", b.math("SUBTRACT", p["X"], c["X"])), b.mul(G["Size X"], 0.5)),
                   b.math("LESS_THAN", b.math("ABSOLUTE", b.math("SUBTRACT", p["Y"], c["Y"])), b.mul(G["Size Y"], 0.5)))
    geo = b.store(geo, "keep", b.mul(b.mul(clear, inside), b.math("LESS_THAN", rand(6), odds)))
    gone = b.new("GeometryNodeDeleteGeometry", domain="POINT")
    b.put(gone.inputs[0], geo)
    b.put(gone.inputs["Selection"], b.math("LESS_THAN", b.attr("keep"), 0.5))
    b.put(out.inputs[0], gone.outputs[0])
    return ng


# ---- the height ------------------------------------------------------------------------------------------------------

_FLOOR_INS = (("ob", "Ways"), ("f", "Size X"), ("f", "Size Y"), ("f", "Waves"), ("f", "Mega"), ("f", "Hollows"),
              ("f", "Ledges"), ("f", "Gravel"), ("f", "Boulders"), ("f", "Boulder Min"), ("f", "Boulder Max"))


def _set_group():
    """What the ground, the things and the edges share: from the seabed's place ("Bed", world) the clear ways, the
    window's middle and the boulders in the seabed's coordinates."""
    ng, b, G, out = _tree("FR floor window", (("v", "Bed"), *_FLOOR_INS),
                          (("geo", "Ways"), ("v", "Centre"), ("geo", "Boulders")))
    if b is None:
        return ng
    info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(info.inputs["Object"], G["Ways"])
    centre = b.vec("SUBTRACT", info.outputs["Location"], G["Bed"])
    cs = b.sep(centre)
    centre = b.comb(cs["X"], cs["Y"], 0.0)
    move = b.new("GeometryNodeTransform")
    b.put(move.inputs[0], info.outputs["Geometry"])
    b.put(move.inputs["Translation"], centre)
    pts = b.call(_points_group(), Ways=move.outputs[0], Centre=centre, Size_X=G["Size X"], Size_Y=G["Size Y"],
                 Cell=F.CELLS["boulders"], Seed=F.SEEDS["boulders"], Share=G["Boulders"], Gravel=G["Gravel"],
                 Size_Min=G["Boulder Min"], Size_Max=G["Boulder Max"], Reach=0.75, On=True, Group=0.6)[0]
    b.put(out.inputs[0], move.outputs[0])
    b.put(out.inputs[1], centre)
    b.put(out.inputs[2], pts)
    return ng


def _height_group():
    ng, b, G, out = _tree("FR floor height", (
        ("v", "Position"), ("geo", "Ways"), ("v", "Centre"), ("geo", "Boulders"), *_FLOOR_INS[1:7]),
        (("f", "Height"), ("f", "Way")))
    if b is None:
        return ng
    p = b.sep(G["Position"])
    xy = b.comb(p["X"], p["Y"], 0.0)

    def swing(v, amp):                       # noise 0 … 1 round 0.5 -> about ± amp / 2
        return b.mul(b.math("SUBTRACT", v, 0.5), b.mul(amp, 2.0))
    h = swing(b.noise(xy, 0.055, 2.0, 0.45), G["Waves"])
    bend = b.mul(b.noise(xy, 0.07, 1.0), 9.0)
    wave = b.math("SINE", b.add(b.vec("DOT_PRODUCT", xy, (1.02, 0.31, 0.0)), bend))
    patchy = b.ramp(b.noise(b.vec("ADD", xy, (71.0, 13.0, 0.0)), 0.045, 1.0), 0.38, 0.6, smooth=True)
    h = b.add(h, b.mul(b.mul(wave, 0.5), b.mul(patchy, G["Mega"])))
    pit = b.ramp(b.noise(b.vec("ADD", xy, (17.0, 53.0, 0.0)), 0.42, 1.0), 0.58, 0.76, smooth=True)
    h = b.math("SUBTRACT", h, b.mul(pit, G["Hollows"]))
    r = b.mul(_ledge(b, xy), 5.0)            # five terraces, their edges a little rounded
    low = b.math("FLOOR", r)
    step = b.add(low, b.ramp(b.math("SUBTRACT", r, low), 0.30, 1.0, smooth=True))
    rough = b.mul(b.math("SUBTRACT", b.noise(xy, 0.9, 3.0, 0.6), 0.5), 0.35)
    h = b.add(h, b.mul(b.add(b.math("SUBTRACT", b.mul(step, 0.2), 0.45), b.mul(rough, b.ramp(r, 1.2, 2.2))), G["Ledges"]))
    # flat on the ways, a hollow round a pile
    near = b.new("GeometryNodeProximity", target_element="FACES")
    b.put(near.inputs[0], G["Ways"])
    b.put(near.inputs["Sample Position"], xy)
    gap = near.outputs["Distance"]
    h = b.mul(h, b.ramp(gap, 0.0, 2.6, smooth=True))

    def way(name):
        n = b.new("GeometryNodeSampleNearestSurface", data_type="FLOAT")
        b.put(n.inputs["Mesh"], G["Ways"])
        b.put(n.inputs["Value"], b.attr(name))
        b.put(n.inputs["Sample Position"], xy)
        return n.outputs[0]
    h = b.math("SUBTRACT", h, b.mul(way("scour"), b.ramp(gap, 0.0, b.math("MAXIMUM", way("reach"), 0.01), 1.0, 0.0, True)))
    # a hollow before each boulder, a little sand behind it (the current runs to +x)
    near_b = b.new("GeometryNodeSampleNearest", domain="POINT")
    b.put(near_b.inputs["Geometry"], G["Boulders"])
    b.put(near_b.inputs["Sample Position"], xy)

    def boulder(value, kind):
        n = b.new("GeometryNodeSampleIndex", data_type=kind, domain="POINT")
        b.put(n.inputs["Geometry"], G["Boulders"])
        b.put(n.inputs["Value"], value)
        b.put(n.inputs["Index"], near_b.outputs[0])
        return n.outputs[0]
    size = boulder(b.attr("size"), "FLOAT")
    d = b.sep(b.vec("SUBTRACT", xy, boulder(b.new("GeometryNodeInputPosition").outputs[0], "FLOAT_VECTOR")))
    s = b.math("MAXIMUM", size, 0.05)
    dx, dy = b.math("DIVIDE", d["X"], s), b.math("DIVIDE", d["Y"], s)

    def bell(ox, wx, wy):
        ax = b.math("POWER", b.math("DIVIDE", b.math("SUBTRACT", dx, ox), wx), 2.0)
        ay = b.math("POWER", b.math("DIVIDE", dy, wy), 2.0)
        return b.math("EXPONENT", b.mul(b.add(ax, ay), -1.0))
    dent = b.math("SUBTRACT", b.mul(bell(1.1, 0.8, 0.45), 0.10), b.mul(bell(-0.15, 0.75, 0.75), 0.17))
    off = b.mul(b.math("GREATER_THAN", size, 0.01), b.ramp(gap, 0.0, 0.8, smooth=True))    # never under a cable
    h = b.add(h, b.mul(b.mul(dent, size), off))
    # down under the plain square at the window's edge
    c = b.vec("ABSOLUTE", b.vec("SUBTRACT", xy, G["Centre"]))
    cs = b.sep(c)
    edge = b.math("MINIMUM", b.math("SUBTRACT", b.mul(G["Size X"], 0.5), cs["X"]),
                  b.math("SUBTRACT", b.mul(G["Size Y"], 0.5), cs["Y"]))
    keep = b.ramp(edge, 0.9, 5.0, smooth=True)
    h = b.math("SUBTRACT", b.mul(h, keep), b.ramp(edge, 0.0, 1.0, SINK, 0.0))
    b.put(out.inputs["Height"], h)
    b.put(out.inputs["Way"], b.ramp(gap, 0.0, 1.6, 1.0, 0.0, True))
    return ng


def _passed(G, names=None) -> dict:
    return {n.replace(" ", "_"): G[n] for _k, n in _FLOOR_INS if names is None or n in names}


_HEIGHT = ("Size X", "Size Y", "Waves", "Mega", "Hollows", "Ledges")


def _own_place(b):
    own = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(own.inputs["Object"], b.new("GeometryNodeSelfObject").outputs[0])
    return own.outputs["Location"]


def _ground_group():
    """The seabed object's modifier: the plain square round the window and the ground in it."""
    ng, b, G, out = _tree("FR ocean floor", (("geo", "Geometry"), *_FLOOR_INS, ("f", "Step"), ("f", "View step"),
                                             ("mat", "Material")), (("geo", "Geometry"),))
    if b is None:
        return ng
    ways, centre, boulders = b.call(_set_group(), Bed=_own_place(b), **_passed(G))
    c = b.sep(centre)
    step = b.switch(b.new("GeometryNodeIsViewport").outputs[0], G["Step"], G["View step"], "FLOAT")

    def side(size, mid):                     # an even number of steps, points on whole steps of the seabed
        n = b.mul(b.math("CEIL", b.math("DIVIDE", size, b.mul(step, 2.0))), 2.0)
        return n, b.mul(b.math("ROUND", b.math("DIVIDE", mid, step)), step)
    nx, x0 = side(G["Size X"], c["X"])
    ny, y0 = side(G["Size Y"], c["Y"])
    grid = b.new("GeometryNodeMeshGrid")
    b.put(grid.inputs["Size X"], b.mul(nx, step))
    b.put(grid.inputs["Size Y"], b.mul(ny, step))
    b.put(grid.inputs["Vertices X"], b.add(nx, 1.0))
    b.put(grid.inputs["Vertices Y"], b.add(ny, 1.0))
    at = b.vec("ADD", b.new("GeometryNodeInputPosition").outputs[0], b.comb(x0, y0, 0.0))
    move = b.new("GeometryNodeSetPosition")
    b.put(move.inputs["Geometry"], grid.outputs["Mesh"])
    b.put(move.inputs["Position"], at)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    h, way = b.call(_height_group(), Position=pos, Ways=ways, Centre=centre, Boulders=boulders, **_passed(G, _HEIGHT))
    geo = b.store(move.outputs[0], "fr_way", way)
    # the slow patterns of the look, once per point (in the material they cost a close-up 0.4 x more render time)
    flat = b.comb(b.sep(pos)["X"], b.sep(pos)["Y"], 0.0)
    geo = b.store(geo, LOOK, b.comb(_coarse(b, flat, G["Gravel"]), b.noise(flat, 0.31, 3.0, 0.6),
                                    b.noise(flat, 0.35, 1.0)), "FLOAT_VECTOR")
    geo = b.store(geo, "fr_ledge", _ledge(b, flat))
    lift = b.new("GeometryNodeSetPosition")
    b.put(lift.inputs["Geometry"], geo)
    b.put(lift.inputs["Offset"], b.comb(0.0, 0.0, h))
    # the plain square: a ring whose inner corners follow the window
    k = b.sep(b.attr(PLAIN, "FLOAT_VECTOR"))

    def corner(sign, size, mid):
        return b.add(mid, b.mul(sign, b.math("SUBTRACT", b.mul(size, 0.5), OFF)))
    ring = b.new("GeometryNodeSetPosition")
    b.put(ring.inputs["Geometry"], G["Geometry"])
    b.put(ring.inputs["Selection"], b.math("GREATER_THAN", k["Z"], 0.5))
    b.put(ring.inputs["Position"], b.comb(corner(k["X"], G["Size X"], c["X"]), corner(k["Y"], G["Size Y"], c["Y"]), 0.0))
    smooth = b.new("GeometryNodeSetShadeSmooth")
    b.put(smooth.inputs[0], b.join(b.store(ring.outputs[0], LOOK, (0.0, 0.5, 0.5), "FLOAT_VECTOR"), lift.outputs[0]))
    mat = b.new("GeometryNodeSetMaterial")
    b.put(mat.inputs["Geometry"], smooth.outputs[0])
    b.put(mat.inputs["Material"], G["Material"])
    b.put(out.inputs[0], mat.outputs[0])
    return ng


def _things_group():
    """The stones object's modifier: everything that lies on the ground, as instances of the shapes."""
    ng, b, G, out = _tree("FR floor things", (
        ("geo", "Geometry"), *_FLOOR_INS, ("f", "Pebbles"), ("f", "Shells"), ("f", "Stones"), *(("f", p) for p in F.PLANTS),
        ("b", "Left"), ("col", "Rocks"), ("col", "View rocks"), ("col", "Shell shapes"),
        ("col", "Left shapes"), ("col", "Feet"), ("col", "Left feet"), *(("col", p + " shapes") for p in F.PLANTS)), (("geo", "Geometry"),))
    if b is None:
        return ng
    bed = _own_place(b)
    ways, centre, boulders = b.call(_set_group(), Bed=bed, **_passed(G))
    view = b.new("GeometryNodeIsViewport").outputs[0]
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    cam = b.new("GeometryNodeInputActiveCamera").outputs[0]
    ci = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(ci.inputs["Object"], cam)
    eye = b.vec("SUBTRACT", ci.outputs["Location"], bed)
    es = b.sep(eye)
    close = b.new("FunctionNodeBooleanMath", operation="NIMPLY")       # near the ground, and not the 3D view
    b.put(close.inputs[0], b.math("LESS_THAN", b.math("ABSOLUTE", es["Z"]), F.NEAR[1]))
    b.put(close.inputs[1], view)
    w = b.sep(centre)

    def placed(points, sunk, flat):
        """The points at their height, sunk in; ``flat``: how far they lean (rad)."""
        h = b.call(_height_group(), Position=pos, Ways=ways, Centre=centre, Boulders=boulders, **_passed(G, _HEIGHT))[0]
        # (the hollow before a boulder is worked out at its middle too: the boulder sits in it)
        up = b.new("GeometryNodeSetPosition")
        b.put(up.inputs["Geometry"], points)
        b.put(up.inputs["Offset"], b.comb(0.0, 0.0, b.math("MULTIPLY_ADD", b.attr("size"), 0.28 - sunk, h)))
        turn = b.comb(b.mul(b.math("SUBTRACT", b.attr("r2"), 0.5), 2.0 * flat),
                      b.mul(b.math("SUBTRACT", b.math("FRACT", b.mul(b.attr("r2"), 7.31)), 0.5), 2.0 * flat),
                      b.mul(b.attr("r1"), 6.2832))
        return up.outputs[0], turn

    def shapes(collection):
        n = b.new("GeometryNodeCollectionInfo", transform_space="ORIGINAL")
        b.put(n.inputs["Collection"], collection)
        n.inputs["Separate Children"].default_value = True
        n.inputs["Reset Children"].default_value = True
        return n.outputs[0]

    def put(points, turn, what, count, scale, pick="r1", select=None):
        n = b.new("GeometryNodeInstanceOnPoints")
        b.put(n.inputs["Points"], points)
        b.put(n.inputs["Instance"], what)
        n.inputs["Pick Instance"].default_value = True
        idx = b.new("FunctionNodeFloatToInt", rounding_mode="FLOOR")
        b.put(idx.inputs[0], b.add(b.math("FLOORED_MODULO", b.attr("cell"), float(count)), 0.25) if pick == "cell" else
              b.mul(b.math("FRACT", b.mul(b.attr(pick) if isinstance(pick, str) else pick, 91.7)), count - 0.001))
        b.put(n.inputs["Instance Index"], idx.outputs[0])
        b.put(n.inputs["Rotation"], turn)
        b.put(n.inputs["Scale"], scale)
        if select is not None:
            b.put(n.inputs["Selection"], select)
        return n.outputs[0]
    size = b.attr("size")
    # small in the last metres of the window (behind the water): nothing starts or ends with a jump
    c = b.sep(b.vec("ABSOLUTE", b.vec("SUBTRACT", pos, centre)))
    edge = b.math("MINIMUM", b.math("SUBTRACT", b.mul(G["Size X"], 0.5), c["X"]),
                  b.math("SUBTRACT", b.mul(G["Size Y"], 0.5), c["Y"]))
    full = b.mul(size, b.ramp(edge, 1.0, 6.0, smooth=True))
    gone = b.ramp(b.vec("DISTANCE", pos, eye), F.NEAR[0], F.NEAR[1], 1.0, 0.0, True)
    rocks = b.switch(view, shapes(G["Rocks"]), shapes(G["View rocks"]))

    def cells(kind, share, lo_hi, reach, on=True, near=False, group=1.0):
        half = F.NEAR[1]
        return b.call(_points_group(), Ways=ways, Centre=b.comb(es["X"], es["Y"], 0.0) if near else centre,
                      Size_X=2 * half if near else G["Size X"], Size_Y=2 * half if near else G["Size Y"],
                      Cell=F.CELLS[kind], Seed=F.SEEDS[kind], Share=share, Gravel=G["Gravel"], Size_Min=lo_hi[0],
                      Size_Max=lo_hi[1], Reach=reach, On=on, Group=group)[0]
    made = []
    bp, bt = placed(boulders, F.SUNK["boulders"], 0.25)
    made.append(put(bp, bt, rocks, F.VARIANTS["rock"], full, "cell"))
    full_picture = b.new("FunctionNodeBooleanMath", operation="NOT")         # (the 3D view plays: boulders only)
    b.put(full_picture.inputs[0], view)
    sp, st = placed(cells("stones", G["Stones"], F.SIZES["stones"], 0.75, full_picture.outputs[0]), F.SUNK["stones"], 0.35)
    made.append(put(sp, st, rocks, F.VARIANTS["rock"], full, "cell"))
    inside = b.math("GREATER_THAN", edge, 0.0)
    for kind, share, what, n, flat in (("pebbles", G["Pebbles"], rocks, F.VARIANTS["rock"], 0.5),
                                       ("shells", G["Shells"], shapes(G["Shell shapes"]), F.VARIANTS["shell"], 0.4)):
        p, t = placed(cells(kind, share, F.SIZES[kind], 1.0, close.outputs[0], True), F.SUNK[kind], flat)
        made.append(put(p, t, what, n, b.mul(size, gone), "r2", inside))
    lp, lt = placed(cells("left", F.LEFT_SHARE, (1.0, 1.0001), F.LEFT_REACH, G["Left"], group=0.0), 0.30, 0.0)
    made.append(put(lp, lt, shapes(G["Left shapes"]), len(F.LEFT), full, "cell"))

    # the plants: each stone's feet (its own shape's) as points; which plant stands there comes from the place on the bed
    # (every kind in patches of its own), the stone's size and the foot's own number – never from a count of points
    def feet(points, turn, what, count):
        real = b.new("GeometryNodeRealizeInstances")
        b.put(real.inputs[0], put(points, turn, what, count, full, "cell"))
        return real.outputs[0]
    on_rock = b.join(feet(bp, bt, shapes(G["Feet"]), F.VARIANTS["rock"]), feet(sp, st, shapes(G["Feet"]), F.VARIANTS["rock"]))
    on_left = feet(lp, lt, shapes(G["Left feet"]), len(F.LEFT))
    near = b.new("GeometryNodeProximity", target_element="FACES")
    b.put(near.inputs[0], ways)
    xy = b.sep(pos)
    b.put(near.inputs["Sample Position"], b.comb(xy["X"], xy["Y"], 0.0))
    own = b.add(b.add(b.mul(b.attr("r1"), 61.3), b.mul(b.attr("r2"), 23.9)), b.mul(b.attr("foot"), 0.618))
    small = []
    for k, plant in enumerate(F.PLANTS):
        lo, hi = F.PLANT_SIZE[plant]

        def rand(n):
            return b.math("FRACT", b.mul(b.math("SINE", b.add(own, 7.7 * k + 2.3 * n)), 917.3))
        fine = plant in ("red", "turf")
        tall = b.math("MULTIPLY_ADD", rand(1), hi - lo, lo)
        if plant != "turf":                 # (a small stone does not hold a big plant)
            tall = b.mul(tall, b.ramp(size, F.PLANT_ON[plant], 1.3, 0.55, 1.0))
        patch = b.ramp(b.noise(b.vec("ADD", pos, (13.0 * k, 29.0 * k + 5.0, 0.0)), 0.24, 1.0), 0.42, 0.56, 0.06, 1.0, True)
        room = b.math("LESS_THAN", b.attr("foot"), {"kelp": 2.5, "bush": 3.5}.get(plant, 99.0))
        clear = b.math("GREATER_THAN", near.outputs["Distance"], b.mul(tall, 1.25))    # (never over a cable)
        grows = b.mul(b.mul(room, clear), b.mul(b.math("GREATER_THAN", size, F.PLANT_ON[plant]), inside))
        grows = b.mul(grows, b.math("LESS_THAN", rand(2), b.mul(b.mul(G[plant], patch), {"red": 0.42, "turf": 0.8}.get(plant, 0.75))))
        lean = b.comb(0.0, 0.0, b.mul(b.math("SUBTRACT", rand(3), 0.5), 0.9))
        scale = b.mul(tall, b.ramp(edge, 1.0, 6.0))
        if fine:
            scale = b.mul(scale, gone)
        if plant == "turf":                 # a mat, as wide as the stone gives room
            wide = b.mul(b.math("MINIMUM", b.mul(size, 0.17), 0.16), gone)
            scale = b.comb(wide, wide, scale)
        what, n = shapes(G[plant + " shapes"]), F.VARIANTS[plant]
        if fine:                            # (not in the 3D view, which plays: a switch leaves them unworked there)
            small.append(put(on_left, lean, what, n, scale, rand(4), grows))
            small.append(put(on_rock, lean, what, n, scale, rand(4), grows))
        else:
            made.append(put(on_rock, lean, what, n, scale, rand(4), grows))
    only = b.new("GeometryNodeSwitch", input_type="GEOMETRY")
    b.put(only.inputs["Switch"], view)
    b.put(only.inputs["False"], b.join(*small))
    made.append(only.outputs[0])
    b.put(out.inputs[0], b.join(*made))
    return ng


def _rim_group():
    """The soil section and the water ring: their points marked by ``fr_rim`` go to the floor's height there."""
    ng, b, G, out = _tree("FR floor rim", (("geo", "Geometry"), *_FLOOR_INS, ("ob", "Bed"), ("f", "Over")),
                          (("geo", "Geometry"),))
    if b is None:
        return ng
    info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(info.inputs["Object"], G["Bed"])
    bed = info.outputs["Location"]
    ways, centre, boulders = b.call(_set_group(), Bed=bed, **_passed(G))
    pos = b.attr("fr_rim", "FLOAT_VECTOR")         # (x, y before the waves moved them, 1 = on the edge)
    off = b.vec("SUBTRACT", _own_place(b), bed)
    h = b.call(_height_group(), Position=b.vec("ADD", pos, off), Ways=ways, Centre=centre, Boulders=boulders,
               **_passed(G, _HEIGHT))[0]
    p, o = b.sep(pos), b.sep(off)
    move = b.new("GeometryNodeSetPosition")
    b.put(move.inputs["Geometry"], G["Geometry"])
    b.put(move.inputs["Selection"], b.math("GREATER_THAN", p["Z"], 0.5))
    b.put(move.inputs["Position"], b.comb(p["X"], p["Y"], b.add(b.math("SUBTRACT", h, o["Z"]), G["Over"])))
    b.put(out.inputs[0], move.outputs[0])
    return ng


# ---- materials ---------------------------------------------------------------------------------------------------------


def _material(name: str, role: str, draw, cut: bool):
    """A floor material (made once per version): ``draw(t, b, light)`` gives its shader; ``cut``: open in the box."""
    from . import surroundings as sur
    name = sur.MAT_PREFIX + "floor " + name + (" ground cut" if cut else "")
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_floor_v") == VERSION:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    t = sur._NT(mat)
    b = _nb(t.nt)
    shader = draw(t, b)
    out = t.node("ShaderNodeOutputMaterial")
    t.link(shader, out.inputs["Surface"])
    mat["fr_floor_v"] = VERSION
    mat["fr_env"] = role
    if cut:
        sur._add_box_cut(mat)
    return mat


def lit(b, colour):
    """The colour times the light that reaches the bed (the object's own :data:`LIGHT`); behind the cut-away's walls
    (:data:`BOX`) less and bluer: there the daylight came down through the water, and warm sand glowed through it."""
    def own(name):
        return b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=name).outputs["Vector"]
    u, size = own(BOX + "u"), b.sep(own(BOX + "s"))
    d = b.vec("SUBTRACT", b.new("ShaderNodeNewGeometry").outputs["Position"], own(BOX + "o"))
    mid = b.math("MULTIPLY", size["X"], 0.5)
    along = b.math("SUBTRACT", b.math("ABSOLUTE", b.math("SUBTRACT", b.vec("DOT_PRODUCT", d, u), mid)), mid)
    side = b.math("SUBTRACT", b.math("ABSOLUTE", b.vec("DOT_PRODUCT", d, b.vec("CROSS_PRODUCT", u, (0.0, 0.0, 1.0)))),
                  size["Y"])
    out = b.math("MULTIPLY", b.ramp(b.math("MAXIMUM", along, side), 0.0, 0.6), size["Z"])
    shade = b.vec("ADD", (1.0, 1.0, 1.0), b.vec("SCALE", tuple(v - 1.0 for v in BEHIND), scale=out))
    return b.vec("MULTIPLY", colour if not isinstance(colour, tuple) else colour[:3],
                 b.vec("MULTIPLY", own(LIGHT), shade))


def set_light(ob, s, box) -> None:
    """The object's light (and where the cut-away's walls are) for :func:`lit`."""
    ob[LIGHT] = light_of(s)
    ob[GROW] = F.plant_share("red", float(s.sea_depth), 1.0)
    ob[BOX + "o"] = (*box["origin"][:2], 0.0) if box else (0.0, 0.0, 0.0)
    ob[BOX + "u"] = (*box["dir"][:2], 0.0) if box else (1.0, 0.0, 0.0)
    ob[BOX + "s"] = (float(box["length"]), float(box["width"]) / 2, 1.0) if box else (0.0, 0.0, 0.0)


def seen(t, b, shader, colour):
    """``shader`` for what the camera sees; light that only bounces off it meets one plain colour (Cycles then skips
    the whole look: a close-up took 1.4 x today's time without this, most of it for bounces nobody can tell apart)."""
    plain = b.new("ShaderNodeBsdfDiffuse")
    b.put(plain.inputs["Color"], lit(b, colour))
    mix = b.new("ShaderNodeMixShader")
    b.put(mix.inputs["Fac"], b.new("ShaderNodeLightPath").outputs["Is Camera Ray"])
    t.link(plain.outputs[0], mix.inputs[1])
    t.link(shader, mix.inputs[2])
    return mix.outputs[0]


def _draw_ground(f: F.Floor):
    def draw(t, b):
        from .surroundings import _mix_color, _principled, _ripples_socket  # noqa: F401
        co = b.new("ShaderNodeTexCoord").outputs["Object"]
        p = b.sep(co)
        xy = b.comb(p["X"], p["Y"], 0.0)
        way = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_way").outputs["Fac"]
        slow = b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=LOOK).outputs["Vector"])
        coarse, cloud = slow["X"], slow["Y"]
        grain = b.flat(xy, 24.0, 2.0, 0.65)
        col = _mix_color(t, b.ramp(cloud, 0.36, 0.66), f.dark, f.base)
        height = 0.0                         # (every node under the bump is worked out three times: only what shows)
        # ripples: crests across the current, bent and broken up; none on the coarse ground
        bend = b.mul(slow["Z"], 7.0)
        rip = b.math("SINE", b.add(b.vec("DOT_PRODUCT", xy, (22.0, 5.0, 0.0)), b.mul(bend, 2.2)))
        faint = b.mul(b.ramp(cloud, 0.34, 0.56, 0.25, 1.0),
                      b.math("MULTIPLY_ADD", coarse, -0.85, 1.0))
        height = b.add(height, b.mul(b.mul(rip, faint), f.ripples / 2))
        if f.ripples > 0.005:
            col = _mix_color(t, b.mul(b.ramp(rip, -1.0, 0.1, 0.42, 0.0), faint), col, tuple(c * 0.55 for c in f.dark))
        col = _mix_color(t, b.ramp(grain, 0.35, 0.7, 0.0, 0.35), col, tuple(c * 1.35 for c in f.base))
        # gravel and shell grit: two sizes of round stones, each its own colour
        if f.gravel > 0.0:
            for scale, tall, a in ((9.0, 0.035, 1.0), (27.0, 0.0, 0.9)):
                v = b.new("ShaderNodeTexVoronoi", feature="F1", distance="EUCLIDEAN", voronoi_dimensions="2D")
                v.inputs["Scale"].default_value = scale
                b.put(v.inputs["Vector"], xy)
                rnd = b.sep(v.outputs["Color"])
                wide = b.math("MULTIPLY_ADD", b.mul(rnd["Z"], rnd["Z"]), 0.36, 0.16)          # few big ones
                dome = b.ramp(v.outputs["Distance"], 0.05, wide, 1.0, 0.0, True)
                here = b.mul(coarse, b.math("LESS_THAN", rnd["X"], 0.55 if scale < 20 else 0.8))
                tone = _mix_color(t, rnd["Y"], (0.050, 0.046, 0.040), (0.20, 0.170, 0.122))
                tone = _mix_color(t, b.math("GREATER_THAN", rnd["Y"], 0.95), tone, (0.55, 0.50, 0.42))     # shell
                col = _mix_color(t, b.mul(b.ramp(dome, 0.1, 0.35), b.mul(here, a)), col, tone)
                if tall and f.gravel > 0.1:
                    height = b.add(height, b.mul(b.mul(dome, here), tall))
        rough = 0.93
        if f.rock > 0.0:
            led = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="fr_ledge").outputs["Fac"]
            bare = b.mul(b.ramp(b.add(led, b.mul(b.math("SUBTRACT", cloud, 0.5), 0.5)), 0.30, 0.42),
                         b.math("SUBTRACT", 1.0, way))
            n = b.flat(xy, 1.7, 3.0, 0.68)
            # long joints in two directions, here and there (where a noise crosses its middle); dark steps at a ledge
            line = 0.0
            for sx, sy, here in ((0.10, 0.42, b.ramp(cloud, 0.46, 0.60)), (0.40, 0.09, b.ramp(cloud, 0.54, 0.40))):
                mid = b.math("ABSOLUTE", b.math("SUBTRACT", b.flat(b.vec("MULTIPLY", xy, (sx, sy, 0.0)), 1.0, 1.0), 0.5))
                line = b.math("MAXIMUM", line, b.mul(b.ramp(mid, 0.0, 0.009, 1.0, 0.0), here))
            r5 = b.math("FRACT", b.mul(led, 5.0))
            riser = b.mul(b.ramp(r5, 0.50, 0.66), b.ramp(r5, 0.92, 1.0, 1.0, 0.0))
            stone = _mix_color(t, b.ramp(n, 0.3, 0.7), (0.045, 0.047, 0.047), (0.150, 0.142, 0.122))
            stone = _mix_color(t, b.ramp(b.add(b.mul(n, 0.5), b.mul(cloud, 0.5)), 0.50, 0.60, 0.0, 0.75), stone, (0.080, 0.072, 0.030))
            stone = _mix_color(t, b.mul(riser, 0.55), stone, (0.030, 0.031, 0.031))
            stone = _mix_color(t, b.mul(line, 0.85), stone, (0.016, 0.016, 0.015))
            high = b.mul(n, 0.38)
            col = _mix_color(t, bare, col, stone)
            height = b.add(b.mul(height, b.math("SUBTRACT", 1.0, bare)), b.mul(high, bare))
        if f.pits > 0.0:                     # burrows: a dark mouth in a low mound, about one in two square metres
            v = b.new("ShaderNodeTexVoronoi", feature="F1", voronoi_dimensions="2D")
            v.inputs["Scale"].default_value = 1.15
            b.put(v.inputs["Vector"], xy)
            rnd = b.sep(v.outputs["Color"])
            on = b.math("LESS_THAN", rnd["X"], 0.45)
            d = b.math("DIVIDE", v.outputs["Distance"], b.math("MULTIPLY_ADD", rnd["Y"], 0.7, 0.6))
            hole = b.mul(b.ramp(d, 0.035, 0.065, 1.0, 0.0, True), on)
            mound = b.mul(b.ramp(d, 0.05, 0.30, 1.0, 0.0, True), on)
            col = _mix_color(t, b.mul(mound, 0.45), col, tuple(c * 1.5 for c in f.base))
            col = _mix_color(t, hole, col, (0.008, 0.008, 0.007))
            height = b.add(height, b.math("SUBTRACT", b.mul(mound, 0.05), b.mul(hole, 0.10)))
            height = b.add(height, b.mul(b.flat(xy, 3.0, 2.0, 0.6), 0.035))
        bump = b.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 1.0
        bump.inputs["Strength"].default_value = 1.0
        b.put(bump.inputs["Height"], height)
        shader = _principled(t, lit(b, col), rough, normal=bump.outputs["Normal"])
        mean = tuple((a + c) / 2 for a, c in zip(f.dark, f.base))
        return seen(t, b, shader, tuple(0.6 * v + 0.4 * 0.10 for v in mean) if f.rock else mean)
    return draw


STONE = ((0.105, 0.108, 0.110), (0.30, 0.285, 0.255), (0.165, 0.100, 0.052), (0.27, 0.105, 0.060), (0.185, 0.170, 0.135),
         (0.055, 0.058, 0.062), (0.38, 0.34, 0.27), (0.155, 0.135, 0.110))      # grey, light, brown, reddish … per stone
LOOKS = {   # two colours, grain per metre, bump m, roughness
    "rock": (STONE[0], STONE[4], 5.0, 0.10, 0.9),
    "shell": ((0.16, 0.15, 0.14), (0.62, 0.55, 0.45), 9.0, 0.01, 0.55),
    "kelp": ((0.075, 0.040, 0.008), (0.30, 0.19, 0.035), 7.0, 0.0, 0.8),
    "bush": ((0.050, 0.040, 0.010), (0.19, 0.125, 0.028), 9.0, 0.0, 0.85),
    "red": ((0.13, 0.010, 0.018), (0.42, 0.060, 0.070), 7.0, 0.0, 0.85),
    "turf": ((0.030, 0.085, 0.012), (0.13, 0.27, 0.045), 9.0, 0.0, 0.85),
    "iron": ((0.040, 0.020, 0.013), (0.24, 0.085, 0.026), 9.0, 0.020, 0.95),
    "rope": ((0.10, 0.092, 0.060), (0.27, 0.25, 0.18), 30.0, 0.006, 0.95),
    "rubber": ((0.012, 0.012, 0.012), (0.050, 0.048, 0.042), 12.0, 0.004, 0.8),
    "sand": (F.SAND[0], F.SAND[1], 14.0, 0.006, 0.95),
    "wood": ((0.045, 0.034, 0.022), (0.15, 0.115, 0.070), 14.0, 0.006, 0.9),
    "net": ((0.020, 0.075, 0.065), (0.055, 0.15, 0.12), 20.0, 0.0, 0.9)}


def _draw_thing(kind: str):
    dark, pale, grain, tall, rough = LOOKS[kind]

    def draw(t, b):
        from .surroundings import _mix_color, _principled
        at = b.new("ShaderNodeTexCoord").outputs["Object"]
        own = b.new("ShaderNodeObjectInfo").outputs["Random"]
        co = b.vec("ADD", at, b.comb(b.mul(own, 37.0), b.mul(own, 11.0), 0.0))
        n = b.noise(co, grain, {"rock": 3.0, "iron": 4.0}.get(kind, 2.0), 0.62)      # (under the bump: worked out 3 times)
        high = n
        normal = None
        if kind in ("rock", "iron"):
            face = b.sep(b.new("ShaderNodeNewGeometry").outputs["Normal"])
            big = b.noise(co, 2.2, 2.0, 0.6)
            grow = b.new("ShaderNodeAttribute", attribute_type="OBJECT", attribute_name=GROW).outputs["Fac"]

        def lot(k):                          # another random number of this one's own
            return b.math("FRACT", b.mul(own, k))
        if kind == "rock":
            stops = b.new("ShaderNodeValToRGB")
            r = stops.color_ramp
            r.interpolation = "CONSTANT"
            for i, c in enumerate(STONE):
                e = r.elements[i] if i < 2 else r.elements.new(i / len(STONE))
                e.position, e.color = i / len(STONE), (*c, 1.0)
            b.put(stops.inputs[0], lot(53.0))
            col = b.vec("SCALE", stops.outputs[0], scale=b.mul(b.ramp(n, 0.28, 0.72, 0.45, 1.5), b.math(
                "MULTIPLY_ADD", lot(19.0), 0.5, 0.75)))
            # growth on what faces up, on two stones of three: olive, green or pink crusts
            crust = _mix_color(t, b.math("GREATER_THAN", lot(31.0), 0.62), (0.060, 0.066, 0.020), (0.045, 0.085, 0.022))
            crust = _mix_color(t, b.math("GREATER_THAN", lot(31.0), 0.84), crust, (0.22, 0.095, 0.095))
            crust = _mix_color(t, grow, (0.20, 0.165, 0.115), crust)         # (too deep for weed: pale small animals)
            much = b.ramp(lot(7.0), 0.30, 0.75, 0.0, 0.85)
            where = b.ramp(b.add(big, b.mul(face["Z"], 0.16)), 0.56, 0.66)
            col = _mix_color(t, b.mul(much, where), col, crust)
            # sand: a dusting on flat tops, and drifted up against the lee side (the current runs to +x)
            lee = b.mul(b.ramp(face["X"], 0.05, 0.55), b.ramp(b.sep(at)["Z"], 0.03, 0.17, 1.0, 0.0))
            top = b.mul(b.ramp(face["Z"], 0.80, 0.97), b.ramp(n, 0.42, 0.62, 0.0, 0.55))
            col = _mix_color(t, b.math("MAXIMUM", top, b.mul(lee, b.ramp(n, 0.30, 0.52, 0.5, 1.0))), col, F.SAND[1])
            # its relief grows with its size (a boulder with a pebble's bumps looks like plastic), finer grain on top
            m = b.new("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="size").outputs["Fac"]
            fine = b.noise(b.vec("SCALE", co, scale=m), 13.0, 2.0, 0.65)
            high = b.add(b.mul(n, m), b.mul(fine, 0.22))
            col = b.vec("SCALE", col, scale=b.ramp(fine, 0.3, 0.7, 0.72, 1.22))
        elif kind == "iron":                 # rust in layers: dark scale, orange where it flaked off, pale crusts, growth
            flake = b.ramp(big, 0.46, 0.50)
            col = _mix_color(t, b.ramp(n, 0.32, 0.68), dark, (0.115, 0.042, 0.018))
            col = _mix_color(t, flake, col, _mix_color(t, b.ramp(n, 0.35, 0.65), (0.16, 0.050, 0.016), pale))
            spots = b.noise(co, 26.0, 0.0, 0.5, "ShaderNodeTexNoise")
            col = _mix_color(t, b.mul(b.ramp(spots, 0.68, 0.71), b.ramp(big, 0.50, 0.60)), col, (0.42, 0.38, 0.30))
            col = _mix_color(t, b.mul(b.ramp(b.add(big, b.mul(face["Z"], 0.12)), 0.60, 0.68), 0.8), col,
                             _mix_color(t, grow, (0.20, 0.165, 0.115), (0.050, 0.060, 0.022)))
            low = b.mul(b.ramp(face["Z"], 0.6, 0.95), b.ramp(n, 0.45, 0.6, 0.0, 0.6))
            col = _mix_color(t, low, col, F.SAND[1])
            high = b.add(b.mul(n, 0.7), b.mul(flake, 0.30))
        else:
            fac = b.clamp(b.add(b.mul(b.ramp(n, 0.3, 0.7), 0.5), b.mul(own, 0.5)))
            col = _mix_color(t, fac, dark, pale)
        if tall:
            bump = b.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = tall
            b.put(bump.inputs["Height"], high)
            normal = bump.outputs["Normal"]
        if kind == "rock" or kind in F.PLANTS:         # no shine under water, and less work per ray
            matt = b.new("ShaderNodeBsdfDiffuse")
            b.put(matt.inputs["Color"], lit(b, col))
            if normal is not None:
                b.put(matt.inputs["Normal"], normal)
            shader = matt.outputs[0]
        else:
            shader = _principled(t, lit(b, col), rough, normal=normal)
        if kind in F.PLANTS:                 # thin leaves: the light comes through
            thin = b.new("ShaderNodeBsdfTranslucent")
            b.put(thin.inputs["Color"], lit(b, col))
            mix = b.new("ShaderNodeMixShader")
            mix.inputs["Fac"].default_value = 0.45
            t.link(shader, mix.inputs[1])
            t.link(thin.outputs[0], mix.inputs[2])
            shader = mix.outputs[0]
        return seen(t, b, shader, tuple((a + c) / 2 for a, c in zip(dark, pale)))
    return draw


def ground_material(kind: str, cut: bool = False):
    return _material(F.FLOORS[kind].title.lower(), "seabed", _draw_ground(F.FLOORS[kind]), cut)


def thing_material(kind: str, cut: bool = False):
    return _material(f"thing {kind}", "stones", _draw_thing(kind), cut)


# ---- the shapes ---------------------------------------------------------------------------------------------------------


def _mesh(name: str, buf, cut: bool):
    me = bpy.data.meshes.new(name)
    me.from_pydata(buf.verts().tolist(), [], buf.f)
    kinds = sorted(set(buf.m))
    for k in kinds:
        me.materials.append(thing_material(k, cut))
    me.polygons.foreach_set("material_index", np.array([kinds.index(m) for m in buf.m], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    if not set(kinds) & set(F.PLANTS):
        me.set_sharp_from_angle(angle=math.radians(38))
    me["fr_floor_kinds"] = ",".join(kinds)
    me.update()
    return me


def _feet_mesh(name: str, points):
    """Points only: where plants stand on one shape, each with its number (``foot``)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(points, float).tolist(), [], [])
    me.attributes.new("foot", "FLOAT", "POINT").data.foreach_set("value", np.arange(len(points), dtype=np.float32))
    me["fr_floor_kinds"] = ""
    return me


def _shapes(s, box, cut: bool) -> dict:
    """The shapes' collections by name, made once per version; their light, box and materials set for this build."""
    from . import surroundings as sur
    top = bpy.data.collections.get(SHAPES)
    # (``surroundings.clear`` takes the shapes' objects with the rest of the surroundings: then they are made again)
    if top is None or top.get("fr_floor_v") != VERSION or not all(len(c.objects) for c in top.children):
        drop_shapes()
        top = bpy.data.collections.new(SHAPES)
        top["fr_floor_v"] = VERSION
        top.use_fake_user = True             # (in no scene: a save would drop it, and a second set was made after opening)
        sets = F.shapes()
        sets["view rock"] = [F.stone(i, "VIEW") for i in range(F.VARIANTS["rock"])]
        sets["feet"] = [F.feet(i) for i in range(F.VARIANTS["rock"])]
        sets["left feet"] = F.left_feet(sets["left"])
        for group, bufs in sets.items():
            col = bpy.data.collections.new(f"{SHAPES} {group}")
            top.children.link(col)
            for i, buf in enumerate(bufs):
                name = f"FR floor {group} {i:02d}"
                ob = bpy.data.objects.new(name, _feet_mesh(name, buf) if group.endswith("feet") else _mesh(name, buf, cut))
                ob[sur.TAG] = "floor_shape"
                col.objects.link(ob)
    out = {}
    for col in top.children:
        out[col.name[len(SHAPES) + 1:]] = col
        for ob in col.objects:
            set_light(ob, s, box)
            sur._set_cut_attrs(ob, box if cut else None)
            for i, k in enumerate(filter(None, ob.data["fr_floor_kinds"].split(","))):
                mat = thing_material(k, cut)
                if ob.data.materials[i] != mat:
                    ob.data.materials[i] = mat
    return out


def drop_shapes() -> None:
    """The shapes' collections go (no detailed floor any more, or an older version's)."""
    cols = [c for c in bpy.data.collections if c.library is None and c.name.startswith(SHAPES)]
    if not cols:
        return
    objs = [ob for c in cols for ob in c.objects]
    meshes = {ob.data for ob in objs if ob.data is not None}
    bpy.data.batch_remove(objs)
    bpy.data.batch_remove([m for m in meshes if m.users == 0])
    bpy.data.batch_remove(cols)


# ---- the clear ways -----------------------------------------------------------------------------------------------------


def _slide(scene):
    """The direction the seabed slides along (a cable's lay), None while it stands still."""
    from . import paths_sea
    ob = paths_sea.bed(scene)
    ad = ob.animation_data if ob is not None else None
    if ad is None or not (ad.action is not None or len(ad.drivers)):
        return None
    it = next((c for c in paths_sea.sea_cables(scene) if c.enabled), None)
    return tuple(it.sea_dir) if it is not None else None


def _cable_ways(scene, length: float, bed_z: float) -> list:
    """A way per cable that lies on the bed: along its lay, as wide as it strays from it in any built moment."""
    from . import paths, paths_sea, vessel_motion
    out = []
    for it in paths_sea.sea_cables(scene):
        if not it.enabled:
            continue
        try:
            got = paths_sea.tdp_world(scene, it, cad=True)
            if got is None:
                continue
            at = np.array(got[1], float)
            u = np.array(it.sea_dir, float)[:2]
            u /= max(float(np.hypot(*u)), 1e-9)
            side = 0.0
            arr = paths._arrays(scene, it)
            if vessel_motion.effective(scene):      # (the vessel rolls: the touch-down goes from side to side)
                arr = None
                roll = math.radians(float(vessel_motion.peaks(scene).get("roll", 0.0)))
                side = min((float(got[0][2]) - bed_z - float(scene.fresing.sea_depth) + 5.0) * math.sin(roll), 3.0)
            if arr is not None:                      # the cable on the bed in up to 60 of the built moments
                m = np.array(paths._cad(it.part, {}), float)
                pts = np.asarray(arr[0][::len(arr[0]) // 60 + 1], float).reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
                low = pts[pts[:, 2] < bed_z + 0.5 * float(it.diameter) + 0.1]
                if len(low):
                    side = float(np.abs((low[:, :2] - at[:2]) @ np.array((-u[1], u[0]))).max())
            out.append(F.cable_way(at, u, float(it.diameter), length, side))
        except Exception as exc:              # never stop the surroundings over this
            print("Fresing Render: the ocean floor could not read a cable's way:", exc)
    return out


def _part_ways(scene, bed_z: float, centre, reach: float, slide, length: float) -> list:
    """A way per part of the model that touches the bed inside the window."""
    from . import paths_sea, vessel_motion
    skip = {it.part for it in paths_sea.sea_cables(scene) if it.part is not None}
    skip |= {p.part for it in paths_sea.sea_cables(scene) for r in it.riders for p in r.parts if p.part is not None}
    out, cache = [], {}
    with vessel_motion.at_rest(scene):
        for ob in build.iter_parts(scene):
            if ob in skip or ob.get(build.PROP_EXCLUDED) or ob.hide_render or ob.type != "MESH" or ob.data is None:
                continue
            mw = np.array(ob.matrix_world)
            bb = np.array([list(c) + [1.0] for c in ob.bound_box]) @ mw.T
            lo, hi = bb[:, :3].min(0), bb[:, :3].max(0)
            if lo[2] > bed_z + 0.3 or hi[2] < bed_z - 0.3:
                continue
            if np.any(lo[:2] > centre + reach) or np.any(hi[:2] < centre - reach):
                continue
            got = cache.get(ob.data.name)
            if got is None:
                me = ob.data
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                ed = np.empty(len(me.edges) * 2, np.int32)
                me.edges.foreach_get("vertices", ed)
                got = cache[me.name] = (co.reshape(-1, 3).astype(float), ed.reshape(-1, 2))
            w = got[0] @ mw[:3, :3].T + mw[:3, 3]
            pts = [w[np.abs(w[:, 2] - bed_z) < 0.35][:, :2]]
            a, c = w[got[1][:, 0]], w[got[1][:, 1]]
            cross = (a[:, 2] - bed_z) * (c[:, 2] - bed_z) < 0.0
            if np.any(cross):
                a, c = a[cross], c[cross]
                t = ((bed_z - a[:, 2]) / (c[:, 2] - a[:, 2]))[:, None]
                pts.append((a + (c - a) * t)[:, :2])
            pts = np.concatenate(pts)
            if len(pts):
                out.append(F.part_way(F.hull(pts), bed_z - float(lo[2]), slide, length))
    return out


def _ways_mesh(me, ways, centre) -> None:
    """The ways' faces round ``centre`` (and one far away: a search always finds something)."""
    outlines = [np.array(w.points, float) - centre for w in ways]
    outlines.append(np.array([(FAR, FAR), (FAR + 1.0, FAR), (FAR, FAR + 1.0)]))
    pts, faces, n = [], [], 0
    for o in outlines:
        pts.append(np.column_stack([o, np.zeros(len(o))]))
        faces.append(tuple(range(n, n + len(o))))
        n += len(o)
    me.clear_geometry()
    me.from_pydata(np.concatenate(pts).tolist(), [], faces)
    for name, vals in (("scour", [w.scour for w in ways] + [0.0]), ("reach", [w.reach for w in ways] + [0.01])):
        me.attributes.new(name, "FLOAT", "FACE").data.foreach_set("value", np.array(vals, np.float32))
    me.update()


def refresh_ways(scene) -> bool:
    """The clear ways read again (a cable placed or built since the sea was made); True when they changed."""
    ob = next((o for o in _objects() if o.name == WAYS), None)
    if ob is None or "fr_floor_parts" not in ob:
        return False
    parts = [F.Way(tuple(map(tuple, p)), s, r) for p, s, r in json.loads(ob["fr_floor_parts"])]
    centre = np.array(ob["fr_floor_centre"], float)[:2]
    ways = _cable_ways(scene, float(ob["fr_floor_length"]), float(ob["fr_floor_centre"][2])) + parts
    sig = json.dumps([[np.round(w.points, 3).tolist(), round(w.scour, 3), round(w.reach, 3)] for w in ways])
    if ob.get("fr_floor_sig") == sig:
        return False
    _ways_mesh(ob.data, ways, centre)
    ob["fr_floor_sig"] = sig
    return True


def _objects() -> list:
    from .surroundings import COLLECTION
    col = bpy.data.collections.get(COLLECTION)
    return list(col.objects) if col is not None else []


# ---- made for the surroundings ------------------------------------------------------------------------------------------


def _set_inputs(mod, values: dict) -> None:
    ids = {i.name: i.identifier for i in mod.node_group.interface.items_tree
           if getattr(i, "item_type", "") == "SOCKET" and i.in_out == "INPUT"}
    for k, v in values.items():
        getattr(mod.properties.inputs, ids[k]).value = v


def _modifier(ob, name, group, values):
    mod = ob.modifiers.new(name, "NODES")
    mod.node_group = group
    _set_inputs(mod, values)
    return mod


def plain_mesh(name: str, extent: float):
    """The plain square as a ring; its inner corners are put on the window's by the modifier."""
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    pts = [(x * extent, y * extent, 0.0) for x, y in corners] + [(x * 50.0, y * 50.0, 0.0) for x, y in corners]
    me = bpy.data.meshes.new(name)
    me.from_pydata(pts, [], [(j, (j + 1) % 4, 4 + (j + 1) % 4, 4 + j) for j in range(4)])
    vals = [(x, y, 0.0) for x, y in corners] + [(x, y, 1.0) for x, y in corners]
    me.attributes.new(PLAIN, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array(vals, np.float32).ravel())
    return me


def make(s, col, root, level: float, box, ground: bool) -> dict:
    """The detailed floor's objects: {"bed", "stones", "values"} – without a cut-away (``box`` None) only the plain
    square in the floor's look: nobody sees it from above the water."""
    from . import surroundings as sur
    scene = s.id_data
    f = F.FLOORS[s.sea_floor_kind]
    much = float(s.sea_floor_much)
    z = level - float(s.sea_depth)
    mat = ground_material(f.key, ground)
    if box is None:
        me = sur._seabed_mesh("FR Sea: seabed", None, (0.0, 0.0), False)
        me.materials.append(mat)
        bed = sur._new_object("FR Sea: seabed", me, "seabed", col, root)
        bed.location.z = z
        set_light(bed, s, None)
        sur.follow_seabed_motion(bed)
        return {"bed": bed}
    x, y, sx, sy = F.window(box, float(s.sea_clarity))
    at = np.array(root.location, float)
    bed_z = float(at[2] + z)
    length = 0.6 * (sx + sy)
    slide = _slide(scene)
    centre = np.array((x, y))
    parts = F.merged(_part_ways(scene, bed_z, centre, max(sx, sy) / 2, slide, length))
    ways = sur._new_object(WAYS, bpy.data.meshes.new(WAYS), "floor_ways", col, root)
    ways.location = (x - at[0], y - at[1], z)
    ways.hide_render = True
    ways.display_type = "WIRE"
    ways["fr_floor_parts"] = json.dumps([[np.round(w.points, 4).tolist(), w.scour, w.reach] for w in parts])
    ways["fr_floor_centre"] = (x, y, bed_z)
    ways["fr_floor_length"] = length
    refresh_ways(scene)
    ways.hide_viewport = True
    me = plain_mesh("FR Sea: seabed", sur.sea_core.SEABED_EXTENT)
    me.materials.append(mat)
    bed = sur._new_object("FR Sea: seabed", me, "seabed", col, root)
    things = sur._new_object("FR Sea: stones", bpy.data.meshes.new("FR Sea: stones"), "stones", col, root)
    for ob in (bed, things):
        ob.location.z = z
        set_light(ob, s, box)
        sur.follow_seabed_motion(ob)
    values = {"Ways": ways, "Size X": sx, "Size Y": sy, "Waves": f.waves, "Mega": f.mega, "Hollows": f.hollows,
              "Ledges": f.ledges, "Gravel": f.gravel, "Boulders": F.share("boulders", f, much),
              "Boulder Min": f.boulder_size[0], "Boulder Max": f.boulder_size[1]}
    _modifier(bed, MOD, _ground_group(), {**values, "Step": F.step(sx, sy), "View step": F.step(sx, sy, True),
                                          "Material": mat})
    sh = _shapes(s, box, ground)
    _modifier(things, MOD, _things_group(), {
        **values, "Pebbles": F.share("pebbles", f, much), "Shells": F.share("shells", f, much),
        "Stones": F.share("stones", f, much), "Left": bool(s.sea_floor_left),
        "Rocks": sh["rock"], "View rocks": sh["view rock"], "Shell shapes": sh["shell"], "Left shapes": sh["left"],
        "Feet": sh["feet"], "Left feet": sh["left feet"], **{p + " shapes": sh[p] for p in F.PLANTS},
        **{p: F.plant_share(p, float(s.sea_depth), much) for p in F.PLANTS}})
    return {"bed": bed, "stones": things, "values": values}


def rim(ob, made: dict, z: float, over: float) -> None:
    """``ob``'s points at height ``z`` (its own) follow the floor's height, ``over`` m above it (after the waves' modifier: the water's lower edge stays)."""
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    at = co.reshape(-1, 3)
    at[:, 2] = np.abs(at[:, 2] - z) < 0.01
    me.attributes.new("fr_rim", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", at.ravel())
    _modifier(ob, RIM, _rim_group(), {**made["values"], "Bed": made["bed"], "Over": over})
