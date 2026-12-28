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
- the shapes are in "FR floor shapes", a collection no scene shows; a save leaves their points out (``save_pre``).

Everything is derived: made again from the six settings (``sea_floor*``) at every build of the sea.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import ocean_floor as F
from . import build, live_made

VERSION = 4                                 # of the node groups and materials: raise it when one changes
SHAPES = "FR floor shapes"
WAYS = "FR Sea: floor ways"
MOD = "FR ocean floor"
RIM = "FR floor rim"                        # on the soil section and the water ring: their edges follow the floor
LIGHT = "fr_bed_light"                      # object property (RGB): core.ocean_floor.bed_light
BOX = "fr_bed_box_"                         # + o, u, s: object properties, the cut-away's walls (``set_light``)
BEHIND = (0.10, 0.70, 0.90)                 # the share of the bed's light behind them
GROW = "fr_bed_grow"                        # object property: 0 … 1, how much green and olive growth the light allows
PLACE = "fr_place"                          # point attributes of the ground: (smooth sand, shell bank, dark patch),
MORE = "fr_more"                            # (clay, drifts, how rippled)
LOOK = "fr_look"                            # point attribute of the ground: (coarse patches, clouds, the ripples' bend)
PLAIN = "fr_floor_ring"                     # point attribute of the plain square: (x ±1, y ±1, 1 = inner corner)
SINK = 0.08                                 # m: the window's edge ends this far under the plain square
OFF = 0.8                                   # m: the plain square reaches this far in under the window's edge
FAR = 6000.0
RIM_STEP = 0.25                             # m between the points of the soil section's and the water's edges on it


def wanted(s) -> bool:
    return bool(getattr(s, "sea_floor", False))


def key_of(s) -> list:
    return [s.sea_floor_kind, round(float(s.sea_floor_much), 3), int(bool(s.sea_floor_left)),
            int(s.sea_floor_shuffle)]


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
          "b": "NodeSocketBool", "im": "NodeSocketImage", "ob": "NodeSocketObject", "col": "NodeSocketCollection", "mat": "NodeSocketMaterial"}


def _tree(name: str, ins, outs):
    """(node group, its B, the group's inputs, its output node), or (group, None, None, None) when it is there."""
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_floor_v") == VERSION:
        return ng, None, None, None
    if ng is None:
        ng = live_made.made("node_groups", bpy.data.node_groups.new(name, "GeometryNodeTree"))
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
    n = b.flat(xy, 0.13, 3.0, 0.55)
    mid = b.math("MULTIPLY_ADD", gravel, -0.42, 0.71)
    return b.ramp(n, b.math("SUBTRACT", mid, 0.05), b.add(mid, 0.05), smooth=True)


def _ledge(b, xy):
    """The rock's own height 0 … 1 (terraces); under ~0.35 sand lies on it."""
    n = b.flat(xy, 0.10, 5.0, 0.52)
    return b.ramp(n, 0.30, 0.70)


_PLACE_INS = ("Gravel", "Bare", "Banks", "Muck", "Clay", "Shuffle")


def _moved(b, xy, shuffle):
    """The place on the bed the slow patterns are read at: another corner of them per "Shuffle"."""
    return b.vec("ADD", xy, b.vec("SCALE", (173.3, 91.7, 0.0), scale=shuffle))


def _place_group():
    """Where which piece of ground is (0 … 1 each): slow noises, their outlines bent; "Bare", "Banks", "Muck" and "Clay" are the
    noise's level the place starts at (``core.ocean_floor.level``)."""
    ng, b, G, out = _tree("FR floor place", (("v", "Position"), *(("f", n) for n in _PLACE_INS)),
                          tuple(("f", n) for n in ("Bare", "Banks", "Muck", "Clay", "Coarse", "Drift", "Field", "Site", "Trough",
                                                   "Rippled")))
    if b is None:
        return ng
    p = b.sep(G["Position"])
    xy = b.comb(p["X"], p["Y"], 0.0)
    at = _moved(b, xy, G["Shuffle"])
    n = b.flat(at, 0.16, 1.0)
    bent = b.vec("ADD", at, b.vec("SCALE", b.vec("SUBTRACT", n.node.outputs["Color"], (0.5, 0.5, 0.5)), scale=7.0))

    def patch(offset, scale, level, soft=0.022, stretch=(1.0, 1.0, 0.0)):
        v = b.flat(b.vec("ADD", b.vec("MULTIPLY", bent, stretch), offset), scale, 4.0, 0.50)
        return b.ramp(v, b.math("SUBTRACT", level, soft), b.add(level, soft), smooth=True)
    clay = patch((311.0, 47.0, 0.0), 0.12, G["Clay"], stretch=(0.45, 1.5, 0.0))
    bare = b.mul(patch((37.0, 211.0, 0.0), 0.13, G["Bare"], stretch=(0.55, 1.35, 0.0)), b.math("SUBTRACT", 1.0, clay))
    left = b.math("SUBTRACT", b.math("SUBTRACT", 1.0, clay), bare)
    banks = b.mul(patch((97.0, 5.0, 0.0), 0.17, G["Banks"], 0.045), left)
    muck = b.mul(patch((5.0, 157.0, 0.0), 0.14, G["Muck"]), b.math("SUBTRACT", left, banks))
    coarse = b.mul(_coarse(b, at, G["Gravel"]), left)
    drift = b.flat(b.vec("ADD", at, (71.0, 19.0, 0.0)), 0.62, 1.0)
    field = b.flat(b.vec("ADD", bent, (211.0, 93.0, 0.0)), 0.12, 1.0)
    site = b.ramp(b.flat(b.vec("ADD", at, (3.0, 301.0, 0.0)), 0.15, 1.0), 0.36, 0.64)
    # (the ripples' own crests, as the look draws them: things gather between them)
    crest = b.math("SINE", b.add(b.vec("DOT_PRODUCT", xy, (22.0, 5.0, 0.0)), b.mul(b.flat(at, 0.35, 1.0), 15.4)))
    fades = b.ramp(b.flat(b.vec("ADD", at, (19.0, 401.0, 0.0)), 0.11, 1.0), 0.42, 0.56, 0.0, 1.0, True)
    rippled = b.mul(fades, b.mul(b.math("SUBTRACT", 1.0, b.math("MAXIMUM", bare, clay)), b.math("MULTIPLY_ADD", b.math(
        "MAXIMUM", coarse, b.math("MAXIMUM", banks, muck)), -0.85, 1.0)))
    for name, v in (("Bare", bare), ("Banks", banks), ("Muck", muck), ("Clay", clay), ("Coarse", coarse), ("Drift", drift),
                    ("Field", field), ("Site", site), ("Trough", b.mul(crest, rippled)), ("Rippled", rippled)):
        b.put(out.inputs[name], v)
    return ng


# ---- the points of one kind ------------------------------------------------------------------------------------------


