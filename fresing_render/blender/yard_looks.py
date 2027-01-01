"""The materials of the yard's things (task 1015d): one for each word of ``core/yard_things/looks.py``.

Colour, wear and a number are read from the thing the shape stands on (an Attribute node of the kind "Instancer"): a thousand things of
other colours share one mesh and one material. From the mesh: ``fr_edge`` (1 on what rubs), ``fr_tone`` (one number a piece), ``UVMap``
in metres, the grain along u."""

from __future__ import annotations

import bpy

from ..core.yard_things import COLOURS  # noqa: F401  (the words a colour may be)
from ..core.yard_things.looks import LOOKS
from . import surroundings as sur

PREFIX = "FR yard "
VERSION = 1
COLOUR, WEAR, SEED = "fr_yard_colour", "fr_yard_wear", "fr_yard_seed"
EDGE, TONE = "fr_edge", "fr_tone"
RUST, RUST_DARK, DUST = "#69412c", "#38251b", "#8a8070"


def _lin(h: str) -> tuple:
    return sur._srgb(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))


class _Look:
    """What every family starts from: colour, wear, places, and a few sums."""

    def __init__(self, mat, colour: str, rough: float):
        self.t = sur._NT(mat)
        self.rough = rough
        self.wear = self.attr("INSTANCER", WEAR, "Fac")
        self.seed = self.attr("INSTANCER", SEED, "Fac")
        self.tone = self.attr("GEOMETRY", TONE, "Fac")
        self.edge = self.attr("GEOMETRY", EDGE, "Fac")
        self.colour = _lin(colour) if colour else self.attr("INSTANCER", COLOUR, "Color")
        self.obj = self.t.node("ShaderNodeTexCoord").outputs["Object"]
        off = self.t.node("ShaderNodeCombineXYZ", X=self.m("MULTIPLY", self.seed, 37.0), Y=self.m("MULTIPLY", self.seed, 91.0), Z=self.m("MULTIPLY", self.seed, 13.0))
        self.p = self.vec("ADD", self.obj, off.outputs[0])
        self.uv = self.t.node("ShaderNodeUVMap", _uv_map="UVMap").outputs[0]
        z = self.t.node("ShaderNodeSeparateXYZ", Vector=self.obj).outputs
        self.x, self.y, self.z = z[0], z[1], z[2]
        u = self.t.node("ShaderNodeSeparateXYZ", Vector=self.uv).outputs
        self.u, self.v = u[0], u[1]

    def attr(self, kind, name, out):
        return self.t.node("ShaderNodeAttribute", _attribute_type=kind, _attribute_name=name).outputs[out]

    def m(self, op, a, b=0.0, c=None, clamp=False):
        n = self.t.node("ShaderNodeMath", _operation=op, _use_clamp=clamp)
        for i, v in enumerate((a, b) if c is None else (a, b, c)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.t.link(v, sock)
        else:
            sock.default_value = v

    def vec(self, op, a, b):
        n = self.t.node("ShaderNodeVectorMath", _operation=op)
        self.put(n.inputs[0], a)
        self.put(n.inputs[1], b)
        return n.outputs["Vector"]

    def noise(self, scale, detail=3.0, stretch=None, where=None):
        p = self.p if where is None else where
        if stretch:
            p = self.vec("MULTIPLY", p, stretch)
        return sur._noise(self.t, scale, detail, .6, p)

    def ramp(self, f, a, b, lo=0.0, hi=1.0):
        n = self.t.node("ShaderNodeMapRange", _clamp=True)
        for i, v in enumerate((f, a, b, lo, hi)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, f, a, b):
        return sur._mix_color(self.t, f, a, b)

    def shade(self, colour, by):
        """The colour times a number."""
        n = self.t.node("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY")
        self.put(n.inputs[0], 1.0)
        self.put(n.inputs[6], (*colour, 1.0) if isinstance(colour, tuple) and len(colour) == 3 else colour)
        g = self.t.node("ShaderNodeCombineColor")
        for i in range(3):
            self.put(g.inputs[i], by)
        self.t.link(g.outputs[0], n.inputs[7])
        return n.outputs[2]

    def num(self, f, a, b):
        return self.m("ADD", self.m("MULTIPLY", self.m("SUBTRACT", b, a), f), a)

    # ---- what years do to anything

    def dirt(self, colour, much=1.0):
        """Dust on it, most near the ground; none at wear 0."""
        low = self.ramp(self.z, .55, 0.0, .25, 1.0)
        n = self.ramp(self.noise(2.3), .32, .7)
        f = self.m("MULTIPLY", self.m("MULTIPLY", self.m("POWER", self.wear, .8), .85 * much), self.m("MULTIPLY", low, n), clamp=True)
        return self.mix(f, colour, _lin(DUST)), f

    def rust(self):
        return self.mix(self.ramp(self.noise(14), .35, .65), _lin(RUST), _lin(RUST_DARK))

    def bump(self, h, strength=.3, distance=.003):
        return sur._bump(self.t, h, strength, distance)

    def done(self, colour, rough, metal=0.0, normal=None, alpha=None, **more):
        p = self.t.node("ShaderNodeBsdfPrincipled")
        self.put(p.inputs["Base Color"], (*colour[:3], 1.0) if isinstance(colour, tuple) else colour)
        self.put(p.inputs["Roughness"], rough)
        self.put(p.inputs["Metallic"], metal)
        if normal is not None:
            self.t.link(normal, p.inputs["Normal"])
        if alpha is not None:
            self.put(p.inputs["Alpha"], alpha)
        for k, v in more.items():
            self.put(p.inputs[k.replace("_", " ")], v)
        o = self.t.node("ShaderNodeOutputMaterial")
        self.t.link(p.outputs[0], o.inputs[0])


def _chips(k: _Look, much: float, ease: float = 1.2):
    """Where the skin is off: at the edges first, on the flat only when old. Nothing at wear 0."""
    n = k.m("ADD", k.m("MULTIPLY", k.noise(9, 5), .7), k.m("MULTIPLY", k.noise(47, 2), .3))
    n = k.m("ADD", n, k.m("MULTIPLY", k.edge, .35))
    edge = k.m("SUBTRACT", ease, k.m("MULTIPLY", k.m("POWER", k.wear, .6), .62 * much))
    return k.m("MULTIPLY", k.m("SUBTRACT", n, edge), 14.0, clamp=True)


def _paint(k, much):
    own = k.shade(k.colour, k.num(k.tone, .94, 1.05))
    fade = k.m("MULTIPLY", k.m("MULTIPLY", k.wear, k.ramp(k.noise(1.4), .3, .7)), .24)
    c = k.mix(fade, own, k.mix(.55, own, _lin("#b9b6ae")))
    runs = k.m("MULTIPLY", k.ramp(k.noise(1.0, 3, (11, 11, .7)), .50, .70), k.m("MULTIPLY", k.m("POWER", k.wear, 1.5), .9 * much), clamp=True)
    c = k.mix(runs, c, _lin("#5f3b26"))
    grime = k.m("MULTIPLY", k.ramp(k.noise(1.0, 4, (5, 5, 1.1)), .45, .7), k.m("MULTIPLY", k.wear, .5), clamp=True)
    c = k.mix(grime, c, k.shade(c, .45))
    c, d = k.dirt(c)
    chip = _chips(k, much)
    c = k.mix(chip, c, k.rust())
    orange = k.noise(160, 1)                                          # the skin of sprayed paint
    h = k.m("SUBTRACT", k.m("MULTIPLY", orange, .06), k.m("MULTIPLY", chip, .8))
    r = k.m("ADD", k.num(chip, k.rough, .9), k.m("MULTIPLY", k.m("MAXIMUM", d, fade), .5), clamp=True)
    k.done(c, r, 0.0, k.bump(h, .35, .0012), Coat_Weight=k.m("MULTIPLY", k.m("SUBTRACT", 1.0, k.wear, clamp=True), .25))


def _metal(k, much):
    c = k.shade(k.colour, k.num(k.ramp(k.m("ADD", k.m("MULTIPLY", k.noise(5), .7), k.m("MULTIPLY", k.tone, .3)), .3, .7), .82, 1.1))
    chip = _chips(k, much, 1.12)
    run = k.m("MULTIPLY", k.ramp(k.noise(1.0, 3, (9, 9, .8)), .5, .75), k.m("MULTIPLY", k.wear, .5 * min(much, 1.2)), clamp=True)
    c = k.mix(run, c, _lin("#72503a"))
    c, d = k.dirt(c, .8)
    c = k.mix(chip, c, k.rust())
    dull = k.m("MAXIMUM", chip, k.m("MAXIMUM", d, run))
    r = k.m("ADD", k.num(dull, k.rough, .88), k.m("MULTIPLY", k.m("SUBTRACT", k.noise(30, 2), .5), .2), clamp=True)
    k.done(c, r, k.m("SUBTRACT", .92, k.m("MULTIPLY", dull, .9), clamp=True), k.bump(k.noise(70, 2), .12, .001))


def _rust(k, much):
    n = k.noise(2.2, 8)
    c = k.mix(k.ramp(n, .38, .62), _lin("#6a4531"), _lin("#412c22"))
    c = k.mix(k.m("MULTIPLY", k.ramp(k.noise(28, 4), .55, .75), .45), c, _lin("#8a5a38"))
    c = k.shade(c, k.num(k.tone, .75, 1.15))
    k.done(k.dirt(c, .5)[0], .9, .1, k.bump(k.noise(60, 4), .5, .002))


def _wire(k, much):
    lay = k.m("SINE", k.m("MULTIPLY", k.m("ADD", k.u, k.m("MULTIPLY", k.v, 1.6)), 420.0))
    c = k.shade(k.colour, k.num(k.ramp(lay, -1, 1), .5, 1.1))
    c = k.mix(k.m("MULTIPLY", k.wear, k.ramp(k.noise(6), .4, .65), clamp=True), c, _lin("#5a3a26"))
    k.done(c, .5, .6, k.bump(lay, .5, .002))


def _tread(k, much):
    a = k.m("ADD", k.u, k.v)
    b = k.m("SUBTRACT", k.u, k.v)
    f = 2 * 3.14159 / .05
    one = k.m("MULTIPLY", k.m("SINE", k.m("MULTIPLY", a, f)), k.m("SINE", k.m("MULTIPLY", b, f * .5)))
    h = k.ramp(k.m("ABSOLUTE", one), .55, .75)
    c = k.mix(k.m("MULTIPLY", h, k.m("ADD", .25, k.m("MULTIPLY", k.wear, .5))), k.colour, _lin("#c2c4c5"))
    c = k.mix(k.m("MULTIPLY", k.m("SUBTRACT", 1.0, h), k.m("MULTIPLY", k.wear, k.ramp(k.noise(3), .3, .6))), c, _lin("#5b4636"))
    k.done(c, .45, .7, k.bump(h, .6, .003))


def _wood(k, much):
    g = k.t.node("ShaderNodeCombineXYZ", X=k.m("MULTIPLY", k.u, 1.6), Y=k.m("MULTIPLY", k.v, 38.0), Z=k.m("ADD", k.m("MULTIPLY", k.tone, 50.0), k.seed)).outputs[0]
    n = sur._noise(k.t, 1.0, 5, .62, g)
    fine = sur._noise(k.t, 4.0, 3, .6, g)
    c = k.mix(k.ramp(n, .3, .7), k.shade(k.colour, .62), k.shade(k.colour, 1.14))
    c = k.mix(k.m("MULTIPLY", k.ramp(fine, .56, .7), .5 * much), c, k.shade(k.colour, .38))
    c = k.shade(c, k.num(k.tone, .78, 1.14))
    old = k.m("MULTIPLY", k.wear, k.ramp(k.m("ADD", k.noise(2.0), k.m("MULTIPLY", k.tone, .3)), .3, .75, .55, 1.0), clamp=True)
    grey = k.mix(k.ramp(n, .3, .7), _lin("#5f5a52"), _lin("#a19b8f"))
    c = k.mix(old, c, grey)
    c, _d = k.dirt(c, .8)
    k.done(c, k.rough, 0.0, k.bump(k.m("ADD", n, k.m("MULTIPLY", fine, .5)), k.num(k.wear, .18, .6), .0025), Specular_IOR_Level=.3)


def _concrete(k, much):
    a, b = k.noise(1.6, 5), k.noise(22, 4)
    c = k.shade(k.colour, k.num(k.ramp(k.m("ADD", k.m("MULTIPLY", a, .65), k.m("MULTIPLY", b, .35)), .32, .68), .78, 1.14))
    c = k.shade(c, k.num(k.tone, .92, 1.06))
    pore = k.ramp(k.noise(75, 1), .66, .74)
    c = k.shade(c, k.num(pore, 1.0, .55))
    runs = k.m("MULTIPLY", k.ramp(k.noise(1.0, 4, (7, 7, .6)), .46, .72), k.m("MULTIPLY", k.wear, .7), clamp=True)
    c = k.mix(runs, c, _lin("#4b4a44"))
    green = k.m("MULTIPLY", k.m("MULTIPLY", k.ramp(k.wear, .4, 1.0), k.ramp(k.z, .5, 0.0)), k.ramp(k.noise(5), .42, .62), clamp=True)
    c = k.mix(k.m("MULTIPLY", green, .6), c, _lin("#4b5434"))
    k.done(c, k.rough, 0.0, k.bump(k.m("SUBTRACT", k.m("MULTIPLY", b, .5), pore), .35, .003), Specular_IOR_Level=.3)


def _heap(k, size):
    v = k.t.node("ShaderNodeTexVoronoi", Scale=1.0 / size / 1.6)
    k.t.link(k.p, v.inputs["Vector"])
    one = k.t.node("ShaderNodeSeparateColor", Color=v.outputs["Color"]).outputs[0]
    d = v.outputs["Distance"]
    c = k.shade(k.colour, k.num(one, .55, 1.3) if size > .004 else k.num(one, .86, 1.1))
    c = k.shade(c, k.num(k.ramp(k.noise(.8), .3, .7), .82, 1.1))
    c = k.shade(c, k.ramp(d, .75, .3, .45, 1.0))
    h = k.m("SUBTRACT", k.m("MULTIPLY", k.noise(7, 5), .4 if size > .004 else 6.0), d)
    k.done(c, k.rough, 0.0, k.bump(h, .9, min(size, .03)), Specular_IOR_Level=.3)


def _nets(k, pitch):
    """Netting in a heap: its diamonds pulled out of shape, layer on layer, dark between the threads."""
    pull = k.m("MULTIPLY", k.m("SUBTRACT", k.noise(7, 3), .5), .16)
    a = k.m("ADD", k.m("MULTIPLY", k.m("ADD", k.u, k.v), .7071), pull)
    b = k.m("ADD", k.m("MULTIPLY", k.m("SUBTRACT", k.u, k.v), .7071), pull)
    f = 3.14159 / pitch
    top = k.m("MAXIMUM", *(k.m("POWER", k.m("ABSOLUTE", k.m("SINE", k.m("MULTIPLY", x, f))), 9.0) for x in (a, b)))
    low = k.m("MULTIPLY", k.m("MAXIMUM", *(k.m("POWER", k.m("ABSOLUTE", k.m("SINE", k.m("MULTIPLY", x, f * w))), 7.0) for x, w in ((k.u, 1.23), (k.v, 1.31)))), .5)
    h = k.m("MAXIMUM", top, low)
    c = k.shade(k.colour, k.num(h, .22, 1.35))
    c = k.shade(c, k.num(k.ramp(k.noise(5, 4), .3, .7), .6, 1.35))
    k.done(k.mix(k.m("MULTIPLY", k.wear, .45), c, _lin("#7a7665")), k.rough, 0.0, k.bump(h, .8, .006), Specular_IOR_Level=.2)


def _rubber(k, much):
    c = k.shade(k.colour, k.num(k.ramp(k.noise(4), .3, .7), .8, 1.25))
    f = k.m("MULTIPLY", k.m("MULTIPLY", k.wear, .55 * much), k.ramp(k.m("ADD", k.noise(3.5), k.m("MULTIPLY", k.edge, .1)), .3, .65), clamp=True)
    k.done(k.mix(f, c, _lin("#77736a")), k.num(f, k.rough, .95), 0.0, k.bump(k.noise(90, 2), .15, .001))


def _plastic(k, much):
    own = k.shade(k.colour, k.num(k.tone, .93, 1.05))
    pale = k.m("MULTIPLY", k.m("MULTIPLY", k.wear, .38 * much), k.ramp(k.noise(1.7), .25, .7))
    c = k.mix(pale, own, _lin("#c9c5bb"))
    rub = k.m("MULTIPLY", k.m("MULTIPLY", k.m("MULTIPLY", k.edge, k.wear), .7 * much), k.ramp(k.noise(30), .4, .6), clamp=True)
    c = k.mix(rub, c, k.mix(.5, own, _lin("#d8d5cc")))
    c, d = k.dirt(c, 1.1)
    k.done(c, k.m("ADD", k.rough, k.m("MULTIPLY", k.m("ADD", pale, d), .6), clamp=True), 0.0, k.bump(k.noise(120, 1), .05, .001))


def _cloth(k, much):
    f = 2 * 3.14159 / .0022
    weave = k.m("MULTIPLY", k.m("SINE", k.m("MULTIPLY", k.u, f)), k.m("SINE", k.m("MULTIPLY", k.v, f)))
    pale = k.m("MULTIPLY", k.m("MULTIPLY", k.wear, .3), k.ramp(k.noise(2.2), .25, .7))
    c = k.shade(k.mix(pale, k.colour, _lin("#c2beb2")), k.num(k.ramp(k.noise(5), .3, .7), .85, 1.08))
    c, d = k.dirt(c, 1.2)
    h = k.m("ADD", k.m("MULTIPLY", weave, .1 * much), k.m("MULTIPLY", k.noise(7, 4), 1.0))
    k.done(c, k.rough, 0.0, k.bump(h, .4, .006), Specular_IOR_Level=.3)


def _rope(k, lay):
    a = k.m("ADD", k.m("DIVIDE", k.u, lay), k.m("DIVIDE", k.v, lay * 1.2))
    s = k.m("ABSOLUTE", k.m("SINE", k.m("MULTIPLY", a, 3.14159)))
    hair = k.noise(1.0, 2, (300, 300, 300))
    c = k.shade(k.colour, k.num(s, .45, 1.08))
    c = k.shade(c, k.num(hair, .8, 1.15))
    c = k.mix(k.m("MULTIPLY", k.wear, k.ramp(k.noise(3), .2, .7, .2, .62)), c, _lin("#7d7565"))
    k.done(c, k.rough, 0.0, k.bump(k.m("ADD", s, k.m("MULTIPLY", hair, .3)), .8, lay * .25), Specular_IOR_Level=.2)


def _lines(k, a, pitch, width):
    f = k.m("ABSOLUTE", k.m("SUBTRACT", k.m("FRACT", k.m("DIVIDE", a, pitch)), .5))
    return k.m("LESS_THAN", f, width / pitch / 2)


def _mesh(k, pitch):
    wire = .0045
    hole = k.m("MAXIMUM", _lines(k, k.u, pitch if pitch > .04 else .1, wire), _lines(k, k.v, pitch, wire))
    c = k.mix(k.m("MULTIPLY", k.wear, k.ramp(k.noise(7), .45, .65), clamp=True), k.colour, _lin("#6b4328"))
    k.done(c, k.rough, .7, alpha=hole)


def _net(k, pitch):
    a = k.m("MULTIPLY", k.m("ADD", k.u, k.v), .7071)
    b = k.m("MULTIPLY", k.m("SUBTRACT", k.u, k.v), .7071)
    k.done(k.shade(k.colour, k.num(k.tone, .8, 1.2)), k.rough, 0.0, alpha=k.m("MAXIMUM", _lines(k, a, pitch, .004), _lines(k, b, pitch, .004)))


def _grille(k, pitch):
    f = k.m("FRACT", k.m("DIVIDE", k.v, pitch))
    c = k.mix(k.ramp(f, .35, .5), k.colour, _lin("#070708"))
    k.done(k.dirt(c)[0], k.rough, .2, k.bump(f, .8, .01))


def _stripes(k, much):
    a = k.m("MULTIPLY", k.m("ADD", k.u, k.v), 1 / .22)
    other = _lin("#17181a") if k.rough and k.colour[2] < .1 else _lin("#a3201b")
    c = k.mix(k.m("GREATER_THAN", k.m("FRACT", a), .5), k.colour, other)
    c = k.mix(k.m("MULTIPLY", k.m("MULTIPLY", k.wear, .3), k.ramp(k.noise(2), .3, .7)), c, _lin("#a8a59c"))
    c, d = k.dirt(c)
    chip = _chips(k, much + .5)
    k.done(k.mix(chip, c, _lin("#5a4a3e")), k.num(chip, k.rough, .85), 0.0)


def _ink(k, much):
    off = k.m("MULTIPLY", k.m("SUBTRACT", k.m("ADD", k.m("MULTIPLY", k.noise(16, 4), .8), k.m("MULTIPLY", k.noise(60, 2), .2)), k.m("SUBTRACT", 1.02, k.m("MULTIPLY", k.wear, .56))), 9.0, clamp=True)
    k.done(k.colour, k.rough, 0.0, alpha=k.m("SUBTRACT", 1.0, off))


def _lens(k, glow):
    c, d = k.dirt(k.colour, .7)
    k.done(c, k.m("ADD", k.rough, k.m("MULTIPLY", d, .8), clamp=True), 0.0, Emission_Color=(*k.colour, 1.0), Emission_Strength=glow, Specular_IOR_Level=.8)


def _plain(k, _much):
    k.done(k.colour, k.rough, 0.0, Specular_IOR_Level=.1)


def _clear(k, alpha):
    c, d = k.dirt(k.colour)
    haze = k.m("MULTIPLY", k.wear, k.ramp(k.noise(3), .3, .7, .1, .45))
    k.done(c, k.m("ADD", k.rough, k.m("MULTIPLY", haze, .8)), 0.0, alpha=k.m("ADD", alpha, haze, clamp=True))


def _patch(k):
    """1 in the middle of a patch, 0 at its rim, ragged."""
    r = k.m("SQRT", k.m("ADD", k.m("MULTIPLY", k.u, k.u), k.m("MULTIPLY", k.v, k.v)))
    return k.m("SUBTRACT", k.m("SUBTRACT", 1.0, r), k.m("MULTIPLY", k.m("SUBTRACT", k.noise(9, 5), .5), .7))


def _oil(k, much):
    f = _patch(k)
    old = k.m("MULTIPLY", k.ramp(f, .02, .45), k.ramp(k.noise(20, 4), .2, .6, .55, 1.0))
    wet = k.m("SUBTRACT", 1.0, k.wear, clamp=True)
    k.done(k.colour, k.num(k.ramp(f, .3, .6), .75, k.num(wet, .55, .12)), 0.0, alpha=k.m("MULTIPLY", old, much))


def _mark(k, much):
    ends = k.ramp(k.m("ABSOLUTE", k.u), 1.0, .55)
    side = k.ramp(k.m("ABSOLUTE", k.v), 1.0, .75)
    ribs = k.num(_lines(k, k.v, .5, .36), .35, 1.0)
    n = k.ramp(k.m("ADD", k.m("MULTIPLY", k.noise(2.5, 4), .6), k.m("MULTIPLY", k.noise(35, 3), .4)), .38, .62)
    k.done(k.colour, k.rough, 0.0, alpha=k.m("MULTIPLY", k.m("MULTIPLY", k.m("MULTIPLY", ends, side), k.m("MULTIPLY", n, ribs)), much))


def _puddle(k, much):
    f = _patch(k)
    water = k.ramp(f, .10, .16)
    damp = k.m("MULTIPLY", k.ramp(f, -.1, .1), .45)
    k.done(k.colour, k.num(water, .6, k.rough), 0.0, alpha=k.m("MAXIMUM", k.m("MULTIPLY", water, much), damp), Specular_IOR_Level=.6)


def _leaf(k, _much):
    c = k.mix(k.tone, k.shade(k.colour, .7), k.shade(k.colour, 1.35))
    c = k.mix(k.m("MULTIPLY", k.wear, k.ramp(k.noise(6), .35, .7, 0, .7)), c, _lin("#9a8a4c"))
    k.done(k.shade(c, k.num(k.ramp(k.noise(25), .3, .7), .75, 1.2)), k.rough, 0.0, Specular_IOR_Level=.3)


FAMILIES = {"paint": _paint, "metal": _metal, "rust": _rust, "wire": _wire, "tread": _tread, "wood": _wood, "concrete": _concrete, "heap": _heap, "nets": _nets, "rubber": _rubber, "plastic": _plastic,
            "cloth": _cloth, "rope": _rope, "mesh": _mesh, "net": _net, "grille": _grille, "stripes": _stripes, "ink": _ink, "lens": _lens, "plain": _plain, "clear": _clear, "oil": _oil,
            "mark": _mark, "puddle": _puddle, "leaf": _leaf}


def material(word: str) -> bpy.types.Material:
    """The material of a look, one in the project."""
    name = PREFIX + word
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_yard_version") == VERSION:
        return mat
    family, colour, rough, much = LOOKS[word]
    if mat is None:
        mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    k = _Look(mat, colour, rough)
    FAMILIES[family](k, much)
    if colour:
        mat.diffuse_color = (*_lin(colour), 1.0)
    mat["fr_yard_version"] = VERSION
    return mat
