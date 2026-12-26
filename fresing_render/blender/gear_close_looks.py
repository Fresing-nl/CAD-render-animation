"""The Close-up form of spreaders, clamps, hoists and the hook block in Blender (task 0825c, round 2): the mesh of a
``core/gear_close_beams`` shape and its materials. Shader nodes only – no pictures, no scripts, no drivers –, the same in Cycles
and EEVEE.

The paint reads what the shape says per point (``fr_wear``: edge, rubbed, dirt; ``fr_cut``: the way through a cut plate)
and breaks it up with noise in the object's own metres: the edges chip down to primer and steel and rust there, where a
shackle or a chain lies the steel is bright, dust and grease lie in the corners and on what looks up. Nothing repeats.
Two of the same differ by the object's own random number.

**How much** is never in a look (task 0921): ten amounts on the thing that shows the shape (``core.gear_close_beams.WEAR``); ``_numbers`` is
the one place that reads them, to be handed to ``condition.numbers`` of task 0921a. All 0 – also when nobody wrote them – is brand
new: no chip, rust, scratch, stain or dust."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import gear_close_beams as core
from .materials import _Nodes

PREFIX = "FR close "
VERSION = 9                       # raise it when a look changes: the materials are made again
WEAR, CUT = "fr_wear", "fr_cut"
HOW = tuple(f"fr_how_{i}" for i in range(4))       # on the drawn object, three amounts each in the order of core.WEAR
GROUP = PREFIX + "how worn"


def set_wear(ob, how) -> None:
    """``how``: one of ``core.READY`` or the amounts 0 – 1 in the order of ``core.WEAR``. For pictures and tests until 0921a's sliders."""
    all_ = [min(1.0, max(0.0, float(x))) for x in (core.READY[how] if isinstance(how, str) else how)] + [0.0, 0.0]
    for i, name in enumerate(HOW):
        ob[name] = all_[3 * i:3 * i + 3]
    ob.update_tag()