def _points_group():
    """One point per cell of a rectangle, counted in the seabed's coordinates: kept by its share, off the ways. Attributes
    ``size`` (m), ``r1`` / ``r2`` (0 … 1)."""
    ng, b, G, out = _tree("FR floor points", (
        ("geo", "Ways"), ("v", "Centre"), ("f", "Size X"), ("f", "Size Y"), ("f", "Cell"), ("i", "Seed"), ("f", "Share"),
        ("f", "Gravel"), ("f", "Size Min"), ("f", "Size Max"), ("f", "Reach"), ("b", "On"), ("f", "Loose"),
        *(("f", n) for n in _PLACE_INS[1:]), ("geo", "Around"), *(("f", "In " + k) for k in F.HABIT["stones"])), (("geo", "Points"),))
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
    ident = hashed(whole(i), hashed(whole(j), b.add(G["Seed"], b.mul(G["Shuffle"], 101.0))))

    def rand(seed):
        n = b.new("FunctionNodeRandomValue", data_type="FLOAT")
        b.put(n.inputs["ID"], ident)
        n.inputs["Seed"].default_value = seed
        return n.outputs["Value"]

    def loose(v):                            # somewhere in its cell; "Loose": over its edge too (no grid to be seen)
        return b.add(b.mul(v, b.math("MULTIPLY_ADD", G["Loose"], 1.0, 0.86)), b.math("MULTIPLY_ADD", G["Loose"], -0.5, 0.07))
    x = b.mul(b.add(i, loose(rand(1))), cell)
    y = b.mul(b.add(j, loose(rand(2))), cell)
    pts = b.new("GeometryNodePoints")
    b.put(pts.inputs["Count"], b.switch(G["On"], 0, whole(b.mul(nx, ny)), "INT"))
    b.put(pts.inputs["Position"], b.comb(x, y, 0.0))
    geo = pts.outputs[0]
    # (the numbers are kept before any point goes: they come from the cell, by the point's index)
    ratio = b.math("DIVIDE", G["Size Max"], G["Size Min"])
    geo = b.store(geo, "size", b.mul(G["Size Min"], b.math("POWER", ratio, b.math("POWER", rand(3), 2.6))))      # (many small, few big)
    geo = b.store(geo, "r1", rand(4))
    geo = b.store(geo, "r2", rand(5))
    geo = b.store(geo, "cell", b.add(b.mul(i, 3.0), b.mul(j, 5.0)))      # (picks a shape no neighbouring cell has)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    p = b.sep(pos)
    pl = b.call(_place_group(), Position=pos, **{n: G[n] for n in _PLACE_INS})
    odds = 1.0
    for name, mask in (("muck", "Muck"), ("banks", "Banks"), ("bare", "Bare"), ("clay", "Clay")):
        odds = b.add(b.mul(odds, b.math("SUBTRACT", 1.0, pl[mask])), b.mul(G["In " + name], pl[mask]))
    for name, factor in (("coarse", b.math("MULTIPLY_ADD", pl["Coarse"], 1.9, 0.04)),
                         ("drift", b.ramp(pl["Drift"], 0.43, 0.58, 0.03, 4.4, True)),
                         ("field", b.ramp(pl["Field"], 0.49, 0.57, 0.05, 5.5, True)),
                         ("trough", b.ramp(pl["Trough"], -0.7, 0.4, 2.0, 0.2))):
        odds = b.mul(odds, b.math("MAXIMUM", b.math("MULTIPLY_ADD", G["In " + name], b.math("SUBTRACT", factor, 1.0), 1.0), 0.0))
    odds = b.mul(odds, G["Share"])
    # in the lee of a boulder (the current runs to +x): its broken pieces, shells, wrack
    size_b, dx, dy = _to_boulder(b, G["Around"], pos)
    lee = b.math("EXPONENT", b.mul(b.add(b.math("POWER", b.math("DIVIDE", b.math("SUBTRACT", dx, 0.65), 0.70), 2.0),
                                         b.math("POWER", b.math("DIVIDE", dy, 0.60), 2.0)), -1.0))
    lee = b.mul(b.mul(lee, b.math("GREATER_THAN", size_b, 0.35)), b.math("MINIMUM", b.mul(G["Share"], 5.0), 1.0))
    odds = b.math("MAXIMUM", odds, b.mul(lee, G["In lee"]))
    geo = b.store(geo, "site", pl["Site"])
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

def _to_boulder(b, boulders, xy):
    """(size, dx, dy) of the nearest boulder: how far ``xy`` is from it, in its own size."""
    near = b.new("GeometryNodeSampleNearest", domain="POINT")
    b.put(near.inputs["Geometry"], boulders)
    b.put(near.inputs["Sample Position"], xy)

    def its(value, kind):
        n = b.new("GeometryNodeSampleIndex", data_type=kind, domain="POINT")
        b.put(n.inputs["Geometry"], boulders)
        b.put(n.inputs["Value"], value)
        b.put(n.inputs["Index"], near.outputs[0])
        return n.outputs[0]
    size = its(b.attr("size"), "FLOAT")
    d = b.sep(b.vec("SUBTRACT", xy, its(b.new("GeometryNodeInputPosition").outputs[0], "FLOAT_VECTOR")))
    s = b.math("MAXIMUM", size, 0.05)
    return size, b.math("DIVIDE", d["X"], s), b.math("DIVIDE", d["Y"], s)


_FLOOR_INS = (("ob", "Ways"), ("f", "Size X"), ("f", "Size Y"), ("f", "Waves"), ("f", "Mega"), ("f", "Hollows"),
              ("f", "Ledges"), ("f", "Gravel"), ("f", "Boulders"), ("f", "Boulder Min"), ("f", "Boulder Max"),
              *(("f", n) for n in _PLACE_INS[1:]))


def _habit(kind: str) -> dict:
    return {"In_" + k: float(v) for k, v in F.HABIT[kind].items()}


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
                 Size_Min=G["Boulder Min"], Size_Max=G["Boulder Max"], Reach=0.75, On=True, Loose=0.0,
                 **{n: G[n] for n in _PLACE_INS[1:]}, **_habit("boulders"))[0]
    b.put(out.inputs[0], move.outputs[0])
    b.put(out.inputs[1], centre)
    b.put(out.inputs[2], pts)
    return ng


def _height_group():
    ng, b, G, out = _tree("FR floor height", (
        ("v", "Position"), ("geo", "Ways"), ("v", "Centre"), ("geo", "Boulders"), *_FLOOR_INS[1:7], ("f", "Shuffle")),
        (("f", "Height"), ("f", "Way")))
    if b is None:
        return ng
    p = b.sep(G["Position"])
    xy = b.comb(p["X"], p["Y"], 0.0)
    at = _moved(b, xy, G["Shuffle"])         # (the noises)

    def swing(v, amp):                       # noise 0 … 1 round 0.5 -> about ± amp / 2
        return b.mul(b.math("SUBTRACT", v, 0.5), b.mul(amp, 2.0))
    h = swing(b.noise(at, 0.055, 2.0, 0.45), G["Waves"])
    bend = b.mul(b.noise(at, 0.07, 1.0), 9.0)
    wave = b.math("SINE", b.add(b.vec("DOT_PRODUCT", at, (1.02, 0.31, 0.0)), bend))
    patchy = b.ramp(b.noise(b.vec("ADD", at, (71.0, 13.0, 0.0)), 0.045, 1.0), 0.38, 0.6, smooth=True)
    h = b.add(h, b.mul(b.mul(wave, 0.5), b.mul(patchy, G["Mega"])))
    pit = b.ramp(b.noise(b.vec("ADD", at, (17.0, 53.0, 0.0)), 0.42, 1.0), 0.58, 0.76, smooth=True)
    h = b.math("SUBTRACT", h, b.mul(pit, G["Hollows"]))
    r = b.mul(_ledge(b, at), 5.0)            # five terraces, their edges a little rounded
    low = b.math("FLOOR", r)
    step = b.add(low, b.ramp(b.math("SUBTRACT", r, low), 0.30, 1.0, smooth=True))
    rough = b.mul(b.math("SUBTRACT", b.noise(at, 0.9, 3.0, 0.6), 0.5), 0.35)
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
    size, dx, dy = _to_boulder(b, G["Boulders"], xy)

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


