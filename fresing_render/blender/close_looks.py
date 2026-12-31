"""Materials for Close-up forms (task 0918): what paint, zinc, steel and rubber show at arm's length. No pictures: noise on the
thing's own coordinates (metres), shifted per copy (*Object Info → Random*), so no two copies look alike.

``paint(name, colour)`` … give a new material each time; ``blender/close_up`` takes it out with the form. They read the
point attribute ``fr_wear`` (``wear``): paint chips where it is + 1, dirt stays where it is − 1.

**How much** is never in here (the rule of task 0921): every material reads the thing's own numbers, ``core/condition``'s
``USED``, ``EDGE`` and ``RUST`` on the drawn object, through ``_Tree.much`` (``tasks/0921/WEAR-API.md``; once 0921a's
``condition.numbers`` is there it is the one place to change). All 0 or no numbers: brand new, no mark at all."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import condition as CO
from ..core import gear_hardware as HW
from . import condition
from . import surroundings as sur

WEAR = "fr_wear"
MADE = "FR close-up "
STEEL = (0.42, 0.41, 0.40)
RUST = (0.115, 0.043, 0.018)
PRIMER = (0.19, 0.19, 0.185)
DUST = (0.33, 0.30, 0.26)
_WHERE = {"fade": (CO.USED, 0), "dirt": (CO.USED, 1), "dust": (CO.USED, 2), "edge": (CO.EDGE, 0), "scrape": (CO.EDGE, 1),
          "polish": (CO.EDGE, 2), "rust": (CO.RUST, 0), "streak": (CO.RUST, 1), "grease": (CO.RUST, 2)}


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
        self._three: dict = {}

    def much(self, key: str):
        """0 … 1: how much of this kind of wear the thing has (a key of ``core/condition.KEYS``). The form is an instance: its
        numbers stand on the object that shows it."""
        prop, i = _WHERE[key]
        if prop not in self._three:
            a = self.node("ShaderNodeAttribute", _attribute_name=prop, _attribute_type="INSTANCER").outputs["Vector"]
            self._three[prop] = self.node("ShaderNodeSeparateXYZ", Vector=a).outputs
        return self._three[prop][i]

    def some(self, *keys, k: float = 1.0):
        """0 … 1: the largest of these, times ``k``."""
        out = self.much(keys[0])
        for key in keys[1:]:
            out = self.math("MAXIMUM", out, self.much(key))
        return self.math("MINIMUM", self.math("MULTIPLY", out, k), 1.0)

    def math(self, op, a, b=None, c=None):
        n = self.node("ShaderNodeMath", _operation=op)
        for i, v in enumerate((a, b, c)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, n.inputs[i])
            elif v is not None:
                n.inputs[i].default_value = v
        return n.outputs[0]

    def noise(self, scale, detail=2.0, rough=0.5, vec=None):
        """0 … 1, about 0.5. 3D: 4D takes twice the time. Two of one scale are the same: ask once and use it twice."""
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

    def scratches(self, scale, mask, turn=(0.5, 0.35, 0.9)):
        """1 on hair-fine, nearly straight lines (where a stretched noise crosses its middle), only where ``mask`` is high."""
        v = self.node("ShaderNodeMapping")
        self.link(self.co, v.inputs["Vector"])
        v.inputs["Rotation"].default_value = turn
        v.inputs["Scale"].default_value = (1.0, 0.10, 0.22)
        off = self.math("ABSOLUTE", self.math("SUBTRACT", self.noise(scale, 0.0, 0.5, vec=v.outputs[0]), 0.5))
        return self.math("MULTIPLY", self.step(off, 0.0009, 0.0028, 1.0, 0.0), self.step(mask, 0.56, 0.62))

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


def paint(name: str, colour, rough: float = 0.32, size: float = 1.0, coat: float = 0.0, forged: float = 0.0):
    """Painted steel. ``size``: how large its chips and dirt are (1: a cabinet, 0.4: a shackle); ``forged``: the hammered skin
    under the paint (0: smooth sheet with the paint's orange peel)."""
    m, t = _new(name)
    k = 1.0 / size
    broad, middle, fine, dusty = t.noise(5 * k, 1.0), t.noise(42 * k, 3, 0.62), t.noise(230 * k, 1.0), t.noise(19 * k, 3, 0.7)
    # chips: along the edges, where the noise says so, and a few anywhere
    x = t.math("ADD", t.math("MULTIPLY", t.edge, 0.34), t.math("ADD", t.math("MULTIPLY", middle, 0.72), t.math("MULTIPLY", fine, 0.30)))
    x = t.math("ADD", x, t.math("MULTIPLY", t.math("POWER", t.much("edge"), 0.5), 0.40))
    any_ = t.some("edge", k=50.0)
    chip = t.math("MULTIPLY", t.step(x, 1.16, 1.172), any_)
    ring = t.math("MULTIPLY", t.step(x, 1.132, 1.142), any_)
    # the paint: a little uneven, paler with the years, scratched, handled
    c = tuple(colour[:3])
    skin = t.mix(t.step(broad, 0.3, 0.7), tuple(q * 0.97 for q in c), tuple(min(1.0, q * 1.02 + 0.001) for q in c))
    chalk = tuple(0.84 * q + 0.16 * (0.6 * sum(c) / 3 + 0.22) for q in c)
    skin = t.mix(t.math("MULTIPLY", t.much("fade"), t.step(broad, 0.2, 0.8, 0.45, 1.0)), skin, chalk)
    lines = t.math("MULTIPLY", t.scratches(55 * k, dusty), t.some("scrape", k=1.3))
    pale = tuple(min(1.0, 0.55 * q + 0.25) for q in c)
    skin = t.mix(t.math("MULTIPLY", lines, 0.45), skin, pale)
    grime = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, t.math("MULTIPLY", middle, 0.7)), 0.55, 1.15), t.some("dirt", "grease", k=0.75))
    skin = t.mix(grime, skin, tuple(0.35 * q + 0.012 for q in c))
    dust = t.math("MULTIPLY", t.math("MULTIPLY", t.up(), t.step(dusty, 0.35, 0.8, 0.05, 0.60)), t.much("dust"))
    skin = t.mix(dust, skin, DUST)
    at = t.math("SUBTRACT", 1.0, t.math("MULTIPLY", t.much("rust"), 0.55))
    rusty = t.math("MULTIPLY", t.step(t.math("SUBTRACT", fine, at), -0.07, 0.07), t.some("rust", k=50.0))
    bare = t.mix(rusty, STEEL, t.mix(fine, RUST, tuple(q * 2.6 for q in RUST)))
    colour_ = t.mix(chip, t.mix(ring, skin, PRIMER), bare)
    hands = t.blend(t.some("scrape", "dirt", k=1.4), t.step(dusty, 0.3, 0.75, 0.97, 1.05), t.step(dusty, 0.3, 0.75, 0.78, 1.45))
    r = t.math("ADD", t.math("MULTIPLY", hands, rough), t.math("MULTIPLY", t.much("fade"), 0.25))
    r = t.math("ADD", r, t.math("ADD", t.math("MULTIPLY", dust, 0.8), t.math("MULTIPLY", lines, 0.12)))
    r = t.blend(chip, t.blend(ring, r, 0.6), t.blend(rusty, 0.36, 0.85))
    metal = t.math("MULTIPLY", chip, t.math("SUBTRACT", 1.0, rusty))
    high = [(t.noise(620.0, 0.0), 0.00004 if not forged else 0.00002),
            (t.math("SUBTRACT", 1.0, t.math("MAXIMUM", t.math("MULTIPLY", ring, 0.5), chip)), 0.00009)]
    if forged:
        high += [(middle, 0.00075 * size * forged), (t.step(fine, 0.30, 0.44), 0.00024 * size * forged)]
    n = t.bumps(high)
    t.end(colour_, r, metal, n, Coat_Weight=t.math("MULTIPLY", t.math("SUBTRACT", 1.0, t.much("fade")), coat) if coat else 0.0,
          Coat_Roughness=0.12)
    return m