def _numbers():
    """The node group that gives the amounts of the thing that shows the shape: kind Instancer, for a Close-up form is shared (Object
    would give 0 there)."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None:
        return ng
    ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    out = ng.nodes.new("NodeGroupOutput")
    for i, name in enumerate(core.WEAR):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
        if i % 3 == 0:
            a, s = ng.nodes.new("ShaderNodeAttribute"), ng.nodes.new("ShaderNodeSeparateXYZ")
            a.attribute_type, a.attribute_name = "INSTANCER", HOW[i // 3]
            ng.links.new(a.outputs["Vector"], s.inputs[0])
        ng.links.new(s.outputs[i % 3], out.inputs[i])
    return ng
    ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    out = ng.nodes.new("NodeGroupOutput")
    for i, name in enumerate(core.WEAR):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketFloat")
        if i % 3 == 0:
            a, s = ng.nodes.new("ShaderNodeAttribute"), ng.nodes.new("ShaderNodeSeparateXYZ")
            a.attribute_type, a.attribute_name = "OBJECT", HOW[i // 3]
            ng.links.new(a.outputs["Vector"], s.inputs[0])
        ng.links.new(s.outputs[i % 3], out.inputs[i])
    return ng


class _B(_Nodes):
    """``materials._Nodes`` with what a worn surface needs."""

    def mask(self):
        a = self.node("ShaderNodeAttribute", -2100, 500)
        a.attribute_type, a.attribute_name = "GEOMETRY", WEAR
        s = self.node("ShaderNodeSeparateXYZ", -1950, 500)
        self.put(s.inputs[0], a.outputs["Vector"])
        return s.outputs[0], s.outputs[1], s.outputs[2]

    def how(self) -> dict:
        """The amounts of ``core.WEAR``, by name."""
        n = self.node("ShaderNodeGroup", -2400, 800)
        n.node_tree = _numbers()
        return {k: n.outputs[k] for k in core.WEAR}

    def place(self):
        """The object's metres, moved by its own random number (two copies are not worn alike)."""
        o = self.node("ShaderNodeObjectInfo", -2300, 0)
        c = self.node("ShaderNodeCombineXYZ", -2150, 0)
        k = self.math("MULTIPLY", o.outputs["Random"], 37.0, x=-2220, y=-60)
        for i in range(3):
            self.put(c.inputs[i], k)
        return self.vmath("ADD", self.coord(), c.outputs[0], x=-2000, y=0)

    def step(self, v, at, soft, x=0.0, y=0.0):
        """0 below ``at`` – ``soft``, 1 above ``at`` + ``soft``, smooth."""
        n = self.node("ShaderNodeMapRange", x, y)
        n.interpolation_type = "SMOOTHSTEP"
        self.put(n.inputs["Value"], v)
        for k, q in (("From Min", at - soft), ("From Max", at + soft), ("To Min", 0.0), ("To Max", 1.0)):
            n.inputs[k].default_value = q
        return n.outputs["Result"]

    def cells(self, p, scale, x=0.0, y=0.0):
        """(distance to the next point, a random number per cell)."""
        n = self.node("ShaderNodeTexVoronoi", x, y)
        self.put(n.inputs["Vector"], p)
        n.inputs["Scale"].default_value = scale
        s = self.node("ShaderNodeSeparateXYZ", x + 150, y)
        self.put(s.inputs[0], n.outputs["Color"])
        return n.outputs["Distance"], s.outputs[0]

    def stretched(self, p, way, along, across, x=0.0, y=0.0):
        """``p`` with ``along`` per metre along ``way`` and ``across`` per metre square to it (lines along ``way``)."""
        d = self.vmath("DOT_PRODUCT", p, way, x=x, y=y)
        ad = self.vmath("SCALE", way, scale=d, x=x + 100, y=y)
        return self.vmath("SUBTRACT", self.vmath("SCALE", p, scale=across, x=x + 200, y=y),
                          self.vmath("SCALE", ad, scale=across - along, x=x + 200, y=y - 100), x=x + 300, y=y)

    def scratches(self, p, many=0.62, x=-1600.0, y=-1200.0):
        """0 … 1: lines in three ways, here and there: fine ones and the scuffs something heavy left."""
        out = None
        for i, (w, long, thin) in enumerate((((0.83, 0.31, 0.46), 9.0, 1300.0), ((-0.42, 0.55, 0.72), 9.0, 1300.0), ((0.96, 0.12, 0.25), 6.0, 380.0))):
            f = self.noise(self.stretched(p, w, long, thin, x, y - 300 * i), 1.0, 1.0, x=x + 500, y=y - 300 * i)
            here = self.step(self.noise(self.vmath("ADD", p, (7.1 * i, 3.0, 0.0), x=x, y=y - 300 * i - 150), 14.0, 2.0, x=x + 200, y=y - 300 * i - 150),
                             0.60, 0.05, x + 400, y - 300 * i - 150)
            line = self.math("MULTIPLY", self.step(f, many + 0.06, 0.02, x + 650, y - 300 * i), here, x=x + 800, y=y - 300 * i)
            out = line if out is None else self.math("MAXIMUM", out, line, x=x + 950, y=y)
        return out

    def bump(self, height, distance, strength=1.0, normal=None, x=0.0, y=0.0):
        n = self.node("ShaderNodeBump", x, y)
        n.inputs["Strength"].default_value = strength
        n.inputs["Distance"].default_value = distance
        self.put(n.inputs["Height"], height)
        if normal is not None:
            self.put(n.inputs["Normal"], normal)
        return n.outputs["Normal"]


def _lin(c) -> tuple:
    from ..core import ral
    return (*(ral.srgb_to_linear(x) for x in c), 1.0)


def _new(name: str, key: str):
    """(material, is it new) – the same look is the same material; one of an older ``VERSION`` is made again."""
    mat = bpy.data.materials.get(PREFIX + name)
    tag = f"{VERSION}:{key}"
    if mat is not None and mat.get("fr_close") == tag:
        return mat, False
    mat = mat or bpy.data.materials.new(PREFIX + name)
    if mat.node_tree is None:
        mat.use_nodes = True
    mat.node_tree.nodes.clear()
    mat["fr_close"] = tag
    return mat, True


def _out(b: _B, mat, **inputs):
    s = b.node("ShaderNodeBsdfPrincipled", 900, 0)
    for k, v in inputs.items():
        b.put(s.inputs[k.replace("_", " ")], v)
    o = b.node("ShaderNodeOutputMaterial", 1200, 0)
    b.nt.links.new(s.outputs[0], o.inputs["Surface"])
    return mat


def _up(b: _B):
    """0 … 1: how much a face looks up."""
    g = b.node("ShaderNodeNewGeometry", -1500, 1100)
    s = b.node("ShaderNodeSeparateXYZ", -1350, 1100)
    b.put(s.inputs[0], g.outputs["Normal"])
    return b.step(s.outputs[2], 0.80, 0.15, -1200, 1100)