_HEIGHT = ("Size X", "Size Y", "Waves", "Mega", "Hollows", "Ledges", "Shuffle")


def _own_place(b):
    own = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(own.inputs["Object"], b.new("GeometryNodeSelfObject").outputs[0])
    return own.outputs["Location"]


def _look_layers(b, flat, G) -> tuple:
    """The slow patterns of the look at ``flat``, once per point (in the material they cost a close-up 0.4 x more render time)."""
    at = _moved(b, flat, G["Shuffle"])
    pl = b.call(_place_group(), Position=flat, **{n: G[n] for n in _PLACE_INS})
    return ((LOOK, "FLOAT_VECTOR", b.comb(pl["Coarse"], b.flat(at, 0.31, 3.0, 0.6), b.flat(at, 0.35, 1.0))),
            (PLACE, "FLOAT_VECTOR", b.comb(pl["Bare"], pl["Banks"], pl["Muck"])),
            (MORE, "FLOAT_VECTOR", b.comb(pl["Clay"], pl["Drift"], pl["Rippled"])), ("fr_ledge", "FLOAT", _ledge(b, at)))


def _kept(b, geo, layers) -> tuple:
    """(the geometry with the layers stored on it, the node that worked them out – all at once: each "store" by itself would
    work the noises out again, at every frame that plays). "height" is only worked out."""
    cap = b.new("GeometryNodeCaptureAttribute")
    cap.capture_items.clear()
    for name, kind, _v in layers:
        cap.capture_items.new("VECTOR" if kind == "FLOAT_VECTOR" else "FLOAT", name)
    b.put(cap.inputs["Geometry"], geo)
    geo = cap.outputs["Geometry"]
    for name, kind, v in layers:
        b.put(cap.inputs[name], v)
        geo = b.store(geo, name, cap.outputs[name], kind) if name != "height" else geo
    return geo, cap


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
    geo = move.outputs[0]
    layers = (*_look_layers(b, b.comb(b.sep(pos)["X"], b.sep(pos)["Y"], 0.0), G), ("fr_way", "FLOAT", way), ("height", "FLOAT", h))
    geo, cap = _kept(b, geo, layers)
    lift = b.new("GeometryNodeSetPosition")
    b.put(lift.inputs["Geometry"], geo)
    b.put(lift.inputs["Offset"], b.comb(0.0, 0.0, cap.outputs["height"]))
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


def _lain(b, points, h, sunk, flat, bury) -> tuple:
    """The points on the ground at height ``h``, sunk in; how they are turned (``flat``: how far they lean, rad)."""
    # (the hollow before a boulder is worked out at its middle too: the boulder sits in it)
    deep = b.math("SUBTRACT", 0.28 - sunk, b.mul(b.math("POWER", b.math("FRACT", b.mul(b.attr("r1"), 13.7)), 2.0), bury))
    up = b.new("GeometryNodeSetPosition")
    b.put(up.inputs["Geometry"], points)
    b.put(up.inputs["Offset"], b.comb(0.0, 0.0, b.math("MULTIPLY_ADD", b.attr("size"), deep, h)))
    turn = b.comb(b.mul(b.math("SUBTRACT", b.attr("r2"), 0.5), 2.0 * flat),
                  b.mul(b.math("SUBTRACT", b.math("FRACT", b.mul(b.attr("r2"), 7.31)), 0.5), 2.0 * flat),
                  b.mul(b.attr("r1"), 6.2832))
    return up.outputs[0], turn


def _shapes_in(b, collection):
    n = b.new("GeometryNodeCollectionInfo", transform_space="ORIGINAL")
    b.put(n.inputs["Collection"], collection)
    n.inputs["Separate Children"].default_value = True
    n.inputs["Reset Children"].default_value = True
    return n.outputs[0]


def _put_on(b, points, turn, what, count, scale, pick="r1", select=None):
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


def _odd(b):
    """A stone's own width and height: the shapes go further."""
    return b.comb(1.0, b.math("MULTIPLY_ADD", b.math("FRACT", b.mul(b.attr("r2"), 17.3)), 0.40, 0.72),
                  b.math("MULTIPLY_ADD", b.math("FRACT", b.mul(b.attr("r1"), 29.1)), 0.65, 0.65))