def zinc(name: str, size: float = 1.0, dull: float = 0.5, yellow: float = 0.0):
    """Zinc plated steel: pale and a little cloudy; with wear white bloom in the corners and rust where an edge lost it."""
    m, t = _new(name)
    k = 1.0 / size
    cloud, fine, worn = t.noise(60 * k, 2, 0.55), t.noise(260 * k, 1.0), t.noise(65 * k, 3, 0.68)
    lo, hi = (0.63, 0.64, 0.65), (0.66, 0.67, 0.67)
    if yellow:
        lo, hi = (0.50, 0.42, 0.22), (0.62, 0.55, 0.33)
    c = t.mix(t.step(cloud, 0.3, 0.7), lo, hi)
    bloom = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, cloud), 0.95, 1.6), t.some("fade", "rust", "dirt", k=0.6))
    c = t.mix(bloom, c, (0.52, 0.52, 0.50))
    dirt = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, worn), 0.92, 1.6), t.some("dirt", "grease", k=0.95))
    c = t.mix(dirt, c, (0.055, 0.045, 0.036))
    dust = t.math("MULTIPLY", t.math("MULTIPLY", t.up(), t.step(worn, 0.35, 0.8, 0.05, 0.5)), t.much("dust"))
    c = t.mix(dust, c, DUST)
    x = t.math("ADD", t.math("MULTIPLY", t.edge, 0.22), t.math("ADD", t.math("MULTIPLY", t.math("SUBTRACT", 1.0, worn), 0.75),
                                                                  t.math("MULTIPLY", fine, 0.25)))
    x = t.math("ADD", x, t.math("MULTIPLY", t.much("rust"), 0.20))
    rust = t.math("MULTIPLY", t.step(x, 0.88, 0.98), t.some("rust", k=8.0))
    c = t.mix(rust, c, t.mix(fine, RUST, tuple(q * 2.6 for q in RUST)))
    lines = t.math("MULTIPLY", t.scratches(90 * k, cloud), t.some("scrape", k=1.3))
    r = t.math("ADD", t.step(cloud, 0.25, 0.75, 0.24 + 0.12 * dull, 0.27 + 0.16 * dull), t.math("MULTIPLY", fine, 0.08))
    over = t.math("MAXIMUM", t.math("MAXIMUM", rust, bloom), t.math("MAXIMUM", dirt, dust))
    r = t.math("ADD", t.blend(over, r, 0.85), t.math("MULTIPLY", lines, 0.2))
    t.end(c, r, t.math("SUBTRACT", 1.0, t.math("MAXIMUM", rust, t.math("MULTIPLY", over, 0.8))), t.bump(fine, 0.000016))
    return m


