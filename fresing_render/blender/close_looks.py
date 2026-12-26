"""Materials for Close-up forms (task 0918): what paint, zinc, steel and rubber show at arm's length. No pictures: noise on the
thing's own coordinates (metres), shifted per copy (*Object Info → Random*), so no two copies look alike.

``paint(name, colour)`` … give a new material each time; ``blender/close_up`` takes it out with the form. They read the
point attribute ``fr_wear`` (``wear``): paint chips where it is + 1, dirt stays where it is − 1."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import gear_hardware as HW
from . import surroundings as sur

WEAR = "fr_wear"
MADE = "FR close-up "
STEEL = (0.42, 0.41, 0.40)
RUST = (0.115, 0.043, 0.018)
PRIMER = (0.19, 0.19, 0.185)
DUST = (0.33, 0.30, 0.26)


def wear(me, _m, rows) -> None:
    """The kit's ``attrs["wear"]`` onto the mesh (``rows`` = its pieces in the mesh's order)."""
    if not all("wear" in p.attrs for _k, p in rows):
        return
    a = me.attributes.new(WEAR, "FLOAT", "POINT")
    a.data.foreach_set("value", np.concatenate([p.attrs["wear"] for _k, p in rows]).astype(np.float32))


class _Tree(sur._NT):
    def __init__(self, mat):
        super().__init__(mat)
        own = self.node("ShaderNodeTexCoord").outputs["Object"]
        luck = self.node("ShaderNodeVectorMath", _operation="MULTIPLY_ADD")          # each copy looks at another place of it
        self.link(self.node("ShaderNodeObjectInfo").outputs["Random"], luck.inputs[0])
        luck.inputs[1].default_value = (7.3, -5.1, 3.7)
        self.link(own, luck.inputs[2])
        self.co = luck.outputs[0]
        w = self.node("ShaderNodeAttribute", _attribute_name=WEAR, _attribute_type="GEOMETRY").outputs["Fac"]
        self.edge = self.math("MAXIMUM", w, 0.0)
        self.crease = self.math("MAXIMUM", self.math("MULTIPLY", w, -1.0), 0.0)

    def math(self, op, a, b=None, c=None):
        n = self.node("ShaderNodeMath", _operation=op)
        for i, v in enumerate((a, b, c)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, n.inputs[i])
            elif v is not None:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def noise(self, scale, detail=2.0, rough=0.5, shift=0.0, vec=None):
        """0 … 1, about 0.5; ``shift`` is only a reminder that each scale is its own (3D noise: half the time of 4D)."""
        n = self.node("ShaderNodeTexNoise", Scale=scale, Detail=detail, Roughness=rough)
        self.link(self.co if vec is None else vec, n.inputs["Vector"])
        return n.outputs["Fac"]

    def step(self, x, lo, hi, a=0.0, b=1.0):
        n = self.node("ShaderNodeMapRange", _interpolation_type="SMOOTHSTEP", Value=x, **{"From Min": lo, "From Max": hi, "To Min": a, "To Max": b})
        return n.outputs["Result"]

    def mix(self, fac, a, b):
        return sur._mix_color(self, fac, a, b)

    def blend(self, fac, a, b):
        """The number ``a`` where fac 0, ``b`` where 1."""
        n = self.node("ShaderNodeMix", _data_type="FLOAT", Factor=fac)
        for i, v in ((2, a), (3, b)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def scratches(self, scale, many=0.5, shift=0.0):
        """1 on hair-fine lines that run any way and stop."""
        bent = self.node("ShaderNodeTexNoise", Scale=scale * 0.45, Detail=1.0)
        self.link(self.co, bent.inputs["Vector"])
        v = self.node("ShaderNodeVectorMath", _operation="MULTIPLY_ADD")
        self.link(bent.outputs["Color"], v.inputs[0])
        v.inputs[1].default_value = (1.6 / scale,) * 3
        self.link(self.co, v.inputs[2])
        n = self.node("ShaderNodeTexVoronoi", _feature="DISTANCE_TO_EDGE", Scale=scale)
        self.link(v.outputs[0], n.inputs["Vector"])
        line = self.step(n.outputs["Distance"], 0.0, 0.0045, 1.0, 0.0)
        return self.math("MULTIPLY", line, self.step(self.noise(scale * 1.3, 2.0, 0.6, shift + 3.0), 0.66 - 0.2 * many, 0.72 - 0.2 * many))

    def up(self):
        """1 on what looks up (dust lies there)."""
        n = self.node("ShaderNodeNewGeometry").outputs["Normal"]
        z = self.node("ShaderNodeSeparateXYZ", Vector=n).outputs["Z"]
        return self.step(z, 0.55, 0.98)

    def bumps(self, rows):
        """``rows`` = [(height 0 … 1, metres)] in ONE bump node (each node works everything before it out three times)."""
        most = max(m for _h, m in rows)
        whole = None
        for h, m in rows:
            q = self.math("MULTIPLY", h, m / most)
            whole = q if whole is None else self.math("ADD", whole, q)
        return self.bump(whole, most)

    def bump(self, height, metres):
        """``height`` 0 … 1 is ``metres`` high."""
        b = self.node("ShaderNodeBump", Strength=1.0, Distance=metres, Height=height)
        return b.outputs["Normal"]

    def end(self, colour, rough, metal, normal, **more):
        p = self.node("ShaderNodeBsdfPrincipled", **{"Base Color": colour if isinstance(colour, bpy.types.NodeSocket) else (*colour[:3], 1.0),
                                                     "Roughness": rough, "Metallic": metal})
        self.link(normal, p.inputs["Normal"])
        for k, v in more.items():
            self.set(p, k.replace("_", " "), v)
        self.link(p.outputs["BSDF"], self.node("ShaderNodeOutputMaterial").inputs["Surface"])


def _new(name: str):
    m = bpy.data.materials.new(MADE + name)
    return m, _Tree(m)


def paint(name: str, colour, rough: float = 0.32, size: float = 1.0, use: float = 0.5, coat: float = 0.0, forged: float = 0.0,
          bright: float = 0.6):
    """Painted steel. ``size``: how large its chips and dirt are (1: a cabinet, 0.4: a shackle); ``use`` 0 … 1 how worn;
    ``forged``: the hammered skin under the paint (0: smooth sheet with the paint's orange peel); ``bright``: how much of the
    bare steel is still bright."""
    m, t = _new(name)
    k = 1.0 / size
    broad, middle, fine = t.noise(5 * k, 3, 0.55), t.noise(42 * k, 4, 0.6, 5.0), t.noise(230 * k, 3, 0.6, 9.0)
    # chips: along the edges, where the noise says so, and a few anywhere
    x = t.math("ADD", t.math("MULTIPLY", t.edge, 0.27 + 0.13 * use), t.math("ADD", t.math("MULTIPLY", middle, 0.72), t.math("MULTIPLY", fine, 0.30)))
    at = 0.99 - 0.11 * use
    chip, ring = t.step(x, at, at + 0.012), t.step(x, at - 0.028, at - 0.018)
    # the paint: a little uneven, scratched, handled
    c = tuple(colour[:3])
    skin = t.mix(t.step(broad, 0.3, 0.7), tuple(q * 0.90 for q in c), tuple(min(1.0, q * 1.06 + 0.004) for q in c))
    lines = t.math("MAXIMUM", t.scratches(9 * k, use), t.scratches(26 * k, use, 20.0))
    pale = tuple(min(1.0, 0.55 * q + 0.25) for q in c)
    skin = t.mix(t.math("MULTIPLY", lines, 0.45), skin, pale)
    grime = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, t.math("MULTIPLY", t.noise(17 * k, 4, 0.65, 13.0), 0.7)), 0.55, 1.15), 0.55)
    skin = t.mix(grime, skin, tuple(0.35 * q + 0.012 for q in c))
    dust = t.math("MULTIPLY", t.up(), t.step(t.noise(24 * k, 5, 0.7, 17.0), 0.35, 0.8, 0.02, 0.30))
    skin = t.mix(dust, skin, DUST)
    rusty = t.step(t.noise(60 * k, 4, 0.6, 21.0), 0.38 + 0.25 * bright, 0.52 + 0.25 * bright)
    bare = t.mix(rusty, STEEL, t.mix(fine, RUST, tuple(q * 2.6 for q in RUST)))
    colour_ = t.mix(chip, t.mix(ring, skin, PRIMER), bare)
    hands = t.step(t.noise(13 * k, 4, 0.7, 25.0), 0.3, 0.75, 0.78, 1.45)
    r = t.math("MULTIPLY", hands, rough)
    r = t.math("ADD", r, t.math("ADD", t.math("MULTIPLY", dust, 0.8), t.math("MULTIPLY", lines, 0.12)))
    r = t.blend(chip, t.blend(ring, r, 0.6), t.blend(rusty, 0.36, 0.85))
    metal = t.math("MULTIPLY", chip, t.math("SUBTRACT", 1.0, rusty))
    high = [(t.noise(620.0, 1.0, 0.5), 0.00004 if not forged else 0.00002),
            (t.math("SUBTRACT", 1.0, t.math("MAXIMUM", t.math("MULTIPLY", ring, 0.5), chip)), 0.00009)]
    if forged:
        high += [(middle, 0.00075 * size * forged), (t.step(fine, 0.30, 0.44), 0.00024 * size * forged)]
    n = t.bumps(high)
    t.end(colour_, r, metal, n, Coat_Weight=coat, Coat_Roughness=0.12)
    return m


def zinc(name: str, size: float = 1.0, dull: float = 0.5, yellow: float = 0.0):
    """Zinc plated steel: pale, cloudy, with white bloom in the corners and rust where an edge lost it."""
    m, t = _new(name)
    k = 1.0 / size
    cloud, fine = t.noise(60 * k, 3, 0.55, 2.0), t.noise(260 * k, 3, 0.6, 6.0)
    lo, hi = (0.60, 0.61, 0.62), (0.66, 0.67, 0.67)
    if yellow:
        lo, hi = (0.40, 0.33, 0.17), (0.62, 0.55, 0.33)
    c = t.mix(t.step(cloud, 0.3, 0.7), lo, hi)
    bloom = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, cloud), 0.95, 1.6), 0.45)
    c = t.mix(bloom, c, (0.52, 0.52, 0.50))
    dirt = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, t.noise(75 * k, 4, 0.7, 11.0)), 0.92, 1.6), 0.7)
    c = t.mix(dirt, c, (0.055, 0.045, 0.036))
    x = t.math("ADD", t.math("MULTIPLY", t.edge, 0.22), t.math("ADD", t.math("MULTIPLY", t.noise(55 * k, 4, 0.65, 15.0), 0.75),
                                                                  t.math("MULTIPLY", fine, 0.25)))
    rust = t.math("MULTIPLY", t.step(x, 0.80, 0.90), 0.85)
    c = t.mix(rust, c, t.mix(fine, RUST, tuple(q * 2.6 for q in RUST)))
    lines = t.scratches(38 * k, 0.6, 19.0)
    r = t.math("ADD", t.step(cloud, 0.25, 0.75, 0.22 + 0.12 * dull, 0.28 + 0.18 * dull), t.math("MULTIPLY", fine, 0.08))
    r = t.blend(t.math("MAXIMUM", t.math("MAXIMUM", rust, bloom), dirt), r, 0.85)
    metal = t.math("SUBTRACT", 1.0, t.math("MAXIMUM", rust, t.math("MULTIPLY", t.math("MAXIMUM", bloom, dirt), 0.8)))
    n = t.bumps([(fine, 0.000016), (t.math("SUBTRACT", 1.0, lines), 0.000012)])
    t.end(c, r, metal, n)
    return m


def steel(name: str, colour=(0.62, 0.62, 0.61), rough: float = 0.24, along: tuple = (1.0, 1.0, 1.0)):
    """Bright metal that is handled: brushed ``along`` one way (a small number = the way the lines run), smudged by hands."""
    m, t = _new(name)
    v = t.node("ShaderNodeVectorMath", _operation="MULTIPLY")
    t.link(t.co, v.inputs[0])
    v.inputs[1].default_value = along
    brush = t.noise(900.0, 3, 0.7, 4.0, v.outputs[0])
    hands, cloud = t.noise(28.0, 5, 0.72, 8.0), t.noise(9.0, 3, 0.5, 12.0)
    c = t.mix(t.step(cloud, 0.3, 0.7), tuple(q * 0.86 for q in colour), colour)
    dirt = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, hands), 0.85, 1.4), 0.7)
    c = t.mix(dirt, c, (0.05, 0.045, 0.04))
    r = t.math("ADD", t.step(hands, 0.35, 0.7, rough * 0.7, rough * 1.75), t.math("MULTIPLY", brush, 0.16))
    lines = t.scratches(30.0, 0.7, 16.0)
    n = t.bump(t.math("SUBTRACT", brush, t.math("MULTIPLY", lines, 1.4)), 0.000007)
    t.end(c, t.blend(dirt, r, 0.8), t.math("SUBTRACT", 1.0, t.math("MULTIPLY", dirt, 0.8)), n)
    return m


def rubber(name: str, colour=(0.022, 0.022, 0.023), rough: float = 0.62, dusty: float = 0.35):
    """Rubber or matt plastic: pale where it is rubbed, dust in it and on it."""
    m, t = _new(name)
    big, fine = t.noise(16.0, 5, 0.7, 3.0), t.noise(420.0, 3, 0.6, 7.0)
    c = t.mix(t.step(big, 0.3, 0.75), colour, tuple(q * 1.9 + 0.006 for q in colour))
    c = t.mix(t.math("MULTIPLY", t.edge, 0.35), c, tuple(q * 2.2 + 0.03 for q in colour))
    dust = t.math("MULTIPLY", t.math("ADD", t.math("MULTIPLY", t.up(), 0.75), t.math("MULTIPLY", t.crease, 0.5)),
                  t.step(t.noise(33.0, 5, 0.75, 14.0), 0.32, 0.8, 0.12, 1.0))
    c = t.mix(t.math("MULTIPLY", dust, dusty), c, DUST)
    r = t.math("ADD", t.step(big, 0.3, 0.7, rough * 0.8, rough * 1.12), t.math("MULTIPLY", dust, 0.2))
    t.end(c, r, 0.0, t.bump(fine, 0.00004))
    return m


def paper(name: str):
    m, t = _new(name)
    big = t.noise(35.0, 5, 0.7, 3.0)
    t.end(t.mix(t.step(big, 0.35, 0.8), (0.70, 0.68, 0.61), (0.52, 0.48, 0.38)), 0.42, 0.0, t.bump(t.noise(500.0, 2, 0.5), 0.00001),
          Coat_Weight=0.6, Coat_Roughness=0.1)
    return m


def prop(look: str):
    """A prop's material by its name in ``core/props_detail.CLOSE``: the colours of its Normal form."""
    if look == "red":
        return paint(look, sur._ral("RAL 3020"), 0.27, 1.0, 0.45, 0.25)
    if look == "grey":
        return paint(look, sur._ral("RAL 7016"), 0.36, 1.0, 0.4)
    if look == "steel":
        return steel(look, (0.80, 0.81, 0.82), 0.26, (0.03, 1.0, 1.0))
    if look == "zinc":
        return zinc(look, 0.8, 0.6)
    if look == "rubber":
        return rubber(look)
    if look == "tyre":
        return rubber(look, (0.035, 0.036, 0.038), 0.55, 0.6)
    if look == "paper":
        return paper(look)
    return rubber(look, (0.012, 0.012, 0.013), 0.5, 0.2)


def painted(mat):
    """The colour of a plainly painted material, or None (metal, a picture, colours from nodes: the user's own look)."""
    if mat is None or mat.node_tree is None:
        return None
    b = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if b is None or b.inputs["Base Color"].is_linked or b.inputs["Metallic"].is_linked or b.inputs["Metallic"].default_value > 0.3:
        return None
    return tuple(b.inputs["Base Color"].default_value)[:3], float(b.inputs["Roughness"].default_value)


def gear(look: int, normal):
    """A piece of lifting gear's material: the user's paint, seen from near. A look of his own that is no plain paint stays."""
    if look == HW.FITTING:
        return zinc("bolt", 0.35, 0.35)
    if look == HW.PLATE:
        return steel("plate", (0.72, 0.73, 0.74), 0.3)
    if look == HW.INK:
        return rubber("letters", (0.015, 0.015, 0.016), 0.45, 0.1)
    got = painted(normal)
    if got is None:
        return normal
    return paint("gear", got[0], min(0.55, got[1] * 1.05), 0.42, 0.75, 0.0, 0.0 if look == HW.WELD else 1.0, 0.75)