def _things_group():
    """The stones object's modifier: everything that lies on the ground, as instances of the shapes."""
    ng, b, G, out = _tree("FR floor things", (
        ("geo", "Geometry"), *_FLOOR_INS, ("f", "Pebbles"), ("f", "Shells"), ("f", "Stones"), ("f", "Litter"), ("f", "Casts"), ("f", "Rooted"),
        *(("f", p) for p in F.PLANTS),
        ("b", "Left"), ("col", "Rocks"), ("col", "View rocks"), ("col", "Pebble shapes"), ("col", "Shell shapes"),
        ("col", "Litter shapes"), ("col", "Cast shapes"), ("col", "Left shapes"), ("col", "Feet"), ("col", "Left feet"), *(("col", p + " shapes") for p in F.PLANTS)), (("geo", "Geometry"),))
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

    def placed(points, sunk, flat, bury=0.0):
        """The points at their height, sunk in; ``flat``: how far they lean (rad)."""
        h = b.call(_height_group(), Position=pos, Ways=ways, Centre=centre, Boulders=boulders, **_passed(G, _HEIGHT))[0]
        return _lain(b, points, h, sunk, flat, bury)

    def shapes(collection):
        return _shapes_in(b, collection)

    def put(*a, **k):
        return _put_on(b, *a, **k)
    size = b.attr("size")
    # small in the last metres of the window (behind the water): nothing starts or ends with a jump
    c = b.sep(b.vec("ABSOLUTE", b.vec("SUBTRACT", pos, centre)))
    edge = b.math("MINIMUM", b.math("SUBTRACT", b.mul(G["Size X"], 0.5), c["X"]),
                  b.math("SUBTRACT", b.mul(G["Size Y"], 0.5), c["Y"]))
    full = b.mul(size, b.ramp(edge, 1.0, 6.0, smooth=True))
    whole = full
    # (the same shape longer, narrower, higher or lower: the shapes go further)
    odd = _odd(b)
    full = b.vec("SCALE", odd, scale=full)
    gone = b.ramp(b.vec("DISTANCE", pos, eye), F.NEAR[0], F.NEAR[1], 1.0, 0.0, True)
    rocks = b.switch(view, shapes(G["Rocks"]), shapes(G["View rocks"]))

    def cells(kind, share, lo_hi, reach, on=True, near=False, loose=1.0):
        half = F.NEAR[1]
        return b.call(_points_group(), Ways=ways, Centre=b.comb(es["X"], es["Y"], 0.0) if near else centre,
                      Size_X=2 * half if near else G["Size X"], Size_Y=2 * half if near else G["Size Y"],
                      Cell=F.CELLS[kind], Seed=F.SEEDS[kind], Share=share, Gravel=G["Gravel"], Size_Min=lo_hi[0],
                      Size_Max=lo_hi[1], Reach=reach, On=on, Loose=loose, Around=None if kind == "left" else boulders,
                      **{n: G[n] for n in _PLACE_INS[1:]}, **(_habit(kind) if kind != "left" else {**dict.fromkeys(
                          _habit("stones"), 0.0), **{"In_" + k: 1.0 for k in ("bare", "banks", "muck", "clay")}}))[0]
    made = []
    bp, bt = placed(boulders, F.SUNK["boulders"], 0.25, F.BURY["boulders"])
    made.append(put(bp, bt, rocks, F.VARIANTS["rock"], full, "cell"))
    full_picture = b.new("FunctionNodeBooleanMath", operation="NOT")         # (the 3D view plays: boulders only)
    b.put(full_picture.inputs[0], view)
    sp, st = placed(cells("stones", G["Stones"], F.SIZES["stones"], 0.75, full_picture.outputs[0], loose=0.3), F.SUNK["stones"], 0.35,
                    F.BURY["stones"])
    made.append(put(sp, st, rocks, F.VARIANTS["rock"], full, "cell"))
    inside = b.math("GREATER_THAN", edge, 0.0)
    for kind, share, what, n, flat in (("pebbles", "Pebbles", "Pebble shapes", "pebble", 0.5),
                                       ("shells", "Shells", "Shell shapes", "shell", 0.4),
                                       ("litter", "Litter", "Litter shapes", "litter", 0.12), ("casts", "Casts", "Cast shapes", "casts", 0.1)):
        p, t = placed(cells(kind, G[share], F.SIZES[kind], 1.0, close.outputs[0], True), F.SUNK[kind], flat, F.BURY.get(kind, 0.0))
        thin = b.mul(size, gone)
        made.append(put(p, t, shapes(G[what]), F.VARIANTS[n], b.vec("SCALE", odd, scale=thin) if kind == "pebbles" else thin, "cell" if kind == "pebbles" else "r2", inside))
    lp, lt = placed(cells("left", F.LEFT_SHARE, (1.0, 1.0001), F.LEFT_REACH, G["Left"], loose=-0.3), 0.30, 0.0)
    made.append(put(lp, lt, shapes(G["Left shapes"]), len(F.LEFT), whole, "cell"))

    # the plants: each stone's feet (its own shape's) as points; which plant stands there comes from the place on the bed
    # (every kind in patches of its own), the stone's size and the foot's own number – never from a count of points
    def feet(points, turn, what, count, scale=full):
        real = b.new("GeometryNodeRealizeInstances")
        b.put(real.inputs[0], put(points, turn, what, count, scale, "cell"))
        return real.outputs[0]
    # (on the rock floor they hold on to the rock itself too, where no sand lies on it)
    grown = b.new("FunctionNodeBooleanMath", operation="AND")
    b.put(grown.inputs[0], b.math("GREATER_THAN", G["Rooted"], 0.0))
    b.put(grown.inputs[1], b.math("LESS_THAN", 0.0, G["Ledges"]))
    rp, _ = placed(cells("rooted", G["Rooted"], F.SIZES["rooted"], 0.75, grown.outputs[0], loose=0.6), 0.29, 0.0)
    sandy = b.new("GeometryNodeDeleteGeometry", domain="POINT")
    b.put(sandy.inputs[0], rp)
    b.put(sandy.inputs["Selection"], b.math("LESS_THAN", _ledge(b, _moved(b, pos, G["Shuffle"])), 0.42))
    on_rock = b.join(sandy.outputs[0], feet(bp, bt, shapes(G["Feet"]), F.VARIANTS["rock"]), feet(sp, st, shapes(G["Feet"]), F.VARIANTS["rock"]))
    on_left = feet(lp, lt, shapes(G["Left feet"]), len(F.LEFT), whole)
    near = b.new("GeometryNodeProximity", target_element="FACES")
    b.put(near.inputs[0], ways)
    xy = b.sep(pos)
    b.put(near.inputs["Sample Position"], b.comb(xy["X"], xy["Y"], 0.0))
    own = b.add(b.add(b.mul(b.attr("r1"), 61.3), b.mul(b.attr("r2"), 23.9)), b.mul(b.attr("foot"), 0.618))
    # one stone thickly overgrown, the next bare: by the place and by the stone's own number, the same for every kind
    lush = b.ramp(b.add(b.noise(b.vec("ADD", pos, (61.0, 7.0, 0.0)), 0.13, 1.0), b.math("MULTIPLY_ADD", b.math("FRACT", b.mul(
        b.attr("r1"), 53.7)), 0.24, -0.12)), 0.41, 0.53, 0.02, 1.0, True)
    small = []
    for k, plant in enumerate(F.PLANTS):
        lo, hi = F.PLANT_SIZE[plant]

        def rand(n):
            return b.math("FRACT", b.mul(b.math("SINE", b.add(own, 7.7 * k + 2.3 * n)), 917.3))
        fine = plant in ("red", "turf")
        tall = b.math("MULTIPLY_ADD", rand(1), hi - lo, lo)
        if plant != "turf":                 # (a small stone does not hold a big plant)
            tall = b.mul(tall, b.ramp(size, F.PLANT_ON[plant], 1.3, 0.55, 1.0))
        patch = b.ramp(b.noise(b.vec("ADD", pos, (13.0 * k, 29.0 * k + 5.0, 0.0)), 0.24, 1.0), 0.40, 0.54, 0.10, 1.0, True)
        room = b.math("LESS_THAN", b.attr("foot"), {"kelp": b.math("MULTIPLY_ADD", size, 3.5, 0.6), "bush": b.switch(view, b.math(
            "MULTIPLY_ADD", size, 6.0, 0.6), 1.5, "FLOAT"), "red": b.math("MULTIPLY_ADD", size, 11.0, -1.2)}.get(plant, 99.0))                 # (a big boulder carries a stand of them)
        clear = b.math("GREATER_THAN", near.outputs["Distance"], b.mul(tall, 1.25))    # (never over a cable)
        grows = b.mul(b.mul(room, clear), b.mul(b.math("GREATER_THAN", size, F.PLANT_ON[plant]), inside))
        grows = b.mul(grows, b.math("LESS_THAN", rand(2), b.mul(b.mul(G[plant], b.mul(patch, lush)), {"kelp": 1.5, "bush": 0.9}.get(plant, 1.0))))
        lean = b.comb(0.0, 0.0, b.mul(b.math("SUBTRACT", rand(3), 0.5), 1.5))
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


# ---- the live ground on this floor (task 0861c) ------------------------------------------------------------------------


def _live_look_group():
    """The live ground's flat bed looks as the floor round it: its points' layers. "Shift": where the object stands on the seabed."""
    ng, b, G, out = _tree("FR floor look", (("geo", "Geometry"), ("v", "Shift"), *(("f", n) for n in _PLACE_INS)), (("geo", "Geometry"),))
    if b is None:
        return ng
    p = b.sep(b.vec("ADD", b.new("GeometryNodeInputPosition").outputs[0], G["Shift"]))
    layers = (*_look_layers(b, b.comb(p["X"], p["Y"], 0.0), G), ("fr_way", "FLOAT", 1.0))
    b.put(out.inputs[0], _kept(b, G["Geometry"], layers)[0])
    return ng


TILE_STEPS = 8                             # a tile of the live ground knows the look at 9 x 9 points (they change over metres)