def steel(name: str, colour=(0.62, 0.62, 0.61), rough: float = 0.24, along: tuple = (1.0, 1.0, 1.0)):
    """Bright metal that is handled: brushed ``along`` one way (a small number = the way the lines run); with wear smudged by
    hands, scratched, dirt in its corners."""
    m, t = _new(name)
    v = t.node("ShaderNodeVectorMath", _operation="MULTIPLY")
    t.link(t.co, v.inputs[0])
    v.inputs[1].default_value = along
    brush = t.noise(900.0, 1.0, 0.7, vec=v.outputs[0])
    hands = t.noise(28.0, 4, 0.7)
    used = t.some("scrape", "dirt", "grease", k=1.2)
    dirt = t.math("MULTIPLY", t.step(t.math("ADD", t.crease, hands), 0.85, 1.4), t.some("dirt", "grease", k=0.95))
    c = t.mix(dirt, tuple(colour[:3]), (0.05, 0.045, 0.04))
    rust = t.math("MULTIPLY", t.step(t.math("ADD", hands, t.math("MULTIPLY", t.much("rust"), 0.25)), 0.72, 0.84), t.some("rust", k=8.0))
    c = t.mix(rust, c, tuple(q * 1.6 for q in RUST))
    r = t.blend(used, t.step(hands, 0.3, 0.75, rough * 0.97, rough * 1.05), t.step(hands, 0.3, 0.75, rough * 0.88, rough * 1.35))
    r = t.math("ADD", r, t.math("MULTIPLY", brush, 0.16))
    r = t.math("ADD", r, t.math("MULTIPLY", t.math("MULTIPLY", t.scratches(80.0, hands), t.some("scrape", k=1.3)), 0.25))
    over = t.math("MAXIMUM", dirt, rust)
    t.end(c, t.blend(over, r, 0.8), t.math("SUBTRACT", 1.0, t.math("MULTIPLY", over, 0.85)), t.bump(brush, 0.000007))
    return m