def _weld_ripples(b: _B, deep: float):
    from . import weld_looks as W
    u, v = W._uv(b)
    h, _across = W._ripple_height(b, u, v, 0.0024, 0.9)
    return h, 0.0024 * 0.2 * deep


def paint(name: str, rgb, rough: float = 0.36, cast: bool = False, weld: bool = False, wear: float = 1.0, peel: float = 1.0) -> bpy.types.Material:
    """Painted steel for a close shot, ``rgb`` sRGB: orange peel, chips to primer and steel at the edges, rust in them, bare
    steel where something rubs, dust and grease. ``cast``: the rough skin of a casting under it; ``weld``: a weld's ripples."""
    from . import rust
    mat, new = _new(name, f"paint {rgb} {rough} {cast} {weld} {wear} {peel}")
    if not new:
        return mat
    b = _B(mat.node_tree)
    edge, rub, dirt = b.mask()
    how = b.how()
    p = b.place()
    # chips come early at the edges and spread slowly; what hangs in a hole takes longer to wear it bright
    chips = b.math("MULTIPLY", b.math("POWER", how["edge"], 0.28, x=-2100, y=900), wear, x=-2000, y=900)
    bared = b.math("POWER", how["polish"], 0.55, x=-2100, y=1000)
    big = b.noise(p, 6.0, 4.0, x=-1700, y=900)
    mid = b.noise(p, 55.0, 5.0, x=-1700, y=700)
    fine = b.noise(p, 420.0, 4.0, x=-1700, y=550)
    # how far the paint is gone: flakes along the edges, thick in some places and none in others; where something rubs; a few knocks
    rag = b.math("ADD", b.math("MULTIPLY", mid, 0.70, x=-1500, y=700), b.math("MULTIPLY", fine, 0.40, x=-1500, y=550), x=-1350, y=650)
    patchy = b.noise(b.vmath("ADD", p, (3.7, 1.9, 5.3), x=-1850, y=320), 4.3, 3.0, x=-1700, y=320)
    much = b.step(patchy, 0.55, 0.13, -1500, 320)
    d1, r1 = b.cells(p, 150.0, -1700, -50)
    d2, r2 = b.cells(p, 480.0, -1700, -200)
    flake = b.math("ADD", b.math("MULTIPLY", r1, 0.30, x=-1450, y=-50), b.math("MULTIPLY", r2, 0.16, x=-1450, y=-200), x=-1300, y=-100)
    where = b.math("MULTIPLY", edge, b.math("ADD", b.math("ADD", 0.30, b.math("MULTIPLY", much, 0.30, x=-1400, y=350), x=-1300, y=350), flake, x=-1200, y=300),
                   x=-1100, y=350)
    gone = b.math("ADD", b.math("MULTIPLY", where, chips, x=-1000, y=350), rag, x=-900, y=500)
    gone = b.math("ADD", gone, b.math("MULTIPLY", rub, b.math("MULTIPLY", bared, 0.95, x=-1300, y=450), x=-1200, y=400), x=-1050, y=500)
    d, rnd = b.cells(p, 34.0, -1700, 200)
    knock = b.math("MULTIPLY", b.step(rnd, 0.93, 0.02, -1400, 200), b.math("SUBTRACT", 0.22, b.math("ADD", d, b.math("MULTIPLY", fine, 0.16, x=-1500, y=120), x=-1400, y=120), x=-1300, y=150),
                   x=-1200, y=200)
    gone = b.math("ADD", gone, b.math("MULTIPLY", knock, b.math("MULTIPLY", how["edge"], 5.0 * wear, x=-1200, y=100), x=-1100, y=200), x=-950, y=450)
    some = b.step(b.math("MAXIMUM", how["edge"], how["polish"], x=-1050, y=600), 0.012, 0.010, -950, 600)             # (0 is 0: no chip by chance)
    primer = b.math("MULTIPLY", b.step(gone, 1.20, 0.010, -800, 500), some, x=-700, y=500)
    bare = b.math("MULTIPLY", b.step(gone, 1.255, 0.018, -800, 350), some, x=-700, y=350)
    bright = b.math("MULTIPLY", b.step(b.math("ADD", rub, b.math("MULTIPLY", mid, 0.5, x=-1000, y=0), x=-900, y=0), 0.88, 0.16, -800, 0), some, x=-700, y=0)
    # the paint: never one even colour
    base = _lin(rgb)
    deep = tuple(x * q for x, q in zip(base[:3], (0.80, 0.72, 0.62))) + (1.0,)
    pale = tuple(min(1.0, x * 0.93 + 0.045) for x in base[:3]) + (1.0,)
    tone = b.map(b.math("ADD", b.math("MULTIPLY", big, 0.55, x=-900, y=950), b.math("MULTIPLY", mid, 0.45, x=-900, y=900), x=-800, y=950), 0.40, 0.62, 0.25, 1.0, x=-700, y=900)
    col = b.mix("RGBA", b.math("MULTIPLY", tone, b.math("MULTIPLY", how["fade"], 0.60, x=-800, y=1000), x=-650, y=950), base, pale, x=-550, y=900)
    old = b.math("MULTIPLY", b.math("MAXIMUM", how["fade"], how["dirt"], x=-900, y=750), 0.78, x=-800, y=750)
    col = b.mix("RGBA", b.math("MULTIPLY", b.math("MULTIPLY", b.step(mid, 0.60, 0.12, -700, 800), 0.36, x=-600, y=800), old, x=-500, y=780), col, deep, x=-450, y=850)
    scr = b.math("MULTIPLY", b.scratches(p), how["scrape"], x=-650, y=650)
    g = b.node("ShaderNodeNewGeometry", -1500, 1500)
    z = b.node("ShaderNodeSeparateXYZ", -1350, 1500)
    b.put(z.inputs[0], g.outputs["Normal"])
    side = b.step(b.math("ABSOLUTE", z.outputs[2], x=-1200, y=1500), 0.45, -0.25, -1050, 1500)      # rain runs down what stands upright
    run = b.math("MULTIPLY", side, b.map(b.noise(b.stretched(p, (0.0, 0.0, 1.0), 7.0, 95.0, -1700, 1700), 1.0, 6.0, x=-1100, y=1700), 0.52, 0.76, 0.0, 0.60, x=-950, y=1700), x=-800, y=1600)
    run = b.math("MULTIPLY", run, b.step(b.noise(b.vmath("ADD", p, (1.3, 8.1, 2.2), x=-1100, y=1850), 5.5, 3.0, x=-950, y=1850), 0.53, 0.12, -800, 1850), x=-650, y=1700)
    run = b.math("MULTIPLY", run, b.math("ADD", b.math("MULTIPLY", how["streak"], 0.60, x=-700, y=1600), b.math("MULTIPLY", how["dirt"], 0.40, x=-700, y=1500), x=-600, y=1600), x=-500, y=1650)
    col = b.mix("RGBA", run, col, tuple(x * q for x, q in zip(base[:3], (0.50, 0.42, 0.40))) + (1.0,), x=-400, y=900)
    col = b.mix("RGBA", b.math("MULTIPLY", scr, 0.55, x=-500, y=650), col, tuple(min(1.0, x * 1.15 + 0.08) for x in base[:3]) + (1.0,), x=-350, y=800)
    dust = b.math("MULTIPLY", _up(b), b.map(b.noise(p, 23.0, 9.0, x=-1100, y=1100), 0.40, 0.72, 0.03, 0.42, x=-950, y=1100), x=-800, y=1100)
    dirty = b.math("MULTIPLY", b.math("ADD", dirt, b.math("MULTIPLY", big, 0.25, x=-900, y=1300), x=-800, y=1300, clamp=True),
                   b.map(mid, 0.32, 0.62, 0.15, 0.95, x=-800, y=1400), x=-650, y=1300)
    dirty = b.math("MULTIPLY", b.math("MULTIPLY", dirty, dirt, x=-600, y=1200, clamp=True), how["dirt"], x=-450, y=1200)
    dust = b.math("MULTIPLY", dust, how["dust"], x=-650, y=1100)
    ring = b.math("MULTIPLY", b.math("MULTIPLY", rub, b.math("SUBTRACT", 1.0, rub, x=-900, y=1450), x=-800, y=1500), 3.4, x=-700, y=1450)      # grease is pressed out round it
    smear = b.math("MULTIPLY", b.math("MULTIPLY", ring, b.map(mid, 0.36, 0.60, 0.0, 1.0, x=-800, y=1550), x=-600, y=1450), how["grease"], x=-500, y=1450, clamp=True)
    # the metal under it: rusty in most chips, bright where something lies on it
    rusty = b.mix("RGBA", b.math("MULTIPLY", b.step(fine, 0.47, 0.10, -700, -300), b.math("POWER", how["rust"], 0.6, x=-800, y=-400), x=-600, y=-300), _lin((0.33, 0.32, 0.31)), rust.color(b, 700.0, x=-900, y=-500), x=-500, y=-350)
    metal = b.mix("RGBA", bright, rusty, _lin((0.60, 0.59, 0.57)), x=-350, y=-300)
    col = b.mix("RGBA", primer, col, _lin((0.42, 0.40, 0.38)), x=-100, y=700)
    col = b.mix("RGBA", bare, col, metal, x=50, y=600)
    col = b.mix("RGBA", dirty, col, _lin((0.115, 0.095, 0.075)), x=200, y=600)
    col = b.mix("RGBA", smear, col, _lin((0.075, 0.062, 0.05)), x=270, y=600)
    col = b.mix("RGBA", dust, col, _lin((0.50, 0.46, 0.40)), x=350, y=600)
    patch = b.math("ADD", b.math("MULTIPLY", big, 0.16, x=-300, y=300), b.math("MULTIPLY", mid, 0.26, x=-300, y=380), x=-250, y=300)
    use = b.math("MAXIMUM", how["scrape"], how["fade"], x=-350, y=450)        # new paint is glossy and even
    rg = b.mix("FLOAT", use, rough - 0.09, b.math("ADD", rough - 0.17, patch, x=-200, y=300), x=-150, y=300)
    rg = b.math("ADD", rg, b.math("MULTIPLY", scr, 0.22, x=-300, y=200), x=-100, y=250)
    rg = b.mix("FLOAT", bare, rg, b.mix("FLOAT", bright, b.mix("FLOAT", how["rust"], 0.42, 0.74, x=-300, y=0), 0.30, x=-200, y=100), x=100, y=250)
    rg = b.mix("FLOAT", b.math("MAXIMUM", dust, dirty, x=150, y=400), rg, 0.80, x=250, y=250)
    metallic = b.math("MULTIPLY", bare, b.math("MAXIMUM", b.math("SUBTRACT", 1.0, how["rust"], x=0, y=-20), b.math("ADD", 0.25, b.math("MULTIPLY", bright, 0.75, x=0, y=50), x=50, y=50), x=100, y=50), x=200, y=100)
    wavy = b.noise(p, 15.0, 2.0, x=-700, y=-1150)                   # no plate is quite flat
    # relief: the metal's own skin, the cut edge's drag lines, the paint's step at a chip, its orange peel
    n = b.bump(wavy, 0.0007, 0.6, None, -400, -1150)
    if cast:
        rough_skin = b.math("ADD", b.math("MULTIPLY", b.noise(p, 260.0, 4.0, x=-700, y=-900), 0.6, x=-550, y=-900), b.noise(p, 900.0, 2.0, x=-700, y=-1000), x=-400, y=-900)
        n = b.bump(b.math("MULTIPLY", rough_skin, b.math("SUBTRACT", 1.0, b.math("MULTIPLY", bright, 0.88, x=-500, y=-1050), x=-400, y=-1050), x=-300, y=-950), 0.0006, 0.6, n, -200, -900)
    a = b.node("ShaderNodeAttribute", -2100, -700)
    a.attribute_type, a.attribute_name = "GEOMETRY", CUT
    way = a.outputs["Vector"]
    on = b.vmath("LENGTH", way, x=-1900, y=-800)
    drag = b.noise(b.stretched(p, b.vmath("NORMALIZE", way, x=-1900, y=-700), 26.0, 640.0, -1750, -700), 1.0, 2.0, x=-1300, y=-700)
    n = b.bump(b.math("MULTIPLY", drag, on, x=-1100, y=-700), 0.00045, 0.9, n, 0, -800)
    if weld:
        h, dist = _weld_ripples(b, 1.6)
        n = b.bump(h, dist, 0.9, n, 100, -950)
    n = b.bump(b.math("SUBTRACT", 1.0, primer, x=100, y=-600), 0.00016, 1.0, n, 250, -700)
    grain = b.math("MULTIPLY", b.noise(p, 620.0, 2.0, x=-300, y=-600), b.math("SUBTRACT", 1.0, primer, x=-300, y=-700), x=-100, y=-600)
    n = b.bump(grain, 0.00016 * peel, 0.7, n, 400, -600)
    return _out(b, mat, Base_Color=col, Roughness=rg, Metallic=metallic, Normal=n, Specular_IOR_Level=0.45)