def _live_tile_group():
    """The same for one of its tiles ("Wide" m square, from its own zero on), which is made anew at every picture that digs: the noises at
    every one of its 1,845 points took a playing view 60 ms more a picture, at 81 points and blended between them they do not."""
    ng, b, G, out = _tree("FR floor look of a tile", (("geo", "Geometry"), ("v", "Shift"), ("f", "Wide"), *(("f", n) for n in _PLACE_INS)),
                          (("geo", "Geometry"),))
    if b is None:
        return ng
    grid = b.new("GeometryNodeMeshGrid")
    for k in ("X", "Y"):
        b.put(grid.inputs["Size " + k], G["Wide"])
        grid.inputs["Vertices " + k].default_value = TILE_STEPS + 1
    half = b.mul(G["Wide"], 0.5)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    p = b.sep(b.vec("ADD", b.vec("ADD", pos, G["Shift"]), b.comb(half, half, 0.0)))
    layers = _look_layers(b, b.comb(p["X"], p["Y"], 0.0), G)
    coarse = _kept(b, grid.outputs["Mesh"], layers)[0]
    at = b.sep(b.vec("SCALE", pos, scale=b.math("DIVIDE", float(TILE_STEPS), G["Wide"])))
    x, y = (b.math("MINIMUM", b.math("MAXIMUM", at[k], 0.0), TILE_STEPS - 1e-3) for k in ("X", "Y"))
    i, j = b.math("FLOOR", x), b.math("FLOOR", y)
    u, v = b.math("SUBTRACT", x, i), b.math("SUBTRACT", y, j)
    first = b.math("MULTIPLY_ADD", i, float(TILE_STEPS + 1), j)            # (a grid counts along y first)

    def corner(n):
        whole = b.new("FunctionNodeFloatToInt", rounding_mode="ROUND")
        b.put(whole.inputs[0], b.add(first, float(n)))
        return whole.outputs[0]
    corners = [corner(n) for n in (0, 1, TILE_STEPS + 1, TILE_STEPS + 2)]
    blended = []
    for name, kind, _v in layers:
        got = []
        for c in corners:
            n = b.new("GeometryNodeSampleIndex", data_type=kind, domain="POINT")
            b.put(n.inputs["Geometry"], coarse)
            b.put(n.inputs["Value"], b.attr(name, kind))
            b.put(n.inputs["Index"], c)
            got.append(n.outputs[0])

        def mix(p0, p1, t):
            if kind == "FLOAT":
                return b.add(p0, b.mul(b.math("SUBTRACT", p1, p0), t))
            return b.vec("ADD", p0, b.vec("SCALE", b.vec("SUBTRACT", p1, p0), scale=t))
        blended.append((name, kind, mix(mix(got[0], got[1], v), mix(got[2], got[3], v), u)))
    b.put(out.inputs[0], _kept(b, G["Geometry"], (*blended, ("fr_way", "FLOAT", 1.0)))[0])
    return ng


# what comes up with the soil does not care what the ground on top was like: the same odds everywhere
_ANYWHERE = {"In_" + k: 1.0 if k in ("muck", "banks", "bare", "clay") else 0.0 for k in F.HABIT["stones"]}


def _live_things_group():
    """Pebbles, shells and stones on the live ground: the very ones the floor has there (its clear way leaves them out), as long as
    nothing dug or pressed the ground there (soil that falls on them buries them), and others that came up with the soil. "Picture"
    says how it lies, over the window from "Corner" on, "Wide" across: how far it stands over the seabed (m), how thick the loose
    soil is (m), 1 = nothing touched it."""
    small = (("pebbles", "Pebbles", "Pebble shapes", "pebble", 0.5), ("shells", "Shells", "Shell shapes", "shell", 0.4))
    ng, b, G, out = _tree("FR floor live ground", (
        ("geo", "Geometry"), ("im", "Picture"), ("v", "Corner"), ("v", "Wide"), ("f", "Dug up"), *_FLOOR_INS, ("f", "Pebbles"),
        ("f", "Shells"), ("f", "Stones"), ("col", "Rocks"), ("col", "Pebble shapes"), ("col", "Shell shapes")), (("geo", "Geometry"),))
    if b is None:
        return ng
    bed = _own_place(b)
    ways, centre, boulders = b.call(_set_group(), Bed=bed, **_passed(G))
    others = b.new("GeometryNodeDeleteGeometry", domain="FACE")          # (the live ground's own clear way does not count)
    b.put(others.inputs[0], ways)
    b.put(others.inputs["Selection"], b.math("GREATER_THAN", b.attr("own"), 0.5))
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    cam = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(cam.inputs["Object"], b.new("GeometryNodeInputActiveCamera").outputs[0])
    eye = b.vec("SUBTRACT", cam.outputs["Location"], bed)
    es = b.sep(eye)
    close = b.math("LESS_THAN", b.math("ABSOLUTE", es["Z"]), F.NEAR[1])
    t = b.new("GeometryNodeImageTexture", interpolation="Linear", extension="CLIP")
    b.put(t.inputs["Image"], G["Picture"])
    b.put(t.inputs["Vector"], b.vec("DIVIDE", b.vec("SUBTRACT", pos, G["Corner"]), G["Wide"]))
    lies = b.new("FunctionNodeSeparateColor")
    b.put(lies.inputs[0], t.outputs["Color"])
    h, loose, still = lies.outputs[0], lies.outputs[1], b.math("GREATER_THAN", lies.outputs[2], 0.8)
    size = b.attr("size")

    def points(kind, share, near, seed=0, way=None, reach=-1.0):
        """(``reach`` under 0: whatever stands near – what drives over them presses them in)"""
        half = F.NEAR[1]
        return b.call(_points_group(), Ways=way or ways, Centre=b.comb(es["X"], es["Y"], 0.0) if near else centre,
                      Size_X=2 * half if near else G["Size X"], Size_Y=2 * half if near else G["Size Y"], Cell=F.CELLS[kind],
                      Seed=F.SEEDS[kind] + seed, Share=share, Gravel=G["Gravel"], Size_Min=F.SIZES[kind][0], Size_Max=F.SIZES[kind][1],
                      Reach=reach, On=close if near else True, Loose=1.0 if near else 0.3, Around=boulders,
                      **{n: G[n] for n in _PLACE_INS[1:]}, **(_ANYWHERE if seed else _habit(kind)))[0]
    made = []
    p, turn = _lain(b, points("stones", G["Stones"], False, way=others.outputs[0], reach=0.75), 0.0, F.SUNK["stones"], 0.35, F.BURY["stones"])
    made.append(_put_on(b, p, turn, _shapes_in(b, G["Rocks"]), F.VARIANTS["rock"], b.vec("SCALE", _odd(b), scale=size), "cell", still))
    gone = b.ramp(b.vec("DISTANCE", pos, eye), F.NEAR[0], F.NEAR[1], 1.0, 0.0, True)
    for kind, share, what, n, flat in small:
        thin = b.mul(size, gone)
        pick = "cell" if kind == "pebbles" else "r2"
        shapes = _shapes_in(b, G[what])
        for up in (False, True):
            p, turn = _lain(b, points(kind, b.mul(G[share], G["Dug up"]) if up else G[share], True, 211 if up else 0), h if up else 0.0, F.SUNK[kind],
                            1.6 if up else flat, F.BURY.get(kind, 0.0))
            wide, here = thin, still
            if up:                                                       # (it comes to light as the heap grows)
                first = b.math("MULTIPLY_ADD", b.math("FRACT", b.mul(b.attr("r1"), 37.9)), 0.10, 0.03)
                wide = b.mul(thin, b.ramp(b.math("SUBTRACT", loose, first), 0.0, 0.03))
                here = b.math("GREATER_THAN", loose, first)
            made.append(_put_on(b, p, turn, shapes, F.VARIANTS[n], b.vec("SCALE", _odd(b), scale=wide) if kind == "pebbles" else wide, pick, here))
    b.put(out.inputs[0], b.join(*made))
    return ng