def rubber(name: str, colour=(0.022, 0.022, 0.023), rough: float = 0.62, dusty: float = 0.35):
    """Rubber or matt plastic: black; with wear pale where it is rubbed, dust in it and on it. ``dusty``: how well dust holds."""
    m, t = _new(name)
    big, fine = t.noise(16.0, 4, 0.7), t.noise(420.0, 1.0)
    c = t.mix(t.math("MULTIPLY", t.step(big, 0.3, 0.75), t.some("fade", "dirt", k=1.4)), colour, tuple(q * 1.9 + 0.006 for q in colour))
    c = t.mix(t.math("MULTIPLY", t.edge, t.some("edge", "polish", k=0.6)), c, tuple(q * 2.2 + 0.03 for q in colour))
    dust = t.math("MULTIPLY", t.math("ADD", t.math("MULTIPLY", t.up(), 0.75), t.math("MULTIPLY", t.crease, 0.5)),
                  t.step(big, 0.32, 0.8, 0.12, 1.0))
    dust = t.math("MULTIPLY", dust, t.some("dust", "dirt"))
    c = t.mix(t.math("MINIMUM", t.math("MULTIPLY", dust, 1.6 * dusty), 1.0), c, DUST)
    r = t.math("ADD", t.step(big, 0.3, 0.7, rough * 0.96, rough * 1.04), t.math("MULTIPLY", dust, 0.25))
    t.end(c, r, 0.0, t.bump(fine, 0.00004))
    return m


def paper(name: str):
    m, t = _new(name)
    big = t.noise(35.0, 5, 0.7)
    t.end(t.mix(t.math("MULTIPLY", t.step(big, 0.35, 0.8), t.some("dirt", "fade", k=1.3)), (0.74, 0.73, 0.68), (0.50, 0.45, 0.34)),
          0.42, 0.0, t.bump(t.noise(500.0, 2, 0.5), 0.00001), Coat_Weight=0.6, Coat_Roughness=0.1)
    return m


def prop(look: str):
    """A prop's material by its name in ``core/props_detail.CLOSE``: the colours of its Normal form."""
    if look == "red":
        return paint(look, sur._ral("RAL 3020"), 0.27, 1.0, 0.25)
    if look == "grey":
        return paint(look, sur._ral("RAL 7016"), 0.36, 1.0)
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
    """The colour of a plainly painted material – under its wear (``condition``) –, or None (metal, a picture, colours from nodes:
    the user's own look)."""
    if mat is None or mat.node_tree is None:
        return None
    b = next((n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if b is None or mat.node_tree.animation_data is not None or mat.animation_data is not None:
        return None
    for k, plain in (("Transmission Weight", 0.0), ("Alpha", 1.0), ("Emission Strength", 0.0)):       # glass, see-through, a lamp
        if b.inputs[k].is_linked or abs(b.inputs[k].default_value - plain) > 0.01:
            return None
    (c, colour), (me, metal), (_r, rough) = (condition.before(b.inputs[k]) for k in ("Base Color", "Metallic", "Roughness"))
    if c is not None or me is not None or metal.default_value > 0.3:
        return None
    return tuple(colour.default_value)[:3], float(rough.default_value)


OWN = {HW.FITTING: "Gear bolts and pins", HW.PLATE: "Gear rated-load plate", HW.INK: "Gear lettering"}     # ``gear_looks``' names


def gear(look: int, normal):
    """A piece of lifting gear's material: the user's paint, seen from near. A look of his own that is no plain paint stays."""
    if look in OWN and normal is not None and not normal.name.startswith(OWN[look]):
        return normal                                           # (his own bolts, plate, letters)
    if look == HW.FITTING:
        return zinc("bolt", 0.35, 0.35)
    if look == HW.PLATE:
        return steel("plate", (0.72, 0.73, 0.74), 0.3)
    if look == HW.INK:
        return rubber("letters", (0.015, 0.015, 0.016), 0.45, 0.1)
    got = painted(normal)
    if got is None:
        return normal
    return paint("gear", got[0], min(0.55, got[1] * 1.05), 0.42, 0.0, 0.0 if look == HW.WELD else 1.0)