def metal(name: str, rgb, rough: float, spots=(0.60, 0.60, 0.57), spot: float = 0.35, rust_at: float = 0.5, grease: float = 0.6, lines: float = 0.4) -> bpy.types.Material:
    """Bare or plated steel for a close shot: a mottled skin, handling scratches, rust at the edges and in the dirt, grease
    where the shape says dirt, bright where something runs."""
    from . import rust
    mat, new = _new(name, f"metal {rgb} {rough} {spots} {spot} {rust_at} {grease} {lines}")
    if not new:
        return mat
    b = _B(mat.node_tree)
    edge, rub, dirt = b.mask()
    how = b.how()
    aged = b.math("MAXIMUM", how["edge"], how["scrape"], x=-2000, y=900)      # its skin goes dull and blotchy
    rub = b.math("MULTIPLY", rub, how["polish"], x=-1800, y=600)
    p = b.place()
    big = b.noise(p, 24.0, 5.0, x=-1700, y=900)
    fine = b.noise(p, 520.0, 4.0, x=-1700, y=600)
    d, rnd = b.cells(p, 210.0, -1700, 300)
    light = rgb[0] > 0.55                    # zinc and aluminium: satin and bright when new, dull later; steel is black oiled or polished
    first = b.mix("RGBA", aged, _lin(tuple(min(0.92, x * 1.24) for x in rgb)), _lin(rgb), x=-900, y=950) if light else _lin(rgb)
    col = b.mix("RGBA", b.math("MULTIPLY", rnd, b.math("ADD", 0.015 if light else 0.08, b.math("MULTIPLY", aged, 0.50, x=-1000, y=850), x=-950, y=850), x=-900, y=800), first, _lin(tuple(x * 0.80 for x in rgb)), x=-750, y=800)
    white = b.math("MULTIPLY", b.step(b.math("ADD", big, b.math("MULTIPLY", fine, 0.25, x=-1200, y=600), x=-1100, y=650), 0.72, 0.09, -950, 650), spot, x=-800, y=650)
    white = b.math("MULTIPLY", white, how["rust"], x=-700, y=650)
    col = b.mix("RGBA", white, col, _lin(spots), x=-600, y=750)
    r0 = b.math("ADD", b.math("MULTIPLY", edge, 0.16, x=-1200, y=400), b.math("MULTIPLY", dirt, 0.12, x=-1200, y=300), x=-1050, y=350)
    r0 = b.math("ADD", r0, b.math("ADD", b.math("MULTIPLY", big, 0.6, x=-1050, y=250), b.math("MULTIPLY", fine, 0.4, x=-1050, y=150), x=-900, y=250), x=-800, y=350)
    rusty = b.math("MULTIPLY", b.step(b.math("ADD", r0, b.math("MULTIPLY", b.math("SUBTRACT", how["rust"], 1.0, x=-900, y=450), 0.17, x=-800, y=450), x=-700, y=400), 0.80 - 0.18 * rust_at, 0.05, -650, 350), min(1.0, 0.4 + rust_at), x=-500, y=350)
    rusty = b.math("MULTIPLY", rusty, b.math("MULTIPLY", how["rust"], 3.0, x=-600, y=250, clamp=True), x=-450, y=400)
    rusty = b.math("MULTIPLY", rusty, b.math("SUBTRACT", 1.0, rub, x=-500, y=250, clamp=True), x=-350, y=350)
    col = b.mix("RGBA", rusty, col, rust.color(b, 800.0, x=-900, y=-300), x=-200, y=700)
    oily = b.math("MULTIPLY", dirt, b.map(big, 0.30, 0.60, 0.25, 1.0, x=-500, y=100), x=-350, y=100)
    oily = b.math("MULTIPLY", oily, b.math("MULTIPLY", how["grease"], grease, x=-300, y=50), x=-200, y=100, clamp=True)
    col = b.mix("RGBA", oily, col, _lin((0.085, 0.070, 0.055)), x=0, y=650)
    col = b.mix("RGBA", b.math("MULTIPLY", rub, 0.8, x=0, y=500), col, _lin((0.70, 0.69, 0.67)), x=150, y=650)
    dust = b.math("MULTIPLY", b.math("MULTIPLY", _up(b), b.map(b.noise(p, 30.0, 8.0, x=-200, y=1100), 0.38, 0.70, 0.05, 0.60, x=-50, y=1100), x=100, y=1000), how["dust"], x=200, y=950)
    mud = b.math("MULTIPLY", b.math("MULTIPLY", dirt, b.map(big, 0.42, 0.62, 0.0, 0.7, x=-50, y=1250), x=100, y=1250, clamp=True), how["dirt"], x=200, y=1200)
    dust = b.math("MAXIMUM", dust, mud, x=300, y=1000)
    col = b.mix("RGBA", dust, col, _lin((0.40, 0.36, 0.30)), x=300, y=650)
    scr = b.math("MULTIPLY", b.scratches(p, 0.60), how["scrape"], x=-300, y=-150)
    patch = b.math("ADD", b.math("MULTIPLY", big, 0.34, x=-300, y=0), b.math("MULTIPLY", rnd, 0.10, x=-300, y=60), x=-200, y=0)
    rg = b.mix("FLOAT", aged, b.math("ADD", rough + 0.03 if light else rough - 0.12, b.math("MULTIPLY", rnd, 0.03, x=-300, y=120), x=-200, y=120), b.math("ADD", rough - 0.17, patch, x=-150, y=60),
               x=-150, y=0)
    rg = b.math("ADD", rg, b.math("MULTIPLY", scr, 0.18, x=-150, y=-100), x=0, y=0)
    rg = b.mix("FLOAT", rusty, rg, 0.85, x=150, y=0)
    rg = b.mix("FLOAT", b.math("MULTIPLY", rub, 0.7, x=150, y=-120), rg, 0.24, x=300, y=0)
    rg = b.mix("FLOAT", oily, rg, 0.42, x=450, y=0)
    rg = b.mix("FLOAT", dust, rg, 0.85, x=550, y=0)
    met = b.math("MULTIPLY", b.math("SUBTRACT", 1.0, rusty, x=300, y=200), b.math("SUBTRACT", 1.0, b.math("MAXIMUM", b.math("MULTIPLY", oily, 0.8, x=300, y=100), dust, x=350, y=100), x=400, y=100), x=500, y=200)
    if light:
        met = b.math("MULTIPLY", met, b.math("ADD", 0.88, b.math("MULTIPLY", aged, 0.12, x=400, y=350), x=500, y=350), x=600, y=200)
    n = b.bump(b.math("ADD", b.math("MULTIPLY", fine, b.math("ADD", 0.25, b.math("MULTIPLY", aged, 0.75, x=-200, y=-450), x=-100, y=-450), x=0, y=-450), b.math("MULTIPLY", rusty, 0.8, x=0, y=-500), x=100, y=-500), 0.00022, 0.7, b.bump(b.noise(p, 45.0, 3.0, x=0, y=-800), 0.0006, 0.5, None, 100, -800), 250, -500)
    n = b.bump(b.math("MULTIPLY", scr, -1.0, x=100, y=-700), 0.00004, lines, n, 400, -600)
    return _out(b, mat, Base_Color=col, Roughness=rg, Metallic=met, Normal=n)