def values_of(ob) -> dict:
    """What the floor's modifier on ``ob`` (its ground, its things) was given, by name; {} = no detailed floor there."""
    m = ob.modifiers.get(MOD) if ob is not None else None
    if m is None or m.node_group is None:
        return {}
    return {i.name: getattr(m.properties.inputs, i.identifier).value for i in m.node_group.interface.items_tree
            if i.item_type == "SOCKET" and i.in_out == "INPUT" and i.name != "Geometry"}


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
        def slowly(name):
            return b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=name).outputs["Vector"])
        slow, place, more = slowly(LOOK), slowly(PLACE), slowly(MORE)
        coarse, cloud = slow["X"], slow["Y"]
        grain = b.flat(xy, 24.0, 2.0, 0.65)
        ragged = b.mul(b.math("SUBTRACT", grain, 0.5), 0.9)

        def edged(v):                        # a place's outline, frayed
            return b.ramp(b.add(v, ragged), 0.30, 0.70)
        bare, banks, muck, clay = place["X"], edged(place["Y"]), edged(place["Z"]), edged(more["X"])
        col = _mix_color(t, b.ramp(cloud, 0.36, 0.66), f.dark, f.base)
        col = _mix_color(t, bare, col, tuple(min(c * k, 0.6) for c, k in zip(f.base, (1.55, 1.50, 1.42))))
        col = _mix_color(t, b.mul(muck, 0.85), col, tuple(c * k for c, k in zip(f.dark, (0.34, 0.36, 0.30))))
        col = _mix_color(t, b.mul(banks, 0.55), col, tuple(min(c * k + 0.05, 0.6) for c, k in zip(f.base, (1.5, 1.5, 1.5))))
        if f.gravel > 0.0:                   # a pan of gravel is darker than the sand round it
            pan = b.ramp(b.add(coarse, ragged), 0.25, 0.75)
            heap = b.ramp(b.add(more["Y"], b.mul(ragged, 0.10)), 0.42, 0.58)
            col = _mix_color(t, b.mul(pan, 0.90), col, _mix_color(t, heap, (0.105, 0.080, 0.050), (0.030, 0.027, 0.024)))
        height = 0.0                         # (every node under the bump is worked out three times: only what shows)
        # ripples: crests across the current, bent and broken up; they fade out, and there are none on other ground than sand
        bend = b.mul(slow["Z"], 7.0)
        rip = b.math("SINE", b.add(b.vec("DOT_PRODUCT", xy, (22.0, 5.0, 0.0)), b.mul(bend, 2.2)))
        faint = more["Z"]
        height = b.add(height, b.mul(b.mul(rip, faint), f.ripples / 2))
        if f.ripples > 0.005:
            col = _mix_color(t, b.mul(b.ramp(rip, -1.0, 0.1, 0.45, 0.0), faint), col, tuple(c * 0.50 for c in f.dark))
        col = _mix_color(t, b.ramp(grain, 0.35, 0.7, 0.0, 0.35), col, tuple(c * 1.35 for c in f.base))
        # grit and small gravel: two sizes, broken shapes, each its own colour; in the coarse ground's drifts and on the banks
        if f.gravel > 0.0:
            coarse_here = b.mul(pan, b.math("MULTIPLY_ADD", heap, 0.75, 0.25))
            some = b.math("MAXIMUM", coarse_here, b.mul(banks, 0.9))
            some = b.math("MAXIMUM", some, b.mul(b.mul(heap, 0.35), b.math("SUBTRACT", 1.0, b.math("MAXIMUM", bare, clay))))
            crooked = b.vec("ADD", xy, b.comb(b.mul(grain, 0.05), b.mul(grain, -0.04), 0.0))
            for scale, a in ((25.0, 1.0), (64.0, 0.9)):
                v = b.new("ShaderNodeTexVoronoi", feature="F1", distance="EUCLIDEAN", voronoi_dimensions="2D")
                v.inputs["Scale"].default_value = scale
                b.put(v.inputs["Vector"], crooked)
                rnd = b.sep(v.outputs["Color"])
                wide = b.math("MULTIPLY_ADD", b.math("POWER", rnd["Z"], 3.0), 0.40, 0.10)          # few big ones
                dome = b.ramp(v.outputs["Distance"], 0.05, wide, 1.0, 0.0, True)
                here = b.math("LESS_THAN", rnd["X"], b.mul(some, 0.9))
                tones = b.new("ShaderNodeValToRGB")
                e = tones.color_ramp
                e.interpolation = "CONSTANT"
                for i, c in enumerate(PEBBLE):
                    k = e.elements[i] if i < 2 else e.elements.new(i / len(PEBBLE))
                    k.position, k.color = i / len(PEBBLE), (*(min(x, 0.30) for x in c), 1.0)
                b.put(tones.inputs[0], rnd["Y"])
                tone = _mix_color(t, b.math("LESS_THAN", b.math("FRACT", b.mul(rnd["Y"], 7.3)), b.math("MULTIPLY_ADD", banks, 0.55, 0.015)),
                                  tones.outputs[0], (0.42, 0.37, 0.30))                                # shell
                tone = b.vec("SCALE", tone, scale=b.ramp(dome, 0.1, 0.7, 0.40, 1.10))          # (round by its shade: no relief)
                col = _mix_color(t, b.mul(b.ramp(dome, 0.05, 0.20), b.mul(here, a)), col, tone)
        # clay: blue-grey and firm, worn into steps; tracks of what crept over the smooth sand
        worn = b.ramp(b.math("FRACT", b.mul(b.add(cloud, b.mul(grain, 0.03)), 14.0)), 0.0, 0.45, 0.90, 1.0)
        col = _mix_color(t, clay, col, b.vec("SCALE", (0.092, 0.096, 0.086), scale=worn))
        steps = b.ramp(b.math("FRACT", b.mul(cloud, 14.0)), 0.0, 0.45, 0.75, 1.0)      # (no grain here: it is under the bump)
        height = b.add(height, b.mul(b.mul(more["X"], steps), 0.035))
        track = b.math("ABSOLUTE", b.math("SUBTRACT", slow["Z"], 0.5))
        track = b.mul(b.ramp(track, 0.0008, 0.0026, 1.0, 0.0), b.math("MAXIMUM", b.ramp(place["X"], 0.5, 0.9), b.ramp(place["Z"], 0.5, 0.9)))
        track = b.mul(b.mul(track, b.ramp(grain, 0.44, 0.52)), b.ramp(cloud, 0.48, 0.54))      # (dotted, and only here and there)
        col = _mix_color(t, b.mul(track, 0.45), col, tuple(c * 0.45 for c in f.dark))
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
PEBBLE = ((0.165, 0.160, 0.150), (0.040, 0.042, 0.046), (0.43, 0.40, 0.35), (0.215, 0.100, 0.060), (0.120, 0.075, 0.040),
          (0.30, 0.215, 0.110), (0.085, 0.105, 0.095), (0.62, 0.60, 0.56), (0.20, 0.175, 0.125), (0.105, 0.110, 0.125))
