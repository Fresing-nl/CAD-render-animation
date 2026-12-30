"""The materials of the things for gardens and yards (task 1015c): one per look of ``core/garden_things/base.py`` ``LOOKS``, made when it is used.

A thing's colour and wear are numbers on it (``COLOUR``, ``WEAR``), read through the instance: every colour shares the materials.
``WEAR`` = (how worn 0 … 1, the thing's own chance 0 … 1, its form's). At wear 0 nothing of dirt, rust, moss or fading is left. When task
0921a's ``condition.numbers`` is there, the sliders of that task count too: the larger of the two."""
from __future__ import annotations

import bpy

from ..core.garden_things import base
from .lamps import _N

COLOUR, WEAR = "fr_g_c", "fr_g_w"
VERSION = 1                                  # raise when the nodes change
PREFIX = "FR thing "
SILVER = (.29, .27, .245)                    # wood left outside
MOSS = (.075, .105, .030)
EARTH = (.135, .100, .066)
RUST = (.175, .062, .022)


class _B(_N):
    """``_N`` with the few words these looks need."""

    def mix(self, f, x, y):
        nd = self.new("ShaderNodeMix", data_type="RGBA")
        self.put(nd.inputs[0], f), self.put(nd.inputs[6], x), self.put(nd.inputs[7], y)
        return nd.outputs[2]

    def mul(self, a, *more):
        for q in more:
            a = self.m("MULTIPLY", a, q)
        return a

    def add(self, a, *more):
        for q in more:
            a = self.m("ADD", a, q)
        return a

    def less(self, a):
        return self.m("SUBTRACT", 1.0, a, clamp=True)

    def most(self, a, b):
        return self.m("MAXIMUM", a, b)

    def noise(self, at, scale, detail=3.0, rough=.55, dist=0.0):
        nd = self.new("ShaderNodeTexNoise")
        self.put(nd.inputs["Vector"], at)
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value = scale, detail
        nd.inputs["Roughness"].default_value, nd.inputs["Distortion"].default_value = rough, dist
        return nd.outputs[0]

    def cells(self, at, scale, out="Distance", feature="F1"):
        nd = self.new("ShaderNodeTexVoronoi", feature=feature)
        self.put(nd.inputs["Vector"], at)
        nd.inputs["Scale"].default_value = scale
        return nd.outputs[out]

    def shade(self, col, k):
        """A colour times a number."""
        return self.v("SCALE", col, scale=k)

    def about(self, v, much):
        """0 … 1 -> 1 - much … 1 + much."""
        return self.add(1.0 - much, self.mul(v, 2.0 * much))


class _Look:
    """What every look starts from: the thing's numbers, where the point is."""

    def __init__(self, b: _B):
        self.b = b
        self.w, self.seed, _ = b.split(b.attr("INSTANCER", WEAR, "Vector"))
        self.at = b.new("ShaderNodeTexCoord").outputs["Object"]
        self.own = b.v("ADD", self.at, b.v("SCALE", (37.0, 19.0, 5.0), scale=self.seed))       # no two copies with the same stains
        self.g = b.attr("GEOMETRY", "g", "Vector")
        self.tone = b.attr("GEOMETRY", "tone")
        self.edge = b.attr("GEOMETRY", "edge")
        self.up = b.split(b.new("ShaderNodeNewGeometry").outputs["Normal"])[2]
        self.rust = self.paint = self.fade = self.dirt = self.dust = self.w
        self._sliders()

    def _sliders(self):
        """0921a's own numbers, once they are there."""
        from . import condition
        numbers = getattr(condition, "numbers", None)
        if numbers is None:
            return
        from .materials import _Nodes
        n, b = numbers(_Nodes(b_tree(self.b))), self.b
        self.rust, self.paint = b.most(self.w, n["rust"]), b.most(self.w, n["edge"])
        self.fade, self.dirt, self.dust = b.most(self.w, n["fade"]), b.most(self.w, n["dirt"]), b.most(self.w, n["dust"])

    def patches(self, much, scale=7.0, soft=.10):
        """Patches that cover about ``much`` (0 … 1) of it; none at 0."""
        b = self.b
        n = b.noise(self.own, scale, 5.0, .62)
        lo = b.m("SUBTRACT", .78, b.mul(much, .56))
        return b.mul(b.m("SMOOTH_MIN", 1.0, b.m("MAXIMUM", b.m("DIVIDE", b.m("SUBTRACT", n, lo), soft), 0.0), .1), b.m("GREATER_THAN", much, .001))


