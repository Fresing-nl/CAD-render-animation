"""Close-up forms in Blender (task 0860d): the mesh of a ``core/close_draw.Form`` and what its pieces look like from 0.5 – 5 m.
Nothing here decides when a form is made or shown: that is task 0918's.

``mesh(name, form, look)`` – ``look(key)`` gives the material of a piece's name; ``material(key, how, colour, rough, wear)``
makes one of the looks below. They read three attributes the form brings along (``fr_place``, ``fr_edge``, ``fr_piece``;
``core/close_draw.py`` says what they are), so nothing repeats, smears or runs across a joint, and EEVEE shows the same as
Cycles: chips sit at edges, brush marks and grain run along a piece, and no two pieces are alike.

**How worn** is never in a look: it reads six numbers from ``wear_group``; at 0 it is brand new.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import workshop_things as TH
from .maker_looks import T

PLACE, EDGE, PIECE = "fr_place", "fr_edge", "fr_piece"
MAT_VERSION = 1
STAMP = "fr_close_mat"


def mesh(name: str, form, look) -> bpy.types.Mesh:
    a = form.arrays()
    me = bpy.data.meshes.new(name)
    n = len(a["points"])
    me.vertices.add(n)
    me.vertices.foreach_set("co", a["points"].astype(np.float32).ravel())
    if n:
        loops = np.concatenate([q.ravel() for q in a["faces"]]).astype(np.int32)
        sizes = np.concatenate([np.full(len(q), q.shape[1], np.int32) for q in a["faces"]])
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.add(len(sizes))
        me.polygons.foreach_set("loop_start", np.r_[0, np.cumsum(sizes)[:-1]].astype(np.int32))
        me.polygons.foreach_set("material_index", np.concatenate(a["mats"]))
        me.update(calc_edges=True)
        for key, kind, field, v in ((PLACE, "FLOAT_VECTOR", "vector", a["place"]), (EDGE, "FLOAT", "value", a["edge"]), (PIECE, "FLOAT", "value", a["piece"])):
            me.attributes.new(key, kind, "POINT").data.foreach_set(field, np.asarray(v, np.float32).ravel())
        me.normals_split_custom_set_from_vertices(a["normals"].astype(np.float32))
    for k in a["names"]:
        me.materials.append(look(k))
    return me


# ----------------------------------------------------------------------------------------------------------- how worn

GROUP = "FR things wear"


def wear_group():
    """The one place the six numbers (``TH.WEAR_KEYS``) come from: a node group every look reads. "Nearly new" until somebody
    sets them; task 0921a puts the thing's own numbers in here. They go out 1.25 times as large: at 0.8 a look is as worn
    as it was drawn."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.library is None and ng.bl_idname == "ShaderNodeTree" and len(ng.nodes):
        return ng
    ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    go = ng.nodes.new("NodeGroupOutput")
    go.location = (400, 0)
    for i, (key, v) in enumerate(zip(TH.WEAR_KEYS, TH.WEAR["NEARLY"])):
        ng.interface.new_socket(key, in_out="OUTPUT", socket_type="NodeSocketFloat")
        a = ng.nodes.new("ShaderNodeValue")
        b = ng.nodes.new("ShaderNodeMath")
        a.name, a.location, b.location = key, (0, -120 * i), (200, -120 * i)
        a.outputs[0].default_value, b.operation, b.inputs[1].default_value = v, "MULTIPLY", 1.25
        ng.links.new(a.outputs[0], b.inputs[0])
        ng.links.new(b.outputs[0], go.inputs[key])
    return ng


def set_wear(numbers) -> None:
    """``numbers``: six of them, or a word of ``TH.WEAR``."""
    ng = wear_group()
    for key, v in zip(TH.WEAR_KEYS, TH.WEAR[numbers] if isinstance(numbers, str) else numbers):
        ng.nodes[key].outputs[0].default_value = v


# --------------------------------------------------------------------------------------------------------------- looks