# the plants' other colour: weed is not the same all over the site
OTHER = {"kelp": (0.120, 0.120, 0.018), "bush": (0.115, 0.050, 0.016), "red": (0.150, 0.070, 0.070), "turf": (0.105, 0.150, 0.020)}
LOOKS = {   # two colours, grain per metre, bump m, roughness
    "rock": (STONE[0], STONE[4], 5.0, 0.10, 0.9),
    "shell": ((0.16, 0.15, 0.14), (0.62, 0.55, 0.45), 9.0, 0.01, 0.55),
    "pebble": (PEBBLE[0], PEBBLE[8], 9.0, 0.0, 0.9),
    "mussel": ((0.012, 0.014, 0.026), (0.085, 0.085, 0.125), 5.0, 0.0, 0.5),
    "razor": ((0.17, 0.13, 0.075), (0.46, 0.38, 0.25), 6.0, 0.0, 0.6),
    "whelk": ((0.15, 0.115, 0.075), (0.42, 0.35, 0.26), 7.0, 0.01, 0.8),
    "wrack": ((0.022, 0.016, 0.009), (0.105, 0.070, 0.032), 6.0, 0.0, 0.9),
    "buoy": ((0.24, 0.060, 0.014), (0.50, 0.17, 0.035), 6.0, 0.0, 0.7),
    "kelp": ((0.075, 0.040, 0.008), (0.30, 0.19, 0.035), 7.0, 0.0, 0.8),
    "bush": ((0.050, 0.040, 0.010), (0.19, 0.125, 0.028), 9.0, 0.0, 0.85),
    "red": ((0.075, 0.014, 0.014), (0.27, 0.062, 0.050), 7.0, 0.0, 0.85),
    "turf": ((0.030, 0.085, 0.012), (0.13, 0.27, 0.045), 9.0, 0.0, 0.85),
    "iron": ((0.040, 0.020, 0.013), (0.24, 0.085, 0.026), 9.0, 0.020, 0.95),
    "rope": ((0.10, 0.092, 0.060), (0.27, 0.25, 0.18), 30.0, 0.006, 0.95),
    "rubber": ((0.012, 0.012, 0.012), (0.050, 0.048, 0.042), 12.0, 0.004, 0.8),
    "sand": ((0.30, 0.25, 0.175), (0.23, 0.195, 0.14), 14.0, 0.006, 0.95),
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
            site = b.new("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="site").outputs["Fac"]
            much = b.ramp(b.add(b.mul(lot(7.0), 0.55), b.mul(site, 0.60)), 0.38, 0.82, 0.0, 0.95)      # (some all bare, some full)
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
        elif kind == "pebble":               # each its own colour, one in four with bands
            stops = b.new("ShaderNodeValToRGB")
            r = stops.color_ramp
            r.interpolation = "CONSTANT"
            for i, c in enumerate(PEBBLE):
                e = r.elements[i] if i < 2 else r.elements.new(i / len(PEBBLE))
                e.position, e.color = i / len(PEBBLE), (*c, 1.0)
            b.put(stops.inputs[0], lot(53.0))
            col = b.vec("SCALE", stops.outputs[0], scale=b.mul(b.ramp(n, 0.3, 0.7, 0.65, 1.35), b.math("MULTIPLY_ADD", lot(19.0), 0.6, 0.7)))
            band = b.math("SINE", b.add(b.vec("DOT_PRODUCT", at, (9.0, 14.0, 17.0)), b.mul(n, 5.0)))
            col = _mix_color(t, b.mul(b.ramp(band, 0.55, 0.75, 0.0, 0.8), b.math("GREATER_THAN", lot(31.0), 0.74)), col, (0.50, 0.47, 0.41))
        elif kind == "iron":                 # rust in layers: dark scale, orange where it flaked off, pale crusts, growth
            age = lot(41.0)                  # (one lay here longer than the other)
            flake = b.ramp(b.add(big, b.math("MULTIPLY_ADD", age, 0.24, -0.12)), 0.46, 0.50)
            col = _mix_color(t, b.ramp(n, 0.32, 0.68), dark, (0.115, 0.042, 0.018))
            col = _mix_color(t, flake, col, _mix_color(t, b.ramp(n, 0.35, 0.65), (0.16, 0.050, 0.016), pale))
            spots = b.noise(co, 26.0, 0.0, 0.5, "ShaderNodeTexNoise")
            col = _mix_color(t, b.mul(b.ramp(spots, 0.68, 0.71), b.ramp(big, 0.50, 0.60)), col, (0.42, 0.38, 0.30))
            col = _mix_color(t, b.mul(b.ramp(b.add(b.add(big, b.math("MULTIPLY_ADD", lot(17.0), 0.26, -0.13)),
                                                              b.mul(face["Z"], 0.12)), 0.60, 0.68), 0.85), col,
                             _mix_color(t, grow, (0.20, 0.165, 0.115), (0.050, 0.060, 0.022)))
            low = b.mul(b.ramp(face["Z"], 0.6, 0.95), b.ramp(n, 0.45, 0.6, 0.0, 0.6))
            col = _mix_color(t, low, col, F.SAND[1])
            high = b.add(b.mul(n, 0.7), b.mul(flake, 0.30))
        else:
            fac = b.clamp(b.add(b.mul(b.ramp(n, 0.3, 0.7), 0.5), b.mul(own, 0.5)))
            col = _mix_color(t, fac, dark, pale)
            if kind in F.PLANTS:
                site = b.new("ShaderNodeAttribute", attribute_type="INSTANCER", attribute_name="site").outputs["Fac"]
                col = _mix_color(t, b.ramp(site, 0.25, 0.8, 0.0, 0.8), col, b.vec("SCALE", OTHER[kind], scale=b.math(
                    "MULTIPLY_ADD", fac, 1.1, 0.5)))
        if tall:
            bump = b.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = tall
            b.put(bump.inputs["Height"], high)
            normal = bump.outputs["Normal"]
        if kind in ("rock", "pebble", "wrack", "sand") or kind in F.PLANTS:         # no shine under water, and less work per ray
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


_SETS: dict = {}


def _sets() -> dict:
    """Every shape's points and faces by collection, worked out once a session (about half a second)."""
    if not _SETS:
        sets = F.shapes()
        sets["view rock"] = [F.stone(i, "VIEW") for i in range(F.VARIANTS["rock"])]
        sets["feet"] = [F.feet(i) for i in range(F.VARIANTS["rock"])]
        sets["left feet"] = F.left_feet(sets["left"])
        _SETS.update(sets)
    return _SETS


def _fill(me, buf) -> None:
    """The shape written into its mesh (its materials are there already)."""
    if isinstance(buf, np.ndarray):          # points only: where plants stand on a shape, each with its number
        if len(buf):
            me.vertices.add(len(buf))
            me.vertices.foreach_set("co", buf.astype(np.float32).ravel())
        me.attributes.new("foot", "FLOAT", "POINT").data.foreach_set("value", np.arange(len(buf), dtype=np.float32))
        me.update()
        return
    faces, mats = buf.f, buf.m
    count = np.array([len(f) for f in faces], np.int32)
    v = buf.verts()
    me.vertices.add(len(v))
    me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    me.loops.add(int(count.sum()))
    me.loops.foreach_set("vertex_index", np.array([i for f in faces for i in f], np.int32))
    me.polygons.add(len(count))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(count)[:-1]]).astype(np.int32))
    kinds = sorted(set(mats))
    me.polygons.foreach_set("material_index", np.array([kinds.index(m) for m in mats], np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(count), bool))
    me.update(calc_edges=True)
    if not set(kinds) & set(F.PLANTS):
        me.set_sharp_from_angle(angle=math.radians(38))