def b_tree(b):
    return b.nt


def _finish(k: _Look, col, rough, metal=0.0, coat=0.0, height=None, bump=.002, grows=1.0, soils=1.0, sheen=0.0, through=None):
    """A Principled surface under dirt from the ground up, stains that run down and moss."""
    b = k.b
    z = b.split(k.at)[2]
    if soils:
        low = b.m("SUBTRACT", 1.0, b.m("DIVIDE", b.m("MAXIMUM", z, 0.0), b.add(.05, b.mul(k.dirt, .55))), clamp=True)
        n = b.noise(k.own, 9.0, 4.0, .65)
        x, y, zz = b.split(k.own)
        run = b.new("ShaderNodeCombineXYZ")
        b.put(run.inputs[0], b.mul(x, 14.0)), b.put(run.inputs[1], b.mul(y, 14.0)), b.put(run.inputs[2], b.mul(zz, 1.3))
        streak = b.step(b.noise(run.outputs[0], 1.0, 3.0), .46, .74)
        d = b.m("MINIMUM", b.mul(k.dirt, b.add(b.mul(low, b.add(.35, n), 1.1), b.mul(streak, .42), b.mul(n, .20)), soils), .92)
        col = b.mix(d, col, b.mix(streak, EARTH, (.060, .052, .040)))
        rough = b.add(b.mul(b.less(d), rough), b.mul(d, .92))
        coat = b.mul(b.less(d), coat) if coat else 0.0
        metal = b.mul(b.less(d), metal) if metal else 0.0
    if grows:
        wet = b.add(.30, b.mul(b.m("MAXIMUM", k.up, 0.0), .75), b.mul(b.m("SUBTRACT", 1.0, b.m("DIVIDE", b.m("MAXIMUM", z, 0.0), .35), clamp=True), .35))
        g = b.mul(k.patches(b.mul(b.step(k.w, .35, 1.0), wet, grows * .85), 5.0, .22), .85)
        col = b.mix(g, col, b.mix(b.noise(k.own, 60.0, 2.0), MOSS, (.13, .15, .055)))
        rough = b.add(b.mul(b.less(g), rough), b.mul(g, .95))
    p = b.new("ShaderNodeBsdfPrincipled")
    for name, v in {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .08, "Sheen Weight": sheen}.items():
        b.put(p.inputs[name], v)
    if height is not None:
        bp = b.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 1.0, bump
        b.put(bp.inputs["Height"], height)
        b.put(p.inputs["Normal"], bp.outputs[0])
    return p.outputs[0]


