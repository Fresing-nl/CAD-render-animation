"""The surfaces inside a metro and a tram as shader nodes (task 0905h): cloth, floor, laminate, steel, scratched panes, displays that glow, people's clothes – true to size
from half a metre. The looks and which surface each has: ``core/vehicles/looks/saloon.py``. A point's place is the attribute "rest", metres, so a pattern keeps its size on
every part; how worn it is comes from the vehicle's own numbers (``fr_v_e1``: age, ``fr_v_r``: dirt), as its paint does (``vehicle_paint``). No pictures."""
from __future__ import annotations

from ..core.vehicles.looks import saloon
from .vehicle_paint import _Calc

VERSION = 5                          # raise it when a surface changes: the material is then made anew
KINDS = saloon.ROOM


def stamp(key: str):
    """What besides its numbers makes this look (``vehicles._made_as``)."""
    return (VERSION, KINDS[key]) if key in KINDS else None


class _Room:
    """The words the surfaces below are written in."""

    def __init__(self, b, key):
        from .vehicles import _mix, _own
        self.b, self.key, self.mix_ = b, key, _mix
        self.k = _Calc(b)
        self.at = b.attr("GEOMETRY", "rest", "Vector")
        self.age = b.split(_own(b, "e1"))[2]                          # 0 … 1
        self.dirt = b.split(_own(b, "r"))[0]
        self.col, self.rough, self.metal, self.coat, _t = saloon.LOOKS.get(key) or (saloon.GLASS[key], 0, 0, 0, 0)

    def mix(self, f, x, y):
        return self.mix_(self.b, f, x, y)

    def noise(self, scale, detail=2.0, rough=.5, at=None, stretch=None):
        at = self.at if at is None else at
        if stretch:
            at = self.b.v("MULTIPLY", at, stretch)
        nd = self.b.new("ShaderNodeTexNoise")
        self.b.put(nd.inputs["Vector"], at)
        for n, v in (("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            nd.inputs[n].default_value = v
        return nd.outputs[0]

    def cells(self, scale, at=None):
        """Grains: (distance to a grain's middle in cells, a chance number of its own)."""
        nd = self.b.new("ShaderNodeTexVoronoi")
        self.b.put(nd.inputs["Vector"], self.at if at is None else at)
        nd.inputs["Scale"].default_value = scale
        return nd.outputs["Distance"], self.b.split(nd.outputs["Color"])[0]

    def chance(self, at):
        nd = self.b.new("ShaderNodeTexWhiteNoise")
        self.b.put(nd.inputs["Vector"], at)
        return nd.outputs["Value"]

    def flat(self):
        """(u, v) in metres on the surface: the two directions it is widest in, so that a pattern keeps its size on every side of a part."""
        from .vehicle_paint import _face
        k, (x, y, z) = self.k, self.b.split(self.at)
        nx, ny, nz = (k.abs(q) for q in _face(self.b))
        side = k.mul(k.gt(ny, nx), k.gt(ny, nz))                       # looks to the left or right
        up = k.mul(k.gt(nz, nx), k.no(side))
        return k.pick(side, y, x), k.pick(up, z, x), (x, y, z)

    def bump(self, height, distance, strength=1.0, on=None):
        nd = self.b.new("ShaderNodeBump")
        nd.inputs["Distance"].default_value = distance
        self.b.put(nd.inputs["Strength"], strength)
        self.b.put(nd.inputs["Height"], height)
        if on is not None:
            self.b.put(nd.inputs["Normal"], on)
        return nd.outputs[0]

    def corner(self, far=.07):
        """1 deep in a corner, 0 on an open surface: where a mop never comes."""
        nd = self.b.new("ShaderNodeAmbientOcclusion", samples=4)
        nd.inputs["Distance"].default_value = far
        return self.b.m("SUBTRACT", 1.0, nd.outputs["AO"], clamp=True)

    def scratch(self, scale=2.2, long=26.0, thin=.0035, much=.5):
        """Fine lines two ways: 0 … 1. ``much`` = how much of the surface has them."""
        k, lines = self.k, []
        for i, turn in enumerate(((1.0, .35, .22), (.30, 1.0, -.45))):
            a = self.b.new("ShaderNodeVectorRotate", rotation_type="EULER_XYZ")
            self.b.put(a.inputs["Vector"], self.at)
            a.inputs["Rotation"].default_value = turn
            n = self.noise(scale * (1 + .3 * i), 3.0, .62, a.outputs[0], (long, 1.0, long))
            lines.append(self.b.m("SUBTRACT", 1.0, k.div(k.abs(k.sub(n, .5)), thin), clamp=True))
        there = self.b.step(self.noise(3.1, 3.0, .6), .72 - much * .42, .80 - much * .38)
        return k.mul(k.either(*lines), there)

    def shade(self, col, rough, metal=0.0, coat=0.0, normal=None, **more):
        p = self.b.new("ShaderNodeBsdfPrincipled")
        for n, v in {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .08, **more}.items():
            self.b.put(p.inputs[n], v)
        if normal is not None:
            self.b.put(p.inputs["Normal"], normal)
        return p.outputs[0]


def _soiled(r, col, rough, far=.07, much=1.0):
    """Dirt in the corners and a thin uneven film: (colour, roughness)."""
    k = r.k
    film = r.b.step(r.noise(5.5, 5.0, .66), .42, .78)
    how = k.add(k.add(.30, k.mul(r.dirt, 1.5)), k.mul(r.age, .5))
    d = r.b.m("MULTIPLY", k.add(k.mul(r.corner(far), k.add(.25, k.mul(film, .9)), how), k.mul(film, k.add(.02, k.mul(r.dirt, .22)))), much, clamp=True)
    return r.mix(d, col, (.045, .037, .028)), k.add(rough, k.mul(d, .30))


def _cloth(r):
    """Woven pile: rows of loops, small dashes in three more colours, flat and paler where people sit."""
    k, b = r.k, r.b
    u, v, _p = r.flat()
    a, c = .0150, .0085                                                # one dash's field
    row = k.floor(k.div(v, c))
    uu = k.add(k.div(u, a), k.mul(k.sub(row, k.mul(k.floor(k.div(row, 2.0)), 2.0)), .5))
    at = b.new("ShaderNodeCombineXYZ")
    b.put(at.inputs[0], k.floor(uu)), b.put(at.inputs[1], row)
    luck = r.chance(at.outputs[0])
    edge = k.mul(r.noise(900.0, 1.0), .10)
    fu, fv = k.abs(k.sub(k.fract(uu), .5)), k.abs(k.sub(k.fract(k.div(v, c)), .5))
    dash = k.mul(b.m("SUBTRACT", 1.0, b.step(k.add(fu, edge), .36, .43), clamp=True), b.m("SUBTRACT", 1.0, b.step(k.add(fv, edge), .19, .27), clamp=True))
    one, two, three = KINDS[r.key][1:]
    col = r.mix(k.mul(dash, k.gt(luck, .42)), r.col, one)
    col = r.mix(k.mul(dash, k.gt(luck, .80)), col, two)
    col = r.mix(k.mul(dash, k.gt(luck, .955)), col, three)
    loops = k.mul(b.m("SINE", k.mul(u, 2 * 3.14159 / .00125)), b.m("SINE", k.mul(v, 2 * 3.14159 / .0014)))
    pile = r.noise(1600.0, 2.0, .7)
    tuft = k.add(k.mul(loops, .22), pile)
    worn = b.m("MULTIPLY", b.step(r.noise(4.2, 3.0, .55), .40, .66), k.add(.22, k.mul(r.age, .75)), clamp=True)
    grey = b.new("ShaderNodeHueSaturation")
    grey.inputs["Saturation"].default_value, grey.inputs["Value"].default_value = .62, 1.35
    b.put(grey.inputs["Color"], col)
    col = r.mix(worn, r.mix(k.mul(b.step(tuft, .25, .85), .55), r.mix(.45, col, (0, 0, 0)), col), grey.outputs[0])
    stain = k.mul(b.step(r.noise(7.5, 4.0, .6), .64, .72), k.add(.10, k.mul(r.dirt, .7)))
    col = r.mix(stain, col, (.030, .026, .022))
    return r.shade(col, .93, normal=r.bump(tuft, .0009, k.sub(.75, k.mul(worn, .35))), **{"Sheen Weight": .38, "Sheen Roughness": .45, "Specular IOR Level": .22})


def _floor(r):
    """Sheet floor: flecks of three colours in a dull skin, dark marks of soles, dirt along the edges, duller where everybody walks."""
    k, b = r.k, r.b
    light, dark, blue = KINDS[r.key][1:]
    col, n = r.col, r.noise(1400.0, 2.0, .6)
    col = r.mix(k.mul(n, .5), col, tuple(q * .62 for q in r.col))
    for scale, share, tone in ((430.0, .11, light), (360.0, .12, dark), (300.0, .045, blue), (900.0, .10, light)):
        d, luck = r.cells(scale)
        col = r.mix(k.mul(k.gt(luck, 1.0 - share), b.m("SUBTRACT", 1.0, b.step(d, .28, .46), clamp=True), .8), col, tone)
    soles = k.mul(r.scratch(2.6, 5.0, .012, .45), k.add(.10, k.mul(r.age, .55)))
    walked = b.step(r.noise(1.7, 3.0, .5), .35, .68)
    col = r.mix(soles, col, (.012, .012, .013))
    col = r.mix(k.mul(walked, k.add(.05, k.mul(r.age, .16))), col, (.26, .25, .23))
    rough = k.add(k.add(r.rough, k.mul(walked, .10)), k.add(k.mul(soles, .15), k.mul(k.sub(r.noise(28.0, 4.0, .6), .5), .22)))
    col, rough = _soiled(r, col, rough, .10, 1.0)
    return r.shade(col, rough, coat=.06, normal=r.bump(k.add(k.mul(n, .6), k.mul(r.noise(9.0, 2.0), 1.4)), .00035, .6))


def _lino(r):
    """The old tram's: marbled, darker along the ribs, worn pale in the middle."""
    k, b = r.k, r.b
    pale, dark = KINDS[r.key][1:]
    n = r.noise(11.0, 6.0, .68, stretch=(1.0, 2.1, 1.0))
    col = r.mix(b.step(n, .36, .68), dark, r.col)
    col = r.mix(k.mul(b.step(r.noise(34.0, 5.0, .7), .52, .70), .55), col, pale)
    walked = b.step(r.noise(1.9, 3.0, .5), .38, .70)
    col = r.mix(k.mul(walked, k.add(.10, k.mul(r.age, .30))), col, (.27, .22, .17))
    col = r.mix(k.mul(r.scratch(2.6, 5.0, .010, .5), .45), col, (.022, .018, .014))
    col, rough = _soiled(r, col, k.add(r.rough, k.mul(k.sub(r.noise(24.0, 4.0, .6), .5), .25)), .05, 1.15)
    return r.shade(col, rough, coat=.05, normal=r.bump(r.noise(600.0, 3.0, .6), .0003, .5))


def _grit(r):
    """A strip one does not slip on: coloured grains in resin, dark where it is worn through."""
    k, b = r.k, r.b
    d, luck = r.cells(950.0)
    col = r.mix(k.mul(k.gt(luck, .86), .85), r.mix(k.mul(luck, .45), r.col, tuple(q * .45 for q in r.col)), (.03, .03, .03))
    worn = b.step(r.noise(26.0, 5.0, .7), .70, .82)
    col = r.mix(k.mul(worn, k.add(.35, k.mul(r.age, .6))), col, (.060, .050, .034))
    col, rough = _soiled(r, col, r.rough, .05)
    return r.shade(col, rough, normal=r.bump(k.no(d), .0007, .9))


def _laminate(r):
    """A smooth board with the finest pebble in its skin: smears, a few scratches, dirt where it meets the next."""
    k = r.k
    marks = k.mul(r.scratch(1.9, 30.0, .0030, .35), k.add(.10, k.mul(r.age, .55)))
    col = r.mix(marks, r.col, tuple(q * .45 for q in r.col))
    col = r.mix(k.mul(r.age, .30), col, (.52, .49, .40))
    rough = k.add(k.add(r.rough, k.mul(k.sub(r.noise(7.0, 5.0, .62), .5), .26)), k.mul(marks, .2))
    col, rough = _soiled(r, col, rough, .045, .80)
    return r.shade(col, rough, coat=r.coat, normal=r.bump(r.noise(1500.0, 2.0, .6), .00016, .55))


def _panel(r):
    """Glass-fibre: pressed, so never quite even; its gelcoat a little orange-peeled."""
    k = r.k
    rough = k.add(r.rough, k.mul(k.sub(r.noise(6.0, 4.0, .6), .5), .16))
    col = r.mix(k.mul(r.age, .30), r.col, (.60, .56, .45))
    return r.shade(col, rough, coat=r.coat, normal=r.bump(r.noise(260.0, 2.0, .5), .0003, .30, r.bump(r.noise(5.0, 1.0), .0040, .30)))


def _plastic(r):
    """Moulded: a leather-like grain, white where a key or a ring went over it."""
    k = r.k
    d, _l = r.cells(1150.0)
    marks = k.mul(r.scratch(2.4, 30.0, .0035, .5), k.add(.12, k.mul(r.age, .6)))
    col = r.mix(marks, r.col, tuple(min(1.0, q * 2.2 + .05) for q in r.col))
    col = r.mix(k.mul(r.noise(9.0, 5.0, .65), k.add(.06, k.mul(r.dirt, .25))), col, (.09, .078, .062))
    rough = k.add(r.rough, k.mul(k.sub(r.noise(12.0, 4.0, .6), .5), .24))
    return r.shade(col, rough, normal=r.bump(d, .00022, .55))


def _steel(r):
    """Ground stainless: a silky, uneven shine, dull smears of hands, hair-fine lines."""
    k = r.k
    hands = r.b.step(r.noise(13.0, 5.0, .66), .48, .70)
    fine = r.noise(420.0, 3.0, .75, stretch=(1.0, 1.0, 5.0))
    rough = k.add(k.add(r.rough, k.mul(k.sub(fine, .5), .16)), k.mul(hands, k.add(.07, k.mul(r.age, .10))))
    col = r.mix(k.mul(hands, k.add(.05, k.mul(r.age, .15))), r.col, tuple(q * .72 for q in r.col))
    marks = k.mul(r.scratch(3.0, 34.0, .0030, .55), k.add(.18, k.mul(r.age, .4)))
    return r.shade(r.mix(marks, col, (.78, .77, .75)), k.add(rough, k.mul(marks, .12)), 1.0, normal=r.bump(fine, .00008, .5))


def _powder(r):
    """Powder coat on a tube: fine orange peel, rubbed bright by hands, chipped to the steel when old."""
    k, b = r.k, r.b
    hands = b.step(r.noise(11.0, 5.0, .66), .46, .72)
    chips = k.mul(b.step(r.noise(95.0, 6.0, .72), .668, .682), b.step(r.noise(4.0, 2.0), .45, .60), b.step(r.age, .05, .45))
    col = r.mix(k.mul(hands, k.add(.10, k.mul(r.age, .22))), r.col, tuple(q * .60 + .02 for q in r.col))
    rough = k.add(r.rough, k.mul(k.sub(hands, .4), .16))
    return r.shade(r.mix(chips, col, (.34, .335, .32)), k.add(rough, k.mul(chips, .12)), k.mul(chips, .9), k.mul(k.no(chips), r.coat), r.bump(k.sub(r.noise(520.0, 1.5), k.mul(chips, 1.2)), .00025, .45))


def _rubber(r):
    k = r.k
    col = r.mix(k.mul(r.b.step(r.noise(14.0, 5.0, .66), .40, .75), k.add(.10, k.add(k.mul(r.dirt, .5), k.mul(r.age, .25)))), r.col, tuple(min(1.0, q * 1.5 + .045) for q in r.col))
    return r.shade(col, k.add(r.rough, k.mul(k.sub(r.noise(30.0, 4.0, .6), .5), .2)), normal=r.bump(r.noise(800.0, 3.0, .65), .00025, .5), **{"Specular IOR Level": .35})


def _pane(r):
    """A pane one looks through from both sides, with the scratches and smears of years: they catch the light, the rest is clear."""
    k, b = r.k, r.b
    face = b.new("ShaderNodeNewGeometry").outputs["Backfacing"]
    fr = b.new("ShaderNodeFresnel")                                    # (Cycles turns the IOR round on a back face, which made it a mirror: "pane")
    b.put(fr.inputs["IOR"], b.m("ADD", b.m("MULTIPLY", face, 1 / 1.52 - 1.52), 1.52))
    smear = b.step(r.noise(6.5, 5.0, .64), .46, .74)
    gl = b.new("ShaderNodeBsdfAnisotropic")
    b.put(gl.inputs["Roughness"], k.mul(smear, .10))
    t = b.new("ShaderNodeBsdfTransparent")
    b.put(t.inputs["Color"], r.col)
    mx = b.new("ShaderNodeMixShader")
    b.put(mx.inputs[0], b.m("MULTIPLY", fr.outputs[0], 1.6, clamp=True))
    b.put(mx.inputs[1], t.outputs[0]), b.put(mx.inputs[2], gl.outputs[0])
    white = b.new("ShaderNodeBsdfPrincipled")
    white.inputs["Base Color"].default_value, white.inputs["Roughness"].default_value = (.72, .74, .74, 1), .45
    lines = k.either(k.mul(r.scratch(2.0, 30.0, .0024, .45), .42), k.mul(r.scratch(5.0, 22.0, .0030, .30), .30))
    much = b.m("ADD", k.mul(lines, k.add(.35, k.mul(r.age, .9))), k.mul(smear, k.add(.006, k.add(k.mul(r.dirt, .05), k.mul(r.age, .02)))), clamp=True)
    out = b.new("ShaderNodeMixShader")
    b.put(out.inputs[0], much), b.put(out.inputs[1], mx.outputs[0]), b.put(out.inputs[2], white.outputs[0])
    return out.outputs[0]


def _paper(r):
    k = r.k
    return r.shade(r.mix(k.mul(r.age, .25), r.col, tuple(q * .8 + .06 * w for q, w in zip(r.col, (1.0, .9, .6)))), k.add(r.rough, k.mul(k.sub(r.noise(18.0, 3.0), .5), .18)), coat=r.coat)


def _wood(r):
    """A printed wood board under clear lacquer: long grain along the height."""
    k, b = r.k, r.b
    dark = KINDS[r.key][1]
    n = r.noise(9.0, 5.0, .62, stretch=(5.0, 5.0, .55))
    lines = b.m("SINE", k.mul(k.add(n, k.mul(r.noise(2.2, 2.0, stretch=(1.0, 1.0, .25)), 2.4)), 58.0))
    pores = b.step(r.noise(150.0, 3.0, .7, stretch=(6.0, 6.0, .22)), .56, .70)
    col = r.mix(k.mul(k.add(lines, 1.0), .34), r.col, dark)
    col = r.mix(k.mul(pores, .55), col, tuple(q * .5 for q in dark))
    marks = k.mul(r.scratch(1.9, 30.0, .0030, .4), k.add(.10, k.mul(r.age, .5)))
    col, rough = _soiled(r, r.mix(marks, col, (.42, .27, .15)), k.add(r.rough, k.mul(k.sub(r.noise(7.0, 4.0, .6), .5), .22)), .045, .8)
    return r.shade(col, rough, coat=r.coat, normal=r.bump(k.no(pores), .0001, .4))


def _screen(r):
    k = r.k
    return r.shade(r.col, k.add(r.rough, k.mul(r.b.step(r.noise(9.0, 5.0, .65), .48, .74), .14)), **{"Specular IOR Level": .55})


def _lit(r):
    """What a display shows: it glows by itself, evenly."""
    s = r.b.new("ShaderNodeEmission")
    r.b.put(s.inputs[0], r.col)
    s.inputs[1].default_value = KINDS[r.key][1]
    return s.outputs[0]


def _skin(r):
    k = r.k
    blush = r.b.step(r.noise(16.0, 3.0, .6), .42, .72)
    col = r.mix(k.mul(blush, .30), r.col, tuple(q * w for q, w in zip(r.col, (1.02, .72, .70))))
    return r.shade(col, k.add(r.rough, k.mul(k.sub(r.noise(60.0, 3.0), .5), .16)), normal=r.bump(r.noise(1500.0, 3.0, .7), .00018, .45),
                   **{"Subsurface Weight": .10, "Subsurface Radius": (.010, .004, .002), "Subsurface Scale": 1.0, "Specular IOR Level": .38})


def _hair(r):
    """Strands: thin light and dark lines from the crown down."""
    k = r.k
    n = k.add(k.mul(r.noise(210.0, 3.0, .7, stretch=(3.2, 3.2, .16)), .6), k.mul(r.noise(46.0, 3.0, .6, stretch=(2.4, 2.4, .30)), .4))
    col = r.mix(r.b.step(n, .36, .66), tuple(q * .28 for q in r.col), tuple(min(1.0, q * 1.75) for q in r.col))
    return r.shade(col, k.add(r.rough, k.mul(k.sub(n, .5), .25)), normal=r.bump(n, .0045, .8), **{"Specular IOR Level": .28})


def _woven(kind):
    """Clothes: (weave's step in metres, how the threads run, depth, sheen)."""
    step, slant, deep, sheen = {"denim": (.0011, 1.0, .0003, .06), "twill": (.0009, 1.0, .0002, .05), "wool": (.0022, .0, .0007, .12), "knit": (.0040, .0, .0014, .12), "nylon": (.0007, .0, .0001, .10)}[kind]

    def make(r):
        k, b = r.k, r.b
        u, v, _p = r.flat()
        a, c = k.mul(u, 6.28318 / step), k.mul(v, 6.28318 / step)
        rib = b.m("SINE", k.add(a, c)) if slant else k.mul(b.m("SINE", a), b.m("SINE", c)) if kind != "knit" else k.mul(b.m("ABSOLUTE", b.m("SINE", k.mul(a, .5))), k.add(.6, k.mul(b.m("SINE", k.add(c, k.abs(b.m("SINE", k.mul(a, .5))))), .4)))
        fuzz = r.noise(900.0, 3.0, .75)
        tone = k.add(k.mul(rib, .30), fuzz)
        col = r.mix(b.step(tone, .20, .85), tuple(q * .55 for q in r.col), tuple(min(1.0, q * 1.35 + .004) for q in r.col))
        if kind == "denim":                                            # washed pale over the thighs and knees
            col = r.mix(k.mul(b.step(r.noise(6.0, 3.0, .6), .42, .74), .38), col, tuple(min(1.0, q * 2.6 + .03) for q in r.col))
        return r.shade(col, r.rough, normal=r.bump(tone, deep, .8, r.bump(r.noise(14.0, 3.0, .55), .012, .30)), **{"Sheen Weight": sheen, "Sheen Roughness": .4, "Specular IOR Level": .25 if kind != "nylon" else .5})
    return make


def _leather(r):
    k = r.k
    d, _l = r.cells(420.0)
    return r.shade(r.mix(k.mul(r.b.step(r.noise(12.0, 5.0, .6), .45, .75), .4), r.col, tuple(min(1.0, q * 2.0 + .01) for q in r.col)), k.add(r.rough, k.mul(k.sub(r.noise(20.0, 3.0), .5), .25)), coat=r.coat, normal=r.bump(d, .0005, .55))


SURFACE = {"cloth": _cloth, "floor": _floor, "lino": _lino, "grit": _grit, "laminate": _laminate, "panel": _panel, "plastic": _plastic, "steel": _steel, "powder": _powder, "rubber": _rubber, "pane": _pane,
           "paper": _paper, "wood": _wood, "screen": _screen, "lit": _lit, "skin": _skin, "hair": _hair, "leather": _leather, **{k: _woven(k) for k in ("denim", "twill", "wool", "knit", "nylon")}}


def surface(b, key: str):
    """The shader of the look ``key`` (a name of ``KINDS``)."""
    return SURFACE[KINDS[key][0]](_Room(b, key))