def _mesh(name: str, group: str, i: int, cut: bool):
    me = bpy.data.meshes.new(name)
    buf = _sets()[group][i]
    kinds = [] if isinstance(buf, np.ndarray) else sorted(set(buf.m))
    for k in kinds:
        me.materials.append(thing_material(k, cut))
    me["fr_floor_kinds"] = ",".join(kinds)
    me["fr_floor_shape"] = f"{group}/{i}"
    _fill(me, buf)
    return me


def _shape_meshes() -> list:
    top = bpy.data.collections.get(SHAPES)
    return [ob.data for c in top.children for ob in c.objects if ob.data is not None and "fr_floor_shape" in ob.data] if (
        top is not None and top.library is None) else []


def refill() -> int:
    """The shapes a save emptied (or an opened project came without) written again, in place."""
    done = 0
    for me in _shape_meshes():
        group, i = me["fr_floor_shape"].split("/")
        if not len(me.vertices) and int(i) < len(_sets().get(group, ())):
            me.clear_geometry()
            _fill(me, _sets()[group][int(i)])
            done += 1
    return done


def _refill_once():
    refill()
    return None


@persistent
def save_pre(*_args) -> None:
    """The shapes are not saved (they were 1.3 MB of a project's file): made again after the save and at opening."""
    found = _shape_meshes()
    for me in found:
        me.clear_geometry()
    if found and not bpy.app.timers.is_registered(_refill_once):       # (a save that fails calls no ``save_post``)
        bpy.app.timers.register(_refill_once, first_interval=1.0)


@persistent
def after(*_args) -> None:
    refill()


@persistent
def _on_load(*_args) -> None:
    from . import floor_ways
    floor_ways.forget()


_HANDLERS = (("save_pre", save_pre), ("save_post", after), ("load_post", after), ("load_post", _on_load))


def register() -> None:
    for name, f in _HANDLERS:
        if f not in getattr(bpy.app.handlers, name):
            getattr(bpy.app.handlers, name).append(f)
    from . import floor_ways, live_made
    live_made.draw_again_after_undo(floor_ways.touch)         # task 0866c: Ctrl+Z moves parts too


def unregister() -> None:
    for name, f in _HANDLERS:
        if f in getattr(bpy.app.handlers, name):
            getattr(bpy.app.handlers, name).remove(f)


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
        sets = _sets()
        for group, bufs in sets.items():
            col = bpy.data.collections.new(f"{SHAPES} {group}")
            top.children.link(col)
            for i in range(len(bufs)):
                name = f"FR floor {group} {i:02d}"
                ob = bpy.data.objects.new(name, _mesh(name, group, i, cut))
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
    """A way per cable that lies on the bed (``floor_ways.cable_ways``)."""
    from . import floor_ways
    return floor_ways.cable_ways(scene, length, bed_z)


def _ways_mesh(me, ways, centre, own: int = 0) -> None:
    """The ways' faces round ``centre`` (and one far away: a search always finds something); the last ``own`` are the live ground's."""
    outlines = [np.array(w.points, float) - centre for w in ways]
    outlines.append(np.array([(FAR, FAR), (FAR + 1.0, FAR), (FAR, FAR + 1.0)]))
    pts, faces, n = [], [], 0
    for o in outlines:
        pts.append(np.column_stack([o, np.zeros(len(o))]))
        faces.append(tuple(range(n, n + len(o))))
        n += len(o)
    me.clear_geometry()
    me.from_pydata(np.concatenate(pts).tolist(), [], faces)
    for name, vals in (("scour", [w.scour for w in ways] + [0.0]), ("reach", [w.reach for w in ways] + [0.01]),
                       ("own", [0.0] * (len(ways) - own) + [1.0] * own + [0.0])):
        me.attributes.new(name, "FLOAT", "FACE").data.foreach_set("value", np.array(vals, np.float32))
    me.update()


def ways_object():
    ob = next((o for o in _objects() if o.name == WAYS), None)
    return ob if ob is not None and "fr_floor_parts" in ob else None


def refresh_ways(scene) -> bool:
    """The clear ways read again – a part put down, moved, hidden or taken away, a cable placed or built since the sea was
    made (task 0866c: before it, only the cables); True when they changed. The stones have their places from the seabed's
    own coordinates: only what a way covers goes, and it comes back when the way goes."""
    from . import floor_ways
    ob = ways_object()
    if ob is None:
        return False
    centre = np.array(ob["fr_floor_centre"], float)
    length = float(ob["fr_floor_length"])
    parts = floor_ways.part_ways(scene, centre, length, _slide(scene))
    if parts is None:                               # a built film whose motion this session has not read: as it was built
        if floor_ways.unread(scene):
            return False
        parts = [F.Way(tuple(map(tuple, p)), s, r) for p, s, r in json.loads(ob["fr_floor_parts"])]
    else:
        text = json.dumps([[np.round(w.points, 4).tolist(), w.scour, w.reach] for w in parts])
        if ob["fr_floor_parts"] != text:
            ob["fr_floor_parts"] = text
    ways = _cable_ways(scene, length, float(centre[2])) + parts
    sig = json.dumps([[np.round(w.points, 3).tolist(), round(w.scour, 3), round(w.reach, 3)] for w in ways])
    from . import soil_draw
    own = soil_draw.floor_ways(scene, F.Way)     # task 0861b: the live ground's bed keeps free too
    if own:
        ways, sig = ways + own, sig + json.dumps([np.round(w.points, 3).tolist() for w in own])
    if ob.get("fr_floor_sig") == sig:
        return False
    _ways_mesh(ob.data, ways, centre[:2], len(own))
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
    ways = sur._new_object(WAYS, bpy.data.meshes.new(WAYS), "floor_ways", col, root)
    ways.location = (x - at[0], y - at[1], z)
    ways.hide_render = True
    ways.display_type = "WIRE"
    ways["fr_floor_parts"] = "[]"
    ways["fr_floor_centre"] = (x, y, bed_z)
    ways["fr_floor_length"] = length
    _ways_mesh(ways.data, [], np.array((x, y)))
    from . import floor_ways
    floor_ways.read_film(scene)                     # (a built film: where its parts go)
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
              "Boulder Min": f.boulder_size[0], "Boulder Max": f.boulder_size[1],
              "Bare": F.level(f.bare), "Banks": F.level(f.banks), "Muck": F.level(f.muck), "Clay": F.level(f.clay),
              "Shuffle": float(s.sea_floor_shuffle + 13 * list(F.FLOORS).index(f.key))}
    _modifier(bed, MOD, _ground_group(), {**values, "Step": F.step(sx, sy), "View step": F.step(sx, sy, True),
                                          "Material": mat})
    sh = _shapes(s, box, ground)
    _modifier(things, MOD, _things_group(), {
        **values, "Pebbles": F.share("pebbles", f, much), "Shells": F.share("shells", f, much),
        "Stones": F.share("stones", f, much), "Left": bool(s.sea_floor_left),
        "Litter": F.share("litter", f, much), "Casts": F.share("casts", f, much), "Rooted": F.share("rooted", f, much), "Pebble shapes": sh["pebble"],
        "Litter shapes": sh["litter"], "Cast shapes": sh["casts"], "Rocks": sh["rock"], "View rocks": sh["view rock"], "Shell shapes": sh["shell"], "Left shapes": sh["left"],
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