def _see(b, shader, much, tint=(1.0, 1.0, 1.0)):
    """``much`` of the light goes straight through."""
    t, mx = b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeMixShader")
    b.put(t.inputs[0], tint)
    b.put(mx.inputs[0], much)
    b.nt.links.new(shader, mx.inputs[1]), b.nt.links.new(t.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def _grain(k: _Look):
    """Wood: (light and dark of the grain, its height, knots)."""
    b = k.b
    x, y, z = b.split(k.g)
    long = b.new("ShaderNodeCombineXYZ")
    b.put(long.inputs[0], b.mul(x, 1.1)), b.put(long.inputs[1], b.mul(y, 26.0)), b.put(long.inputs[2], b.mul(z, 26.0))
    rings = b.noise(long.outputs[0], 1.0, 3.0, .6, .7)
    fine = b.new("ShaderNodeCombineXYZ")
    b.put(fine.inputs[0], b.mul(x, 7.0)), b.put(fine.inputs[1], b.mul(y, 330.0)), b.put(fine.inputs[2], b.mul(z, 330.0))
    f = b.noise(fine.outputs[0], 1.0, 2.0)
    spot = b.new("ShaderNodeCombineXYZ")
    b.put(spot.inputs[0], b.mul(x, 2.1)), b.put(spot.inputs[1], b.mul(y, 7.5)), b.put(spot.inputs[2], b.mul(z, 7.5))
    knot = b.m("SUBTRACT", 1.0, b.step(b.cells(spot.outputs[0], 1.0), .05, .13))
    return b.add(b.mul(b.step(rings, .34, .66), .68), b.mul(f, .32)), f, knot


def _wood(k: _Look, col):
    b = k.b
    dark, f, knot = _grain(k)
    col = b.shade(col, b.mul(b.about(k.tone, .16), b.add(.66, b.mul(dark, .58))))
    col = b.mix(b.mul(knot, .62), col, b.shade(col, .32))
    old = b.mul(b.step(k.fade, .12, .85), .86)
    grey = b.shade(SILVER, b.mul(b.about(k.tone, .22), b.add(.50, b.mul(dark, .85))))
    col = b.mix(old, col, grey)
    return _finish(k, col, b.add(.55, b.mul(k.w, .3)), height=b.add(b.mul(dark, .3), b.mul(f, b.add(.15, k.w))), bump=.0009, soils=.8)


def _painted(k: _Look, col):
    b = k.b
    dark, f, _knot = _grain(k)
    wood = b.mix(.6, b.shade(SILVER, b.add(.5, b.mul(dark, .8))), b.shade((.36, .22, .10), b.add(.5, b.mul(dark, .8))))
    off = b.m("MAXIMUM", k.patches(b.mul(b.step(k.paint, .15, 1.0), b.add(.55, b.mul(dark, .75))), 13.0, .05),
              b.mul(k.edge, k.patches(b.mul(k.paint, 1.25), 26.0, .05)))
    pale = b.mix(b.mul(k.fade, .38), b.shade(col, b.about(k.tone, .05)), b.shade((.62, .60, .56), 1.0))
    return _finish(k, b.mix(off, pale, wood), b.add(.38, b.mul(k.w, .32)), height=b.add(b.mul(f, .22), b.mul(b.less(off), .5)), bump=.0006, soils=.8)


def _paint(k: _Look, col):
    b = k.b
    chip = b.m("MAXIMUM", k.patches(b.mul(b.step(k.rust, .3, 1.0), .62), 16.0, .05), b.mul(k.edge, k.patches(b.mul(k.paint, 1.15), 34.0, .06)))
    round_it = k.patches(b.mul(b.step(k.rust, .35, 1.0), .70), 16.0, .28)
    pale = b.mix(b.mul(k.fade, .42), col, b.mix(.55, col, (.60, .59, .56)))
    pale = b.mix(b.mul(round_it, .5), pale, (.24, .10, .045))
    rust = b.mix(b.noise(k.own, 90.0, 3.0), RUST, (.30, .125, .045))
    left = b.less(chip)
    return _finish(k, b.mix(chip, pale, rust), b.add(b.mul(left, b.add(.30, b.mul(k.fade, .35))), b.mul(chip, .85)), coat=b.mul(left, b.less(k.fade), .55),
                   height=b.add(b.mul(left, .6), b.mul(b.noise(k.own, 260.0, 1.0), .06)), bump=.0004, grows=.5)


def _plastic(k: _Look, col):
    b = k.b
    pale = b.mix(b.mul(k.fade, .52), col, b.mix(.62, col, (.70, .69, .66)))
    return _finish(k, b.shade(pale, b.about(k.tone, .02)), b.add(.34, b.mul(k.fade, .34)), height=b.noise(k.g, 420.0, 1.0), bump=.00008, grows=.8)


def _bare(k: _Look, col, rough, spangle=0.0, rusts=0.0):
    b = k.b
    c = col
    if spangle:
        c = b.shade(c, b.about(b.split(b.cells(k.g, 75.0, "Color"))[0], spangle))
    dull = b.mix(b.mul(k.fade, .55), c, b.shade(c, .62))
    metal, r = 1.0, b.add(rough, b.mul(k.w, .28), b.mul(b.noise(k.own, 30.0), .08))
    if rusts:
        p = b.m("MAXIMUM", k.patches(b.mul(b.step(k.rust, .1, 1.0), rusts), 14.0, .16), b.mul(k.edge, k.patches(b.mul(k.rust, rusts), 40.0)))
        dull = b.mix(p, dull, b.mix(b.noise(k.own, 80.0, 3.0), RUST, (.30, .125, .045)))
        metal, r = b.less(p), b.add(b.mul(b.less(p), r), b.mul(p, .88))
    return _finish(k, dull, r, metal=metal, height=b.noise(k.g, 160.0, 2.0), bump=.00012, grows=.3)


def _masonry(k: _Look, col, wide, high, joint, shift, bump, mortar=(.34, .32, .29), vary=.24):
    """Bricks or slabs laid by the place on the wall."""
    b = k.b
    t = b.new("ShaderNodeTexBrick", offset=shift, offset_frequency=2, squash=1.0)
    b.put(t.inputs["Vector"], k.g)
    for n, v in (("Scale", 1.0), ("Mortar Size", joint / 2), ("Mortar Smooth", .25), ("Bias", 0.0), ("Brick Width", wide), ("Row Height", high)):
        t.inputs[n].default_value = v
    b.put(t.inputs["Color1"], (0.0, 0.0, 0.0)), b.put(t.inputs["Color2"], (1.0, 1.0, 1.0)), b.put(t.inputs["Mortar"], (.5, .5, .5))
    one = b.split(t.outputs["Color"])[0]
    n = b.noise(k.g, 38.0, 5.0, .7)
    c = b.shade(col, b.mul(b.about(one, vary), b.about(n, .22)))
    c = b.mix(b.mul(b.step(one, .80, .95), .45), c, b.shade(col, .42))
    c = b.mix(t.outputs["Fac"], c, b.shade(mortar, b.about(n, .25)))
    c = b.mix(b.mul(k.fade, .22), c, b.shade((.30, .28, .25), b.about(n, .3)))
    return _finish(k, c, .86, height=b.add(b.mul(b.less(t.outputs["Fac"]), .8), b.mul(n, .28)), bump=bump, soils=.6, grows=.8)


def _mineral(k: _Look, col, coarse, much=.20, rough=.88, bump=.0012, grows=1.0, second=None):
    b = k.b
    n, m = b.noise(k.own, coarse, 6.0, .68), b.noise(k.own, coarse * .13, 4.0)
    c = b.shade(col, b.mul(b.about(n, much), b.about(m, much * 1.2), b.about(k.tone, .12)))
    if second:
        c = b.mix(b.mul(b.step(m, .45, .66), .55), c, second)
    return _finish(k, c, rough, height=n, bump=bump, grows=grows)


def _cloth(k: _Look, col, weave=900.0, sheen=.25, coat=0.0, rough=.82, bump=.0002, through=.18):
    b = k.b
    x, y, _ = b.split(k.g)
    h = b.mul(b.m("SINE", b.mul(x, weave * 6.283 / 2)), b.m("SINE", b.mul(y, weave * 6.283 / 2)))
    pale = b.mix(b.mul(k.fade, .50), col, b.mix(.55, col, (.62, .60, .55)))
    s = _finish(k, b.shade(pale, b.about(b.noise(k.own, 6.0), .06)), rough, coat=coat, height=b.add(b.mul(h, .5), b.mul(b.noise(k.own, 14.0), 2.0)), bump=bump, sheen=sheen, grows=.6)
    if not through:
        return s
    t, mx = b.new("ShaderNodeBsdfTranslucent"), b.new("ShaderNodeMixShader")
    b.put(t.inputs[0], pale), b.put(mx.inputs[0], through)
    b.nt.links.new(s, mx.inputs[1]), b.nt.links.new(t.outputs[0], mx.inputs[2])
    return mx.outputs[0]


def _net(k: _Look, col, hole=.022, thread=.0022):
    """A mesh one sees through: threads up close, an even veil from far (its holes smaller than a point would only flicker)."""
    b = k.b
    x, y, _ = b.split(k.g)

    def line(v):
        q = b.m("ABSOLUTE", b.m("SUBTRACT", b.m("FRACT", b.m("DIVIDE", v, hole)), .5))
        return b.m("GREATER_THAN", q, .5 - thread / hole / 2)
    on = b.m("MAXIMUM", line(x), line(y))
    far = b.step(b.new("ShaderNodeCameraData").outputs["View Distance"], 5.0, 11.0)
    on = b.add(b.mul(on, b.less(far)), b.mul(far, 2 * thread / hole))
    return _see(b, _finish(k, col, .7, grows=0.0, soils=0.0), b.less(on))


def _pane(k: _Look, tint, veil, rough=0.0):
    """Glass or clear plastic: both faces mirror, ``veil`` = how much it clouds; dust and moss come with its wear."""
    b = k.b
    fr = b.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.5
    gl = b.new("ShaderNodeBsdfAnisotropic")
    gl.inputs["Roughness"].default_value = rough
    t, mx = b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeMixShader")
    b.put(t.inputs[0], tint)
    b.put(mx.inputs[0], b.m("MULTIPLY", fr.outputs[0], 1.6, clamp=True))
    b.nt.links.new(t.outputs[0], mx.inputs[1]), b.nt.links.new(gl.outputs[0], mx.inputs[2])
    dust = _finish(k, (.62, .64, .62), .8)
    m2 = b.new("ShaderNodeMixShader")
    b.put(m2.inputs[0], b.m("MINIMUM", b.add(veil, b.mul(k.dust, b.add(.05, b.mul(b.noise(k.own, 6.0, 4.0), .55)))), .95))
    b.nt.links.new(mx.outputs[0], m2.inputs[1]), b.nt.links.new(dust, m2.inputs[2])
    return m2.outputs[0]


def _chalk(k: _Look, col):
    b = k.b
    n = b.noise(k.own, 210.0, 3.0, .7)
    return _see(b, _finish(k, col, .95, grows=0.0, soils=0.0), b.less(b.mul(b.step(n, .36, .58), b.add(.9, b.mul(k.w, -.6)))))


def _build(kind: str, k: _Look, c):
    b = k.b
    if kind == "wood":
        return _wood(k, c)
    if kind == "painted":
        return _painted(k, c)
    if kind == "paint":
        return _paint(k, c)
    if kind == "plastic":
        return _plastic(k, c)
    if kind == "zinc":
        return _bare(k, (.56, .58, .60), .36, .13, .30)
    if kind == "steel":
        return _bare(k, (.42, .42, .43), .34, 0.0, 1.1)
    if kind == "chrome":
        return _bare(k, (.72, .73, .74), .08, 0.0, .45)
    if kind == "alu":
        return _bare(k, (.70, .71, .72), .30)
    if kind == "rusty":
        n = b.noise(k.own, 26.0, 6.0, .7)
        return _finish(k, b.mix(b.step(n, .3, .7), (.075, .034, .018), (.27, .105, .036)), .9, height=n, bump=.0015, grows=.4)
    if kind == "rubber":
        return _finish(k, b.mix(b.mul(k.fade, .6), (.019, .019, .020), (.085, .083, .080)), .72, height=b.noise(k.g, 130.0, 3.0), bump=.0003, grows=.5)
    if kind == "brick":
        return _masonry(k, c, .22, .0625, .011, .5, .004)
    if kind == "slab":
        return _masonry(k, c, .30, .30, .005, 0.0, .003, (.10, .095, .085), .10)
    if kind == "concrete":
        return _mineral(k, c, 24.0, .13, .86, .0008)
    if kind == "stone":
        return _mineral(k, c, 17.0, .24, .82, .003, second=(.23, .21, .19))
    if kind == "clay":
        return _mineral(k, c, 30.0, .10, .80, .0005)
    if kind == "tiles":
        return _mineral(k, c, 12.0, .16, .74, .0010)
    if kind == "felt":
        return _mineral(k, c, 420.0, .42, .93, .0010)
    if kind == "sand":
        return _mineral(k, c, 260.0, .24, .95, .0012, grows=0.0)
    if kind == "soil":
        return _mineral(k, c, 46.0, .55, .96, .010, grows=.5)
    if kind == "gravel":
        return _mineral(k, c, 70.0, .5, .9, .006, grows=.3)
    if kind == "ash":
        return _mineral(k, c, 60.0, .5, .97, .004, grows=0.0)
    if kind == "moss":
        return _mineral(k, c, 90.0, .5, .97, .006, grows=0.0)
    if kind in ("grass", "leaf", "straw"):
        s = _finish(k, b.shade(c, b.about(k.tone, .42)), .62, grows=0.0, soils=0.0)
        t, mx = b.new("ShaderNodeBsdfTranslucent"), b.new("ShaderNodeMixShader")
        b.put(t.inputs[0], b.shade(c, b.about(k.tone, .42))), b.put(mx.inputs[0], .3)
        b.nt.links.new(s, mx.inputs[1]), b.nt.links.new(t.outputs[0], mx.inputs[2])
        return mx.outputs[0]
    if kind == "log":                                                                    # bark
        x, y, z = b.split(k.g)
        q = b.new("ShaderNodeCombineXYZ")
        b.put(q.inputs[0], b.mul(x, 9.0)), b.put(q.inputs[1], b.mul(y, 45.0)), b.put(q.inputs[2], b.mul(z, 45.0))
        n = b.noise(q.outputs[0], 1.0, 5.0, .7)
        return _finish(k, b.shade(c, b.mul(b.add(.45, n), b.about(k.tone, .3))), .93, height=n, bump=.006)
    if kind == "board":
        n = b.split(b.cells(b.v("MULTIPLY", k.g, (40.0, 95.0, 60.0)), 1.0, "Color"))[0]
        return _finish(k, b.shade(c, b.about(n, .34)), .72, height=n, bump=.0005)
    if kind == "leather":
        return _finish(k, c, .46, height=b.cells(k.g, 380.0), bump=.0003, grows=0.0)
    if kind == "cloth":
        return _cloth(k, c)
    if kind == "canvas":
        return _cloth(k, c, 420.0, 0.0, .10, .52, .0010, .05)
    if kind == "net":
        return _net(k, c)
    if kind == "glass":
        return _pane(k, (.93, .96, .95), 0.0)
    if kind == "milk":
        return _pane(k, (.88, .91, .90), .42, .12)
    if kind == "water":
        n = b.noise(k.at, 3.0, 3.0)
        fr, gl = b.new("ShaderNodeFresnel"), b.new("ShaderNodeBsdfAnisotropic")
        fr.inputs["IOR"].default_value, gl.inputs["Roughness"].default_value = 1.33, .02
        bp = b.new("ShaderNodeBump")
        bp.inputs["Distance"].default_value = .012
        b.put(bp.inputs["Height"], n), b.put(gl.inputs["Normal"], bp.outputs[0]), b.put(fr.inputs["Normal"], bp.outputs[0])
        t, mx = b.new("ShaderNodeBsdfTransparent"), b.new("ShaderNodeMixShader")
        b.put(t.inputs[0], b.mix(b.mul(k.w, .85), (.62, .86, .88), (.12, .17, .05))), b.put(mx.inputs[0], fr.outputs[0])
        b.nt.links.new(t.outputs[0], mx.inputs[1]), b.nt.links.new(gl.outputs[0], mx.inputs[2])
        return mx.outputs[0]
    if kind == "chalk":
        return _chalk(k, c)
    if kind == "glow":
        p = b.new("ShaderNodeBsdfPrincipled")
        b.put(p.inputs["Base Color"], (.85, .80, .68)), b.put(p.inputs["Roughness"], .4)
        b.put(p.inputs["Emission Color"], (1.0, .78, .48)), b.put(p.inputs["Emission Strength"], .35)
        return p.outputs[0]
    raise KeyError(kind)


def material(look: str):
    """The material of a look ("wood", "plastic#d02010"), made once a project."""
    name = PREFIX + look
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == VERSION:
        return m
    kind, own = base.split_look(look)
    m = m or bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    m.node_tree.nodes.clear()
    b = _B(m.node_tree)
    out = b.new("ShaderNodeOutputMaterial").inputs[0]
    shader = _build(kind, _Look(b), base.rgb(own) if own else b.attr("INSTANCER", COLOUR, "Vector"))
    b.nt.links.new(shader, out)
    c = base.rgb(own) if own else (.5, .5, .5)
    m.diffuse_color = (*c, .35 if kind in ("glass", "milk", "net", "water") else 1.0)
    return m