class _Look(T):
    """The node writer with what every look below starts from."""

    def __init__(self, mat, prop=False):
        """``prop``: for a library prop's Close-up form (task 0918), which has only ``fr_wear``: + at edges."""
        super().__init__(mat)
        if prop:
            self.place = self.n("ShaderNodeTexCoord").outputs["Object"]
            self.edge = self.m("MAXIMUM", self.n("ShaderNodeAttribute", _attribute_name="fr_wear").outputs["Fac"], 0.0)
        else:
            self.place = self.n("ShaderNodeAttribute", _attribute_name=PLACE).outputs["Vector"]
            self.edge = self.n("ShaderNodeAttribute", _attribute_name=EDGE).outputs["Fac"]
        self.piece = self.n("ShaderNodeAttribute", _attribute_name=PIECE).outputs["Fac"]
        o = self.n("ShaderNodeObjectInfo").outputs["Random"]
        g = self.n("ShaderNodeGroup", _node_tree=wear_group()).outputs
        self.worn, self.rusty, self.dirty, self.dusty, self.greasy = (g[k] for k in ("paint", "rust", "dirt", "dust", "grease"))
        self.faded = g["faded"]
        self.own = self.n("ShaderNodeVectorMath", _operation="ADD").outputs[0]          # another corner per object too
        node = self.own.node
        self.put(node.inputs[0], self.place)
        self.put(node.inputs[1], self.vec(self.m("MULTIPLY", o, 37.0), self.m("MULTIPLY", o, 53.0), self.m("MULTIPLY", o, 71.0)))

    def stretch(self, x, y, z=None):
        node = self.n("ShaderNodeVectorMath", _operation="MULTIPLY")
        self.put(node.inputs[0], self.own)
        node.inputs[1].default_value = (x, y, y if z is None else z)
        return node.outputs[0]

    def spots(self, scale, a, b, detail=5.0, rough=0.65):
        """0 … 1 in patches: where the noise is over ``a`` … ``b``."""
        return self.rng(self.noise(self.own, scale, detail, rough), a, b, smooth=True)

    def cuts(self, size, width, share, straight=False):
        """Single straight scratches, each its own length and way, over a surface: 1 in the middle of one. ``size``: how far
        apart (m), ``share``: how many of the places have one."""
        v = self.n("ShaderNodeTexVoronoi", _voronoi_dimensions="2D", Vector=self.own, Scale=1.0 / size)
        d = self.n("ShaderNodeVectorMath", _operation="SUBTRACT")
        self.put(d.inputs[0], self.own)
        self.put(d.inputs[1], v.outputs["Position"])
        r = self.n("ShaderNodeSeparateColor", Color=v.outputs["Color"])
        p = self.n("ShaderNodeSeparateXYZ", Vector=d.outputs[0])
        a = self.m("MULTIPLY", r.outputs[0], 0.5 if straight else math.pi)
        c, s = self.m("COSINE", a), self.m("SINE", a)
        across = self.m("ABSOLUTE", self.m("SUBTRACT", self.m("MULTIPLY", p.outputs[0], s), self.m("MULTIPLY", p.outputs[1], c)))
        run = self.m("ABSOLUTE", self.m("ADD", self.m("MULTIPLY", p.outputs[0], c), self.m("MULTIPLY", p.outputs[1], s)))
        line = self.rng(across, width * 0.35, width, 1.0, 0.0)
        end = self.rng(run, size * 0.15, size * 0.42, 1.0, 0.0)
        return self.m("MULTIPLY", self.m("MULTIPLY", line, end), self.m("GREATER_THAN", r.outputs[2], 1.0 - share))

    def dust(self, amount):
        """How much dust lies here: on what looks up, in patches."""
        z = self.n("ShaderNodeSeparateXYZ", Vector=self.n("ShaderNodeNewGeometry").outputs["Normal"]).outputs["Z"]
        return self.times(self.rng(z, 0.55, 1.0), self.rng(self.noise(self.own, 9.0, 4.0, 0.6), 0.35, 0.75, 0.15 * amount, amount), self.dusty)

    def any(self, number):
        """0 at 0, else 1 at once: what must be gone altogether on a new thing."""
        return self.rng(number, 0.0, 0.05)

    def times(self, *a):
        out = a[0]
        for b in a[1:]:
            out = self.m("MULTIPLY", out, b)
        return out

    def fade(self, col, rough, k=1.0):
        """(colour, roughness) gone pale and chalky in the sun."""
        f = self.m("MULTIPLY", self.faded, self.rng(self.noise(self.own, 2.2, 3.0), 0.3, 0.7, 0.5 * k, k))
        pale = self.n("ShaderNodeHueSaturation", Saturation=self.rng(f, 0.0, 1.0, 1.0, 0.72), Value=self.rng(f, 0.0, 1.0, 1.0, 1.18), Color=col).outputs["Color"]
        return pale, self.m("ADD", rough, self.m("MULTIPLY", self.faded, 0.12 * k))

    def soil(self, col, rough, k):
        """(colour, roughness) with dirt in patches, and grease in others."""
        n = self.noise(self.own, 6.0, 5.0, 0.65)
        d, g = self.times(self.rng(n, 0.44, 0.70), 0.85 * k, self.dirty), self.times(self.rng(n, 0.36, 0.27), 0.8 * k, self.greasy)
        col = self.mix(g, self.mix(d, col, (0.12, 0.10, 0.08)), (0.035, 0.028, 0.022))
        return col, self.sum(rough, self.m("MULTIPLY", d, 0.3), self.m("MULTIPLY", g, -0.15))

    def sum(self, *a):
        out = a[0]
        for b in a[1:]:
            out = self.m("ADD", out, b)
        return out

    def most(self, *a):
        out = a[0]
        for b in a[1:]:
            out = self.m("MAXIMUM", out, b)
        return out


def _calm(c, k=0.06) -> tuple:
    """A real paint or plastic never is quite as pure as its colour card in the light of a hall."""
    grey = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    return tuple((1 - k) * v + k * (grey + 0.02) for v in c)