def soft(name: str, rgb, rough: float, weave: bool = False) -> bpy.types.Material:
    """A rubber or plastic grip, or (``weave``) the coated cloth of a chain bag, with dust and finger marks."""
    mat, new = _new(name, f"soft {rgb} {rough} {weave}")
    if not new:
        return mat
    b = _B(mat.node_tree)
    edge, rub, dirt = b.mask()
    how = b.how()
    p = b.place()
    big = b.noise(p, 18.0, 5.0, x=-1500, y=700)
    fine = b.noise(p, 700.0, 3.0, x=-1500, y=500)
    base = _lin(rgb)
    col = b.mix("RGBA", b.math("MULTIPLY", b.map(big, 0.36, 0.66, 0.1, 0.65, x=-1200, y=700), how["fade"], x=-1100, y=750), base, tuple(x * 1.9 + 0.012 for x in base[:3]) + (1.0,), x=-1000, y=700)
    dusty = b.math("MULTIPLY", b.math("ADD", _up(b), b.math("MULTIPLY", edge, 0.6, x=-900, y=400), x=-800, y=450, clamp=True),
                   b.map(b.noise(p, 40.0, 6.0, x=-1100, y=300), 0.40, 0.70, 0.0, 0.7, x=-900, y=300), x=-650, y=450)
    dusty = b.math("MAXIMUM", b.math("MULTIPLY", dusty, how["dust"], x=-580, y=450), b.math("MULTIPLY", dirt, b.math("MULTIPLY", how["dirt"], 0.6, x=-750, y=250), x=-650, y=300), x=-500, y=400)
    col = b.mix("RGBA", dusty, col, _lin((0.42, 0.39, 0.34)), x=-300, y=650)
    rg = b.math("ADD", rough - 0.08, b.math("MULTIPLY", big, 0.2, x=-500, y=100), x=-350, y=100)
    rg = b.mix("FLOAT", b.math("MULTIPLY", rub, how["polish"], x=-350, y=0), rg, max(0.2, rough - 0.25), x=-200, y=100)
    rg = b.mix("FLOAT", dusty, rg, 0.9, x=-50, y=100)
    if weave:
        s = b.node("ShaderNodeSeparateXYZ", -1500, -200)
        b.put(s.inputs[0], b.coord())
        k = 2 * 3.14159 / 0.0011
        g = b.math("ADD", s.outputs[0], s.outputs[1], x=-1350, y=-150)
        wa = b.math("SINE", b.math("MULTIPLY", g, k, x=-1200, y=-150), x=-1050, y=-150)
        wb = b.math("SINE", b.math("MULTIPLY", s.outputs[2], k, x=-1200, y=-300), x=-1050, y=-300)
        h = b.math("MULTIPLY", wa, wb, x=-900, y=-200)
        fold = b.noise(p, 22.0, 3.0, x=-900, y=-400)
        n = b.bump(fold, 0.010, 0.55, None, -600, -400)
        n = b.bump(h, 0.00022, 0.8, n, -400, -250)
    else:
        n = b.bump(fine, 0.0001, 0.5, None, -400, -250)
    return _out(b, mat, Base_Color=col, Roughness=rg, Normal=n)