def _paint(t, c, rough, wear):
    """Sprayed paint: fine orange peel; worn: chips to the primer and the steel at edges, scratches, finger marks, dust."""
    c = _calm(c)
    tone = t.m("MULTIPLY", t.rng(t.piece, 0, 1, 0.95, 1.05), t.rng(t.noise(t.own, 3.0, 3.0), 0.3, 0.7, 0.95, 1.05))
    col, r = t.fade(t.scale_col(c, tone), rough)
    # chips lie where something knocks: at edges, and in a few patches of an old piece, not all over it
    grit = t.m("SUBTRACT", t.noise(t.own, 160.0, 5.0, 0.7), t.rng(t.noise(t.own, 3.5, 3.0, 0.6), 0.45, 0.72, 0.11, 0.02 - 0.03 * wear))
    at_edge = t.m("MULTIPLY", t.edge, t.rng(t.noise(t.own, 7.0, 2.0), 0.35, 0.7))
    x = t.m("SUBTRACT", t.m("ADD", grit, t.m("MULTIPLY", at_edge, 0.22 + 0.26 * wear)), t.rng(t.worn, 0.0, 1.0, 0.15, -0.035))
    chip = t.m("MULTIPLY", t.rng(x, 0.70 - 0.05 * wear, 0.73 - 0.05 * wear), t.any(t.worn))
    deep = t.m("MULTIPLY", t.rng(x, 0.74 - 0.05 * wear, 0.78 - 0.05 * wear), t.any(t.worn))
    line = t.times(t.most(t.cuts(0.16, 0.00030, 0.10 + 0.5 * wear), t.cuts(0.045, 0.00016, 0.15 + 0.4 * wear)), 0.25 + 0.5 * wear, t.worn)
    col = t.mix(t.times(t.spots(24.0, 0.52, 0.8), 0.25 * wear, t.worn), col, (0.33, 0.32, 0.30))
    col = t.mix(line, col, tuple(0.55 * v + 0.12 for v in c))
    col = t.mix(chip, col, (0.27, 0.235, 0.21))
    steel = t.mix(t.m("MULTIPLY", t.spots(45.0, 0.42, 0.62), t.rusty), (0.28, 0.27, 0.26), (0.13, 0.055, 0.028))
    col = t.mix(deep, col, steel)
    col, r = t.soil(col, r, (0.35 + 0.5 * wear) * (0.35 if max(c) < 0.06 else 1.0))   # (dirt shows far more on black)
    dust = t.dust(0.10 + 0.32 * wear)
    col = t.mix(dust, col, (0.33, 0.30, 0.26))
    peel = t.noise(t.own, 420.0, 2.0, 0.5)
    hands = t.m("MULTIPLY", t.rng(t.noise(t.own, 17.0, 3.0, 0.6), 0.35, 0.7, -0.07, 0.12), t.rng(t.dirty, 0.0, 1.0, 0.2, 1.0))
    r = t.sum(r, hands, t.m("MULTIPLY", chip, 0.25), t.m("MULTIPLY", dust, 0.4), t.m("MULTIPLY", line, 0.15))
    high = t.m("SUBTRACT", t.m("MULTIPLY", peel, 0.00006), t.m("ADD", t.m("MULTIPLY", chip, 0.00012), t.m("MULTIPLY", line, 0.00006)))
    return t.bsdf(col, r, 0.0, t.bump(high, 0.8))


def _metal(t, c, rough, wear):
    """Ground or drawn steel: brush marks along the piece; worn: handled, dull in places, a little rust."""
    b = t.noise(t.stretch(5.0, 1500.0), 1.0, 3.0, 0.6)
    big = t.noise(t.own, 14.0, 4.0, 0.6)
    col = t.scale_col(c, t.m("MULTIPLY", t.rng(t.piece, 0, 1, 0.88, 1.08), t.rng(b, 0.3, 0.7, 0.92, 1.05)))
    stain = t.times(t.spots(30.0, 0.50, 0.75), 0.15 + 0.5 * wear, t.dirty)
    col = t.mix(stain, col, tuple(x * 0.45 for x in c))
    rust = t.times(t.spots(55.0, 0.66 - 0.12 * wear, 0.80 - 0.1 * wear), 0.8 * wear, t.rusty)
    col = t.mix(rust, col, (0.16, 0.07, 0.035))
    cut = t.m("MULTIPLY", t.cuts(0.05, 0.0003, 0.4), t.worn)
    r = t.sum(t.rng(b, 0.3, 0.7, rough * 0.8, rough * 1.25), t.m("MULTIPLY", t.rng(big, 0.35, 0.7, -0.05, 0.12), t.rng(t.dirty, 0, 1, 0.2, 1.0)), t.m("MULTIPLY", rust, 0.4))
    high = t.m("SUBTRACT", t.m("MULTIPLY", b, 0.00002), t.m("MULTIPLY", cut, 0.00005))
    p = t.bsdf(col, r, 1.0, t.bump(high, 0.8))
    t.put(p.node.inputs["Metallic"], t.rng(rust, 0.0, 0.8, 1.0, 0.2))
    return p