def mats(colour=None) -> list:
    """A material for each look of ``core.gear_close_beams`` (made when asked for). ``colour``: the paint's sRGB (None: RAL 1003)."""
    from ..core import ral
    rgb = tuple(colour) if colour is not None else ral.parse_colour("RAL 1003")[1]
    word = "" if colour is None else " %02x%02x%02x" % tuple(int(round(255 * x)) for x in rgb)
    return [lambda: paint("paint" + word, rgb),
            lambda: metal("zinc", (0.60, 0.60, 0.57), 0.40, rust_at=0.62),
            lambda: paint("weld" + word, rgb, weld=True, peel=0.6),
            lambda: metal("plate", (0.74, 0.74, 0.73), 0.34, spot=0.12, rust_at=0.0, grease=0.3, lines=0.7),
            lambda: paint("black paint", (0.045, 0.045, 0.05), 0.40, wear=1.0),
            lambda: metal("steel", (0.50, 0.49, 0.47), 0.33, spot=0.05, rust_at=0.45, grease=0.9),
            lambda: paint("cast paint" + word, rgb, cast=True),
            lambda: soft("grip", (0.045, 0.045, 0.05), 0.55),
            lambda: soft("cloth", (0.05, 0.05, 0.055), 0.62, True),
            lambda: metal("chain", (0.37, 0.365, 0.36), 0.40, spot=0.10, rust_at=0.75, grease=0.35),
            lambda: soft("yarn", (0.62, 0.60, 0.54), 0.8)]


def mesh(name: str, m, M=None, colour=None) -> bpy.types.Mesh:
    """The Blender mesh of a ``core.gear_close_beams`` shape moved by ``M``, with its materials."""
    from ..core import lifting_shapes as SH
    from . import lifting_wrap
    M = np.eye(4) if M is None else np.asarray(M, float)
    used = sorted({int(k) for k in np.unique(m.look)})
    slot = np.zeros(core.LOOKS, np.int32)
    slot[used] = np.arange(len(used))
    plain = SH.Mesh(m.verts, m.tris, {}, {k: m.attrs[k] for k in ("corner", "weld") if k in m.attrs})
    me = lifting_wrap.mesh_of(name, [(1, 0, plain)], M)
    me.polygons.foreach_set("material_index", slot[np.asarray(m.look, int)])
    for key, a in ((WEAR, m.attrs["wear"]), (CUT, m.attrs["cut"] @ M[:3, :3].T)):
        me.attributes.new(key, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.ascontiguousarray(a, np.float32).reshape(-1))
    make = mats(colour)
    for k in used:
        me.materials.append(make[k]())
    return me