def _mill(t, c, rough, wear):
    """Hot-rolled steel in its even blue-grey scale; worn: where that flaked off, handling marks, rust."""
    big, fine = t.noise(t.own, 6.0, 5.0, 0.65), t.noise(t.own, 90.0, 6.0, 0.7)
    col = t.mix(t.rng(big, 0.35, 0.65), (0.065, 0.068, 0.078), (0.12, 0.115, 0.115))
    col = t.scale_col(col, t.rng(t.piece, 0, 1, 0.8, 1.25))
    bare = t.times(t.rng(t.sum(fine, t.m("MULTIPLY", t.edge, 0.12)), 0.60, 0.66), 0.8, t.worn)
    col = t.mix(bare, col, (0.24, 0.235, 0.23))
    rust = t.times(t.rng(t.noise(t.own, 11.0, 7.0, 0.72), 0.52, 0.72, smooth=True), 0.75 * wear, t.rusty)
    col = t.mix(rust, col, t.mix(fine, (0.10, 0.038, 0.018), (0.27, 0.11, 0.045)))
    cut = t.m("MULTIPLY", t.most(t.cuts(0.13, 0.0006, 0.5), t.cuts(0.05, 0.0003, 0.3)), t.worn)
    col = t.mix(t.m("MULTIPLY", cut, 0.7), col, (0.34, 0.34, 0.33))
    r = t.sum(t.rng(big, 0.3, 0.7, 0.38, 0.55), t.m("MULTIPLY", rust, 0.4), t.m("MULTIPLY", bare, -0.05))
    p = t.bsdf(col, r, 0.7, t.bump(t.m("SUBTRACT", t.m("MULTIPLY", fine, 0.00012), t.m("MULTIPLY", bare, 0.00005)), 0.8))
    t.put(p.node.inputs["Metallic"], t.rng(rust, 0.0, 0.7, 0.75, 0.05))
    return p


def _zinc(t, c, rough, wear):
    """Zinc-plated: the crystals of the zinc; worn: dull white where it stood wet."""
    v = t.n("ShaderNodeTexVoronoi", Vector=t.own, Scale=150.0)
    k = t.n("ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs[0]
    col = t.scale_col(c, t.m("MULTIPLY", t.rng(k, 0, 1, 0.90, 1.04), t.rng(t.piece, 0, 1, 0.92, 1.05)))
    white = t.times(t.spots(13.0, 0.5, 0.8), 0.15 + 0.7 * wear, t.rusty)
    col = t.mix(white, col, (0.55, 0.56, 0.56))
    cut = t.m("MULTIPLY", t.cuts(0.07, 0.0003, 0.35), t.worn)
    dust = t.dust(0.5)
    r = t.sum(t.rng(k, 0, 1, rough * 0.8, rough * 1.2), t.m("MULTIPLY", white, 0.25), t.m("MULTIPLY", dust, 0.3))
    p = t.bsdf(t.mix(t.m("MULTIPLY", dust, 0.5), col, (0.35, 0.33, 0.30)), r, 1.0, t.bump(t.m("SUBTRACT", t.m("MULTIPLY", t.noise(t.own, 300.0), 0.00003), t.m("MULTIPLY", cut, 0.00004)), 0.7))
    t.put(p.node.inputs["Metallic"], t.rng(white, 0.0, 0.6, 0.95, 0.4))
    return p


def _bright(t, c, rough, wear):
    """Chrome or polished metal; worn: finger marks and hair-fine scratches in the shine."""
    marks = t.m("MULTIPLY", t.spots(38.0, 0.48, 0.66), t.dirty)
    fine = t.m("MULTIPLY", t.most(t.cuts(0.02, 0.00014, 0.6), t.cuts(0.008, 0.00009, 0.6)), t.worn)
    r = t.sum(t.rng(marks, 0.0, 1.0, rough * 0.7, rough + 0.16), t.m("MULTIPLY", fine, 0.2), t.times(t.edge, 0.05 + 0.1 * wear, t.worn))
    return t.bsdf(t.scale_col(c, t.rng(t.piece, 0, 1, 0.9, 1.0)), r, 1.0, t.bump(t.m("MULTIPLY", fine, -0.00001), 0.5))


def _grain(t, c, old=0.0, knots=1.0):
    """Sawn wood along x: (colour, relief) – year rings, fibres, knots; faded: ``old`` of the grey of weather."""
    wander = t.noise(t.stretch(1.6, 7.0), 1.0, 3.0, 0.5)
    knot = t.n("ShaderNodeTexVoronoi", Vector=t.stretch(2.6, 8.5), Scale=1.0).outputs["Distance"]
    near = t.rng(knot, 0.10, 0.45, 1.0, 0.0, smooth=True)
    sep = t.n("ShaderNodeSeparateXYZ", Vector=t.own)
    across = t.m("ADD", sep.outputs[1], t.m("MULTIPLY", sep.outputs[2], 0.6))
    ring = t.m("SINE", t.sum(t.m("MULTIPLY", across, 330.0), t.m("MULTIPLY", wander, 26.0), t.m("MULTIPLY", near, 9.0 * knots)))
    late = t.rng(ring, -0.3, 1.0, 0.0, 1.0)
    fibre = t.noise(t.stretch(9.0, 700.0), 1.0, 3.0, 0.65)
    tone = t.m("MULTIPLY", t.rng(t.piece, 0, 1, t.rng(t.faded, 0, 1, 0.90, 0.78), t.rng(t.faded, 0, 1, 1.07, 1.14)), t.rng(fibre, 0.3, 0.7, 0.88, 1.08))
    col = t.mix(t.m("MULTIPLY", late, 0.55), t.scale_col(c, tone), t.scale_col(tuple(x * k for x, k in zip(c, (0.60, 0.48, 0.38))), tone))
    if knots:
        col = t.mix(t.rng(knot, 0.055, 0.10, 0.85 * knots, 0.0), col, (0.075, 0.032, 0.014))
    if old:
        grey = t.times(t.rng(t.noise(t.own, 5.0, 5.0, 0.65), 0.3, 0.65), old, t.rng(t.faded, 0.0, 0.32))
        col = t.mix(grey, col, t.scale_col((0.20, 0.175, 0.15), tone))
        col = t.mix(t.times(t.spots(16.0, 0.58, 0.72), 0.6 * old, t.dirty), col, (0.05, 0.036, 0.026))
    return col, t.m("ADD", t.m("MULTIPLY", late, 0.00015), t.m("MULTIPLY", fibre, 0.0003)), fibre


FRESH = (0.42, 0.25, 0.115)                    # what old wood was when it left the saw (linear)


def _wood(t, c, rough, wear):
    old = 0.0 if wear < 0.2 else 0.35 + wear
    if old > 0.8:                                                        # (its colour is that of years: fresh at 0)
        c = tuple(0.8 * a + 0.2 * b for a, b in zip(FRESH, c))
    col, high, fibre = _grain(t, c, old, 1.0)
    soil = t.times(t.edge, t.rng(t.noise(t.own, 60.0, 4.0, 0.7), 0.4, 0.65, 0.0, 0.25 + 0.5 * wear), t.dirty)
    col = t.mix(soil, col, (0.075, 0.052, 0.035))
    cut = t.m("MULTIPLY", t.most(t.cuts(0.09, 0.0007, 0.5), t.cuts(0.04, 0.0004, 0.4)), t.worn)
    col = t.mix(t.m("MULTIPLY", cut, 0.45), col, (0.10, 0.065, 0.04))
    return t.bsdf(col, t.rng(fibre, 0.3, 0.7, rough * 0.9, min(1.0, rough * 1.15)), 0.0, t.bump(t.m("SUBTRACT", high, t.m("MULTIPLY", cut, 0.0005)), 0.9))


def _bench(t, c, rough, wear):
    """An oiled beech top; worked on: cuts, saw marks, drill points, burn rings, oil, glue and paint."""
    col, high, fibre = _grain(t, c, 0.0, 0.0)
    col = t.mix(t.times(t.rng(t.noise(t.own, 0.8, 2.0), 0.3, 0.7), 0.18, t.dirty), col, (0.17, 0.10, 0.055))
    long, short, hair = t.cuts(0.21, 0.0008, 0.45), t.cuts(0.07, 0.0005, 0.4), t.cuts(0.024, 0.00028, 0.45)
    cut = t.m("MULTIPLY", t.most(long, short, t.m("MULTIPLY", hair, 0.6)), t.worn)
    col = t.mix(t.m("MULTIPLY", cut, 0.65), col, (0.055, 0.034, 0.022))
    col = t.mix(t.times(t.cuts(0.13, 0.0018, 0.5), 0.6, t.worn), col, tuple(min(1.0, x * 1.5) for x in c))
    v = t.n("ShaderNodeTexVoronoi", _voronoi_dimensions="2D", Vector=t.place, Scale=4.6)
    pick = t.n("ShaderNodeSeparateColor", Color=v.outputs["Color"])
    dist = t.m("DIVIDE", v.outputs["Distance"], 4.6)
    oil = t.m("MULTIPLY", t.rng(t.m("ADD", dist, t.m("MULTIPLY", t.noise(t.own, 28.0, 4.0, 0.6), 0.05)), 0.055, 0.075, 1.0, 0.0, smooth=True), t.m("GREATER_THAN", pick.outputs[0], 0.74))
    up = t.m("GREATER_THAN", t.n("ShaderNodeSeparateXYZ", Vector=t.n("ShaderNodeNewGeometry").outputs["Normal"]).outputs["Z"], 0.7)
    oil = t.times(oil, up, t.greasy)                                     # (it stands on the top, not on its front edge)
    col = t.mix(t.m("MULTIPLY", oil, t.rng(pick.outputs[1], 0, 1, 0.2, 0.6)), col, (0.040, 0.025, 0.017))
    ring = t.m("MULTIPLY", t.rng(t.m("ABSOLUTE", t.m("SUBTRACT", dist, 0.037)), 0.0012, 0.0035, 1.0, 0.0), t.m("MULTIPLY", up, t.m("LESS_THAN", pick.outputs[0], 0.12)))
    col = t.mix(t.times(ring, 0.6, t.dirty), col, (0.05, 0.03, 0.02))
    w = t.n("ShaderNodeTexVoronoi", _voronoi_dimensions="2D", Vector=t.own, Scale=26.0)
    wp = t.n("ShaderNodeSeparateColor", Color=w.outputs["Color"])
    dent = t.times(t.rng(w.outputs["Distance"], 0.03, 0.09, 1.0, 0.0), t.m("GREATER_THAN", wp.outputs[0], 0.80), t.worn)
    col = t.mix(t.m("MULTIPLY", dent, 0.8), col, (0.035, 0.022, 0.015))
    drip = t.times(t.rng(t.m("ADD", w.outputs["Distance"], t.m("MULTIPLY", t.noise(t.own, 120.0), 0.12)), 0.12, 0.15, 1.0, 0.0), t.m("LESS_THAN", wp.outputs[1], 0.03), t.dirty)
    col = t.mix(drip, col, t.mix(t.m("GREATER_THAN", wp.outputs[2], 0.5), (0.60, 0.58, 0.52), (0.05, 0.13, 0.30)))
    grime = t.times(t.edge, t.rng(t.noise(t.own, 22.0, 4.0), 0.35, 0.65, 0.05, 0.45), t.dirty)
    col = t.mix(grime, col, (0.045, 0.030, 0.020))
    r = t.sum(t.rng(fibre, 0.3, 0.7, rough * 0.85, rough * 1.1), t.m("MULTIPLY", oil, -0.18), t.m("MULTIPLY", cut, 0.2),
              t.m("MULTIPLY", t.rng(t.noise(t.own, 8.0, 3.0), 0.3, 0.7, -0.1, 0.1), t.rng(t.worn, 0, 1, 0.2, 1.0)))
    deep = t.sum(t.m("MULTIPLY", cut, 0.0007), t.m("MULTIPLY", dent, 0.0010), t.m("MULTIPLY", drip, -0.0005))
    return t.bsdf(col, r, 0.0, t.bump(t.m("SUBTRACT", t.m("MULTIPLY", high, 0.6), deep), 0.9))


def _card(t, c, rough, wear):
    """Corrugated board: its flutes under the paper, fibres; worn: rubbed edges, dents, dirt."""
    x = t.n("ShaderNodeSeparateXYZ", Vector=t.own).outputs[0]
    flute = t.m("SINE", t.m("MULTIPLY", x, 2 * math.pi / 0.0072))
    fleck, soft = t.noise(t.stretch(260.0, 620.0), 1.0, 3.0, 0.7), t.noise(t.own, 6.0, 4.0, 0.6)
    tone = t.m("MULTIPLY", t.rng(t.piece, 0, 1, 0.88, 1.08), t.m("MULTIPLY", t.rng(fleck, 0.3, 0.7, 0.92, 1.06), t.rng(soft, 0.3, 0.7, 0.95, 1.04)))
    col, r = t.fade(t.mix(t.rng(flute, -1, 1, 0.0, 0.10), t.scale_col(c, tone), t.scale_col(tuple(v * 0.7 for v in c), tone)), rough, 0.5)
    rub = t.times(t.edge, t.rng(t.noise(t.own, 90.0, 4.0, 0.7), 0.42, 0.6, 0.0, 0.7), t.worn)
    col = t.mix(rub, col, tuple(min(1.0, v * 1.45) for v in c))
    col = t.mix(t.times(t.spots(8.0, 0.50, 0.75), 0.42, t.dirty), col, (0.13, 0.09, 0.06))
    high = t.sum(t.m("MULTIPLY", flute, 0.00005), t.times(soft, 0.004, t.rng(t.worn, 0, 1, 0.3, 1.0)), t.m("MULTIPLY", fleck, 0.00006), t.times(t.cuts(0.12, 0.0016, 0.45), -0.0004, t.worn))
    return t.bsdf(col, r, 0.0, t.bump(high, 0.7))


def _tape(t, c, rough, wear):
    crease = t.noise(t.stretch(40.0, 260.0), 1.0, 4.0, 0.7)
    col = t.scale_col(c, t.rng(crease, 0.3, 0.7, 0.8, 1.12))
    air = t.m("MULTIPLY", t.spots(70.0, 0.55, 0.68), t.rng(t.worn, 0, 1, 0.3, 1.0))
    return t.bsdf(t.mix(t.m("MULTIPLY", air, 0.35), col, tuple(min(1.0, v * 1.7) for v in c)), rough, 0.0, t.bump(crease, 0.6, 0.0006))


def _paper(t, c, rough, wear):
    soil = t.times(t.spots(28.0, 0.52, 0.8), 0.22, t.dirty)
    col = t.mix(soil, t.scale_col(c, t.rng(t.piece, 0, 1, 0.92, 1.0)), (0.32, 0.27, 0.20))
    col = t.mix(t.m("MULTIPLY", t.faded, 0.18), col, (0.62, 0.52, 0.34))
    col = t.mix(t.times(t.edge, 0.2, t.dirty), col, (0.4, 0.35, 0.28))
    return t.bsdf(col, rough, 0.0, t.bump(t.m("MULTIPLY", t.noise(t.own, 14.0, 5.0, 0.6), t.rng(t.worn, 0, 1, 0.35, 1.0)), 0.5, 0.003))


def _plastic(t, c, rough, wear):
    """Moulded plastic: a fine grain; worn: whitened scuffs, dirt that stays in it."""
    c = _calm(c)
    grain, soft = t.noise(t.own, 900.0, 2.0, 0.5), t.noise(t.own, 11.0, 4.0, 0.6)
    col, r = t.fade(t.scale_col(c, t.m("MULTIPLY", t.rng(t.piece, 0, 1, 0.90, 1.06), t.rng(soft, 0.3, 0.7, 0.95, 1.03))), rough)
    scuff = t.sum(t.m("MULTIPLY", t.cuts(0.045, 0.0004, 0.6), 0.35), t.m("MULTIPLY", t.edge, t.rng(t.noise(t.own, 80.0, 4.0, 0.7), 0.45, 0.65, 0.0, 0.32)))
    scuff = t.m("MULTIPLY", scuff, t.worn)
    col = t.mix(scuff, col, tuple(0.6 * v + 0.05 + 0.25 * max(c) for v in c))
    if max(c) > 0.5 and min(c) > 0.4:                                    # white: every hand and pen shows, as on a desk top
        col, r = t.soil(col, r, 0.40)
        col = t.mix(t.times(t.most(t.cuts(0.11, 0.0006, 0.5), t.cuts(0.04, 0.0004, 0.4)), 0.4, t.worn), col, (0.20, 0.19, 0.18))
    dust = t.dust(0.10 + 0.6 * wear)
    col = t.mix(dust, col, (0.32, 0.29, 0.25))
    r = t.sum(r, t.m("MULTIPLY", t.rng(soft, 0.3, 0.7, -0.15 * rough, 0.2 * rough), t.rng(t.dirty, 0, 1, 0.3, 1.0)), t.m("MULTIPLY", dust, 0.3))
    return t.bsdf(col, r, 0.0, t.bump(t.m("SUBTRACT", t.m("MULTIPLY", grain, 0.00004), t.m("MULTIPLY", scuff, 0.00006)), 0.8))


def _rubber(t, c, rough, wear):
    soft = t.noise(t.own, 35.0, 5.0, 0.7)
    col = t.mix(t.m("MULTIPLY", t.rng(soft, 0.45, 0.75, 0.0, 0.5), t.dirty), c, (0.12, 0.11, 0.10))
    col = t.mix(t.dust(0.5), col, (0.26, 0.24, 0.21))
    return t.bsdf(col, t.rng(t.faded, 0, 0.6, rough * 0.8, rough), 0.0, t.bump(t.noise(t.own, 500.0, 3.0, 0.6), 0.6, 0.0002))


def _cloth(t, c, rough, wear):
    """Woven: warp and weft, creases; worn: soiled and pale."""
    p = t.n("ShaderNodeSeparateXYZ", Vector=t.own)
    f = 2 * math.pi / 0.0021
    a, b = t.m("SINE", t.m("MULTIPLY", p.outputs[0], f)), t.m("SINE", t.m("MULTIPLY", p.outputs[1], f))
    weave = t.m("MULTIPLY", a, b)
    soft = t.noise(t.own, 7.0, 5.0, 0.62)
    col = t.scale_col(c, t.m("MULTIPLY", t.rng(weave, -1, 1, 0.80, 1.06), t.m("MULTIPLY", t.rng(soft, 0.3, 0.7, 0.90, 1.06), t.rng(t.piece, 0, 1, 0.92, 1.04))))
    col, r = t.fade(col, rough, 0.7)
    col = t.mix(t.times(t.spots(12.0, 0.56, 0.75), 0.15 + 0.5 * wear, t.dirty), col, (0.16, 0.13, 0.10))
    return t.bsdf(col, r, 0.0, t.bump(t.sum(t.m("MULTIPLY", weave, 0.00018), t.m("MULTIPLY", soft, 0.006)), 0.8), Sheen_Weight=0.15)


def _film(t, c, rough, wear):
    """Stretch film: tight wrinkles, many clear layers."""
    a, b = t.noise(t.stretch(9.0, 130.0), 1.0, 4.0, 0.7), t.noise(t.own, 22.0, 5.0, 0.7)
    h = t.m("ADD", t.m("MULTIPLY", a, 0.0035), t.m("MULTIPLY", b, 0.002))
    shine = t.bsdf(c, rough * 0.7, 0.0, t.bump(h, 0.9))
    clear = t.n("ShaderNodeBsdfTransparent").outputs[0]
    return t.mix_shader(t.rng(a, 0.35, 0.7, 0.10, 0.42), clear, shine)


def _curtain(t, c, rough, wear):
    through = t.n("ShaderNodeBsdfTransparent", Color=tuple(min(1.0, x * 1.05 + 0.01) for x in c)).outputs[0]
    glow = t.n("ShaderNodeBsdfTranslucent", Color=c).outputs[0]
    spatter = t.times(t.rng(t.n("ShaderNodeTexVoronoi", Vector=t.own, Scale=60.0).outputs["Distance"], 0.10, 0.22, 1.0, 0.0), t.spots(5.0, 0.42, 0.55), t.dirty)
    haze = t.times(t.rng(t.noise(t.own, 3.0, 5.0, 0.65), 0.25, 0.80), 0.16, t.dusty)
    skin = t.bsdf(t.mix(spatter, t.mix(haze, c, (0.33, 0.30, 0.26)), (0.02, 0.015, 0.012)), t.rng(t.noise(t.own, 9.0, 4.0), 0.3, 0.7, rough * 0.7, t.rng(t.dirty, 0, 1, rough * 0.9, rough * 1.6)), 0.0, t.bump(t.noise(t.own, 5.0, 3.0), 0.5, 0.006))
    solid = t.m("MAXIMUM", spatter, t.m("ADD", 0.55, t.m("MULTIPLY", haze, 0.6)))
    return t.mix_shader(solid, through, t.mix_shader(t.m("MAXIMUM", spatter, t.m("ADD", 0.5, haze)), glow, skin))


def _screen(t, c, rough, wear):
    p = t.bsdf(c, rough)
    t.put(p.node.inputs["Emission Color"], c)
    p.node.inputs["Emission Strength"].default_value = 0.9
    return p


def _tank(t, c, rough, wear):
    """Blown white plastic, the light goes into it."""
    soft = t.noise(t.own, 8.0, 4.0, 0.6)
    col = t.scale_col(c, t.rng(soft, 0.3, 0.7, 0.94, 1.03))
    col = t.mix(t.m("MULTIPLY", t.faded, 0.25), col, (0.72, 0.62, 0.38))
    col = t.mix(t.times(t.cuts(0.09, 0.0006, 0.5), 0.3, t.worn), col, (0.45, 0.44, 0.40))
    col = t.mix(t.dust(0.35), col, (0.42, 0.38, 0.32))
    return t.bsdf(col, rough, 0.0, t.bump(t.noise(t.own, 45.0, 4.0), 0.5, 0.0009), Subsurface_Weight=0.35, Subsurface_Scale=0.02)


def _plain(t, c, rough, wear):
    col = t.scale_col(c, t.rng(t.noise(t.own, 60.0, 4.0, 0.7), 0.3, 0.7, t.rng(t.worn, 0, 1, 0.97, 0.85), 1.1))
    if not wear:                                                         # (ink, a dark gap)
        return t.bsdf(col, rough)
    col, r = t.soil(col, rough, 0.45)                                    # a desk top, a painted mark
    cut = t.m("MULTIPLY", t.most(t.cuts(0.11, 0.0005, 0.5), t.cuts(0.04, 0.0003, 0.4)), t.worn)
    col = t.mix(t.m("MULTIPLY", cut, 0.45), col, tuple(0.35 * x for x in c))
    col = t.mix(t.times(t.edge, 0.4, t.worn), col, (0.20, 0.17, 0.14))
    return t.bsdf(col, r, 0.0, t.bump(cut, 0.6, -0.0002))


def _weld(t, c, rough, wear):
    heat = t.noise(t.own, 35.0, 3.0)
    col = t.mix(t.rng(heat, 0.35, 0.65), (0.23, 0.215, 0.20), (0.33, 0.27, 0.20))
    return t.bsdf(col, 0.42, 0.85, t.bump(t.noise(t.own, 500.0), 0.6, 0.0002))


def _chipboard(t, c, rough, wear):
    v = t.n("ShaderNodeTexVoronoi", Vector=t.stretch(130.0, 420.0), Scale=1.0)
    k = t.n("ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs[0]
    col = t.scale_col(c, t.m("MULTIPLY", t.rng(k, 0, 1, 0.55, 1.2), t.rng(t.piece, 0, 1, 0.85, 1.1)))
    col = t.mix(t.times(t.rng(t.noise(t.own, 5.0, 5.0, 0.65), 0.3, 0.65), 0.7, t.rng(t.faded, 0.0, 0.32)), col, t.scale_col((0.20, 0.175, 0.15), t.rng(k, 0, 1, 0.55, 1.2)))
    col, r = t.soil(col, rough, 0.6)
    return t.bsdf(col, r, 0.0, t.bump(v.outputs["Distance"], 0.7, 0.0008))


HOW = {"paint": _paint, "metal": _metal, "mill": _mill, "zinc": _zinc, "bright": _bright, "wood": _wood, "bench": _bench, "card": _card,
       "tape": _tape, "paper": _paper, "plastic": _plastic, "rubber": _rubber, "cloth": _cloth, "film": _film, "curtain": _curtain,
       "glow": _screen, "tank": _tank, "plain": _plain, "weld": _weld, "chipboard": _chipboard}


def material(name: str, how: str, colour: tuple, rough: float, wear: float, prop: bool = False):
    """The material ``name`` made as ``how`` (``HOW``), ``colour`` linear; made once per project."""
    stamp = f"{MAT_VERSION} {how} {colour} {rough} {wear}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.library is None and mat.get(STAMP) == stamp:
        return mat
    if mat is None or mat.library is not None:
        mat = bpy.data.materials.new(name)
    t = _Look(mat, prop)
    t.out(HOW[how](t, tuple(colour), rough, wear))
    mat.diffuse_color = (*colour, 0.45 if how in ("film", "curtain") else 1.0)
    mat[STAMP] = stamp
    return mat
