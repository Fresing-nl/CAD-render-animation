"""1034a - the materials, all worked out from formulas at a true scale (mm of the ``rest`` place, see kit.py).

Each is one Principled surface with what the real one has: grain with a depth in mm, wear on edges (bare metal, rubbed gloss),
dirt in the hollows, dust on what faces up, and a tone that is never quite even.
"""
import bpy


class B:
    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self._rest = None

    def n(self, kind, **k):
        x = self.t.nodes.new("ShaderNode" + kind)
        for a, v in k.items():
            setattr(x, a, v)
        return x

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        elif sock.type == "RGBA" and not isinstance(v, (int, float)):
            sock.default_value = (*v[:3], 1)
        elif sock.type in ("RGBA", "VECTOR") and isinstance(v, (int, float)):
            sock.default_value = (v, v, v) if sock.type == "VECTOR" else (v, v, v, 1)
        else:
            sock.default_value = v

    def op(self, o, *a, clamp=False):
        x = self.n("Math", operation=o, use_clamp=clamp)
        for i, v in enumerate(a):
            self.put(x.inputs[i], v)
        return x.outputs[0]

    def add(self, *a):
        r = a[0]
        for v in a[1:]:
            r = self.op("ADD", r, v)
        return r

    def mul(self, *a):
        r = a[0]
        for v in a[1:]:
            r = self.op("MULTIPLY", r, v)
        return r

    def inv(self, a):
        return self.op("SUBTRACT", 1., a)

    def vec(self, o, a, b=None):
        x = self.n("VectorMath", operation=o)
        self.put(x.inputs[0], a)
        if o == "SCALE":
            self.put(x.inputs["Scale"], b)
        elif b is not None:
            self.put(x.inputs[1], b)
        return x.outputs["Value"] if o in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else x.outputs[0]

    def attr(self, name):
        return self.n("Attribute", attribute_name=name)

    def rest(self, k=None):
        if self._rest is None:
            self._rest = self.attr("rest").outputs["Vector"]
        return self._rest if k is None else self.vec("MULTIPLY", self._rest, k)

    def xyz(self, v):
        x = self.n("SeparateXYZ")
        self.put(x.inputs[0], v)
        return x.outputs

    def comb(self, x=0, y=0, z=0):
        c = self.n("CombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(c.inputs[i], v)
        return c.outputs[0]

    def noise(self, size, detail=2., rough=.5, k=None, vec=None, distortion=0., w=None):
        x = self.n("TexNoise", noise_dimensions="4D" if w is not None else "3D")
        self.put(x.inputs["Vector"], vec if vec is not None else self.rest(k))
        self.put(x.inputs["Scale"], 1. / size)
        self.put(x.inputs["Detail"], detail)
        self.put(x.inputs["Roughness"], rough)
        self.put(x.inputs["Distortion"], distortion)
        if w is not None:
            self.put(x.inputs["W"], w)
        return x.outputs[0]

    def cells(self, size, feature="F1", k=None, vec=None, random=1., out=0):
        x = self.n("TexVoronoi", feature=feature)
        self.put(x.inputs["Vector"], vec if vec is not None else self.rest(k))
        self.put(x.inputs["Scale"], 1. / size)
        self.put(x.inputs["Randomness"], random)
        return x.outputs[out]

    def step(self, x, a, b, lo=0., hi=1.):
        r = self.n("MapRange", interpolation_type="SMOOTHSTEP")
        for i, v in zip(range(5), (x, a, b, lo, hi)):
            self.put(r.inputs[i], v)
        return r.outputs[0]

    def mix(self, f, a, b, mode="MIX"):
        x = self.n("Mix", data_type="RGBA", blend_type=mode)
        self.put(x.inputs[0], f), self.put(x.inputs[6], a), self.put(x.inputs[7], b)
        return x.outputs[2]

    def lerp(self, f, a, b):
        x = self.n("Mix", data_type="FLOAT")
        self.put(x.inputs[0], f), self.put(x.inputs[2], a), self.put(x.inputs[3], b)
        return x.outputs[0]

    def hollow(self, mm, samples=2):
        """0 in the open .. 1 deep in a corner."""
        x = self.n("AmbientOcclusion", samples=samples)
        self.put(x.inputs["Distance"], mm * .001)
        return self.op("SUBTRACT", 1., x.outputs["AO"])

    def edges(self, mm, samples=2):
        """1 on an outer edge where hands and ground rub."""
        x = self.n("Bevel", samples=samples)
        self.put(x.inputs["Radius"], mm * .001)
        g = self.n("NewGeometry")
        d = self.vec("DOT_PRODUCT", x.outputs[0], g.outputs["Normal"])
        return self.mul(self.step(d, .995, .90), self.inv(self.step(self.hollow(mm * 1.6), .25, .6)))

    def up(self):
        return self.xyz(self.n("NewGeometry").outputs["Normal"])[2]

    def bump(self, height, mm, normal=None, strength=1.):
        x = self.n("Bump")
        self.put(x.inputs["Height"], height), self.put(x.inputs["Distance"], mm * .001), self.put(x.inputs["Strength"], strength)
        self.put(x.inputs["Normal"], normal)
        return x.outputs[0]

    def out(self, **k):
        p = self.n("BsdfPrincipled")
        names = dict(color="Base Color", rough="Roughness", metal="Metallic", normal="Normal", coat="Coat Weight", coat_rough="Coat Roughness", coat_normal="Coat Normal",
                     sheen="Sheen Weight", sheen_rough="Sheen Roughness", sheen_tint="Sheen Tint", ior="IOR", spec="Specular IOR Level", trans="Transmission Weight", alpha="Alpha",
                     aniso="Anisotropic", tangent="Tangent", sss="Subsurface Weight", sss_radius="Subsurface Radius", sss_scale="Subsurface Scale",
                     glow="Emission Color", glow_strength="Emission Strength")
        for a, v in k.items():
            self.put(p.inputs[names[a]], v)
        o = self.n("OutputMaterial")
        self.t.links.new(p.outputs[0], o.inputs[0])
        return self.m


def dusty(b, colour, rough, amount, tint=(.36, .31, .25), size=30, hollow=6, film=.30):
    """Dust on what faces up and dirt in the corners, in clouds, never even."""
    if not amount:
        return colour, rough
    n = b.noise(size, 5, .62)
    up = b.step(b.up(), .15, 1.)
    # a thin veil of fine grains, wiped here and there, with single motes on it
    grain = b.noise(.55, 3, .75)
    motes = b.mul(b.step(b.cells(2.3), .16, .06), b.step(b.noise(7, 2), .52, .6))
    veil = b.mul(b.lerp(b.step(n, .2, .85), .35, .75), b.lerp(b.step(grain, .32, .72), .25, 1.))
    lie = b.mul(up, b.op("MAXIMUM", veil, motes), amount)
    deep = b.mul(b.step(b.hollow(hollow), .25, .85), b.step(n, .25, .6), min(1., amount * 1.6))
    # a film on the standing faces too, wiped off in broad strokes
    side = b.mul(b.step(b.noise(size * 2.6, 6, .68, k=(1, 1, .6)), .40, .78), b.lerp(b.step(grain, .3, .7), .45, 1.), amount * film)
    f = b.op("MAXIMUM", b.op("MAXIMUM", lie, deep), side)
    return b.mix(f, colour, tint), b.lerp(f, rough, .85)


# ---------------------------------------------------------------- metal
def paint(name, colour, rough=.22, peel=.02, chips=.3, dust=.25, coat=.6, under=(.32, .31, .30), rust=.0, flake=0.):
    """Sprayed or powder coated steel: orange peel, chipped edges, hair scratches."""
    b = B(name)
    n = b.noise(9, 6, .68)
    e = b.edges(.9)
    chip = b.mul(b.step(b.add(b.mul(e, .62), b.mul(n, .55)), 1.03 - .28 * chips, 1.07 - .28 * chips), 1. if chips else 0.)
    r = b.lerp(b.step(b.noise(45, 4, .6), .3, .75), rough * .8, rough * 1.5)
    tone = b.mix(b.mul(b.noise(70, 3), .5), colour, [c * .82 for c in colour])
    hair = b.mul(b.step(b.noise(.55, 2, .5, k=(.02, 1, 1), distortion=.5), .68, .78), b.step(b.noise(30, 3), .35, .6))
    r = b.lerp(b.mul(hair, .4), r, .5)
    metal = b.mix(b.mul(b.step(n, .4, .7), rust), under, (.16, .055, .018))
    col, r = dusty(b, tone, r, dust)
    col = b.mix(chip, col, metal)
    h = b.add(b.mul(b.noise(1.6, 1.5, .4), 1.), b.mul(chip, -2.), b.mul(hair, -.25))
    return b.out(color=col, rough=b.lerp(chip, r, .45), metal=b.mul(chip, 1. - rust * .7), coat=b.mul(b.inv(chip), coat), coat_rough=.06, normal=b.bump(h, peel))


def enamel(name, colour, pits=.35, dust=.12, speck=0., greasy=0.):
    """Vitreous enamel on pressed steel: glass, slightly wavy, with pinholes and a thin dark rim."""
    b = B(name)
    wave = b.noise(5.5, 2, .5)
    pin = b.step(b.cells(7.), .05, .03)
    pin = b.mul(pin, b.step(b.noise(40), .5, .6), pits)
    tone = b.mix(b.step(b.noise(120, 3), .3, .7), colour, [min(1, c * 1.25 + .002) for c in colour])
    if speck:
        tone = b.mix(b.mul(b.step(b.cells(2.3), .16, .10), speck), tone, (.55, .55, .55))
    r = b.lerp(b.step(b.noise(38, 6, .7), .4, .8), .05, .10)
    if greasy:
        g = b.step(b.noise(26, 6, .66, k=(1, .25, 1)), .45, .7)
        tone = b.mix(b.mul(g, greasy), tone, (.035, .018, .008))
        r = b.lerp(b.mul(g, greasy), r, .42)
    col, r = dusty(b, tone, r, dust, size=60)
    e = b.edges(.7)
    col = b.mix(b.mul(e, .3), col, (.012, .012, .012))
    return b.out(color=col, rough=r, coat=.3, coat_rough=.03, ior=1.55, normal=b.bump(b.add(wave, b.mul(b.noise(1.9, 1.5, .45), .07), b.mul(pin, -4.)), .06))


def metal(name, colour=(.62, .61, .59), rough=.18, brushed=0., pits=0., pit_colour=(.16, .08, .035), dust=.15, uneven=.35, stain=0., grain=None, cast=0.):
    """Bare or plated metal. brushed = depth of the lines along x (mm); pits = rust freckles; cast = roughness of the mould (mm)."""
    b = B(name)
    big = b.noise(26, 5, .65)
    r = b.lerp(b.step(big, .3, .72), rough * (1 - uneven), rough * (1 + uneven))
    col = b.mix(b.mul(big, .35), colour, [c * .72 for c in colour])
    h, depth = b.noise(4, 2), .004
    if brushed:
        h, depth = b.noise(grain or .35, 3, .6, k=(.012, 1, 1)), brushed
        r = b.add(r, b.mul(b.op("SUBTRACT", h, .5), .25))
    if cast:
        h, depth = b.add(b.noise(.9, 4, .7), b.mul(b.noise(6, 2), .8)), cast
    if stain:
        s = b.step(b.noise(34, 6, .7), .5, .75)
        col = b.mix(b.mul(s, stain), col, (.17, .115, .06))
        r = b.lerp(b.mul(s, stain), r, .5)
    m = 1.
    if pits:
        p = b.mul(b.step(b.cells(1.7, k=(1, 1, 1)), .30, .12), b.step(b.add(b.noise(17, 4, .6), b.mul(b.hollow(5), .35)), .60 - pits * .15, .74 - pits * .15))
        col = b.mix(p, col, pit_colour)
        r = b.lerp(p, r, .9)
        m = b.inv(b.mul(p, .85))
        h = b.add(h, b.mul(p, -.5))
    col, r = dusty(b, col, r, dust)
    return b.out(color=col, rough=r, metal=m, normal=b.bump(h, depth))


def chrome(name="chrome", wear=.25, dust=.12):
    return metal(name, (.66, .67, .68), .075, pits=wear, dust=dust, uneven=.55)


def zinc(name="zinc", dust=.25, wear=.3):
    b = B(name)
    s = b.cells(3.2, out=1)
    t = b.xyz(s)[0]
    col = b.mix(t, (.42, .43, .44), (.60, .61, .61))
    col = b.mix(b.mul(b.step(b.noise(14, 5, .7), .52, .75), wear), col, (.30, .25, .19))
    col, r = dusty(b, col, b.lerp(t, .28, .42), dust)
    return b.out(color=col, rough=r, metal=.94, normal=b.bump(b.noise(1.2, 3), .01))


# ---------------------------------------------------------------- plastic, rubber, glass
def plastic(name, colour, rough=.42, grain=.55, depth=.02, shine=.35, dust=.25, sss=0.):
    """Moulded plastic: an eroded mould's texture, polished where fingers go."""
    b = B(name)
    h = b.add(b.noise(grain, 3, .62), b.mul(b.cells(grain * 1.3), .6)) if depth else b.noise(8, 2)
    e = b.edges(1.1)
    rub = b.mul(b.op("MAXIMUM", b.mul(e, .9), b.step(b.noise(24, 4), .5, .8)), shine)
    r = b.lerp(rub, rough, rough * .5)
    col = b.mix(b.mul(b.noise(55, 3), .4), colour, [c * .78 for c in colour])
    col = b.mix(b.mul(e, .10), col, [min(1, c * 2.2 + .02) for c in colour])
    col, r = dusty(b, col, r, dust, size=22, hollow=3)
    return b.out(color=col, rough=r, ior=1.5, sss=sss, sss_scale=.002, normal=b.bump(h, max(depth, .004), strength=b.lerp(rub, 1., .55)))


def rubber(name, colour=(.018, .018, .019), rough=.62, dust=.4, grain=.4, depth=.02, tint=(.30, .27, .23), size=16):
    b = B(name)
    n = b.noise(size, 5, .65)
    col = b.mix(b.step(n, .3, .8), colour, [c * 1.7 + .006 for c in colour])
    r = b.lerp(n, rough * .85, rough * 1.15)
    col, r = dusty(b, col, r, dust, tint, size, hollow=2.5)
    return b.out(color=col, rough=r, ior=1.48, spec=.4, normal=b.bump(b.noise(grain, 3, .6), depth))


def glass(name, colour=(1, 1, 1), rough=.0, ior=1.49):
    b = B(name)
    return b.out(color=colour, rough=b.add(rough, b.mul(b.step(b.noise(14, 5, .7), .45, .8), .06)), trans=1., ior=ior)


def light(name, colour, strength=3.):
    b = B(name)
    return b.out(color=[c * .2 for c in colour], rough=.4, glow=colour, glow_strength=strength)


def ink(name, colour, rough=.5):
    b = B(name)
    f = b.mul(b.step(b.noise(1.4, 4, .7), .62, .72), .25)
    return b.out(color=b.mix(f, colour, [c * .6 for c in colour]), rough=rough)


# ---------------------------------------------------------------- hide, cloth, thread
def leather(name, colour, dark, grain=1.15, depth=.10, rough=.52, soil=.5, crease=.6, rub=.5, coat=0., soil_colour=(.085, .042, .020), rumple=0., gunn=None):
    """Grain leather. Attributes the shape may bring: ``touch`` 0..1 where hands darken and polish it, ``fold`` 0..1 where it creases."""
    b = B(name)
    warp = b.vec("ADD", b.rest(), b.vec("SCALE", b.n("TexNoise").outputs[1], 0.))
    j = b.n("TexNoise")
    b.put(j.inputs["Vector"], b.rest()), b.put(j.inputs["Scale"], 1 / (grain * 3.2)), b.put(j.inputs["Detail"], 2.)
    warp = b.vec("ADD", b.rest(), b.vec("SCALE", b.vec("SUBTRACT", j.outputs[1], (.5, .5, .5)), grain * 1.7))
    size = b.noise(48, 2)
    cell = b.cells(grain, "DISTANCE_TO_EDGE", vec=warp)
    fine = b.cells(grain * .42, "DISTANCE_TO_EDGE", vec=warp)
    pebble = b.op("MINIMUM", b.step(cell, .0, .22), b.lerp(b.step(size, .4, .65), 1., b.step(fine, -.05, .25)))
    fold = b.attr("fold").outputs["Fac"]
    run = b.vec("MULTIPLY", warp, (1., .30, 1.))
    wr = b.op("ABSOLUTE", b.op("SUBTRACT", b.noise(6.5, 3, .55, vec=run), .5))
    wrinkle = b.inv(b.step(wr, .0, .055))
    wrinkle = b.mul(wrinkle, b.op("MULTIPLY_ADD", fold, .9, .16 * crease, clamp=True))
    big = b.step(b.noise(19, 3, .6), .3, .7)                    # tight grain on the back of the hide, loose on its belly
    h = b.add(b.mul(pebble, b.lerp(big, .55, 1.)), b.mul(wrinkle, -1.5 * crease), b.mul(b.noise(.25, 2), .18))
    rum = 0.
    if rumple:                                   # creases a hand has pressed in, mm deep: sharp valleys, round backs, running across the hand
        v1 = b.op("ABSOLUTE", b.op("SUBTRACT", b.noise(17, 2.5, .5, k=(.55, 1., 1.), distortion=.35), .5))
        v2 = b.op("ABSOLUTE", b.op("SUBTRACT", b.noise(7.5, 2., .5, k=(.6, 1., 1.), distortion=.3), .5))
        much = b.op("MULTIPLY_ADD", fold, .8, .35, clamp=True)
        rum = b.mul(b.add(b.mul(b.inv(b.step(v1, 0., .10)), 1.), b.mul(b.inv(b.step(v2, 0., .09)), .42)), much)
        h = b.add(h, b.mul(rum, -rumple / depth))
    seam = 0.
    if gunn:                                     # (half width, y, rise): a turned seam across the piece, the far side standing a little proud of it
        x, y, z = b.xyz(b.rest())
        q = b.op("DIVIDE", x, gunn[0])
        d = b.op("SUBTRACT", y, b.op("MULTIPLY_ADD", b.mul(q, q), gunn[2], gunn[1]))
        on = b.mul(b.inv(b.step(b.op("ABSOLUTE", x), gunn[0] - 2., gunn[0] + 1.)), b.op("LESS_THAN", y, 200.))
        seam = b.mul(b.inv(b.step(b.op("ABSOLUTE", d), .1, 1.5)), on)
        proud = b.mul(b.step(d, .3, 1.6), b.inv(b.step(d, 3., 14.)), on)
        pull = b.mul(b.op("ABSOLUTE", b.op("SUBTRACT", b.noise(1., 2, vec=b.comb(b.op("DIVIDE", x, 4.2), b.op("DIVIDE", y, 26.), 3.)), .5)), b.inv(b.step(b.op("ABSOLUTE", d), 2., 13.)), on)
        h = b.add(h, b.mul(seam, -1.5 / depth), b.mul(proud, .55 / depth), b.mul(pull, 1.4 / depth))
    touch = b.attr("touch").outputs["Fac"]
    cloud = b.noise(30, 6, .66)
    dirt = b.step(b.add(b.mul(touch, .85), b.mul(cloud, .45), b.mul(fold, .22), b.mul(b.hollow(4), .5), b.mul(rum, .30)), .62, 1.30)
    dirt = b.op("MAXIMUM", b.mul(dirt, soil), b.mul(seam, .8)) if gunn else b.mul(dirt, soil)
    tone = b.mix(b.step(b.noise(75, 4), .25, .75), colour, dark)
    tone = b.mix(b.mul(b.inv(pebble), .42), tone, dark)
    pore = b.mul(b.step(b.cells(grain * .8, vec=warp), .13, .07), .35)
    tone = b.mix(b.add(pore, b.mul(wrinkle, .45)), tone, [c * .55 for c in dark])
    tone = b.mix(dirt, tone, soil_colour)
    e = b.edges(1.2)
    tone = b.mix(b.mul(e, .35), tone, [min(1, c * 1.25) for c in colour])
    r = b.lerp(b.mul(dirt, rub), rough, rough * .62)
    r = b.lerp(b.mul(b.inv(pebble), .5), r, .8)
    return b.out(color=tone, rough=r, ior=1.45, spec=.42, coat=coat, coat_rough=.25, sheen=.06, normal=b.bump(h, depth))


def suede(name, colour, depth=.12):
    """The flesh side: a nap that lies this way and that."""
    b = B(name)
    n = b.noise(12, 4, .6)
    f = b.noise(.45, 3, .7)
    col = b.mix(b.step(n, .35, .7), colour, [c * .68 for c in colour])
    col = b.mix(b.mul(f, .5), col, [min(1, c * 1.2) for c in colour])
    return b.out(color=col, rough=.95, sheen=.45, sheen_rough=.45, spec=.15, normal=b.bump(f, depth))


def _weave(b, pitch, k=(1, 1)):
    """Plain weave: height 0..1 and which thread lies on top."""
    x, y, _ = b.xyz(b.rest())
    wob = b.n("TexNoise")
    b.put(wob.inputs["Vector"], b.rest((.05, .05, .05))), b.put(wob.inputs["Detail"], 3.)
    wx, wy, _ = b.xyz(wob.outputs[1])
    u = b.add(b.op("DIVIDE", x, pitch * k[0]), b.mul(wx, 2.2))
    v = b.add(b.op("DIVIDE", y, pitch * k[1]), b.mul(wy, 2.2))
    fu, fv = b.op("FRACT", u), b.op("FRACT", v)
    over = b.op("MODULO", b.op("ABSOLUTE", b.add(b.op("FLOOR", u), b.op("FLOOR", v))), 2.)
    half = lambda f: b.op("SQRT", b.op("MAXIMUM", 0., b.op("SUBTRACT", 1., b.op("POWER", b.op("ABSOLUTE", b.op("SUBTRACT", b.mul(f, 2.), 1.)), 2.))))
    au, av = half(fu), half(fv)
    top = b.lerp(over, b.mul(av, b.lerp(.35, 1., au)), b.mul(au, b.lerp(.35, 1., av)))
    return top, over, b.op("FLOOR", u), b.op("FLOOR", v)


def canvas(name, colour, dark, pitch=.72, depth=.22, wax=0., soil=.4, sheen=.25, fuzz=.4, rumple=0.):
    """Cotton duck: threads of a true size, thick and thin ones, faded on edges, dirty below and in the folds."""
    b = B(name)
    top, over, iu, iv = _weave(b, pitch)
    slub = b.noise(1., 2, vec=b.comb(b.mul(iu, .37), b.mul(b.xyz(b.rest())[1], .03), 1.), k=None)
    slub2 = b.noise(1., 2, vec=b.comb(b.mul(b.xyz(b.rest())[0], .03), b.mul(iv, .37), 5.), k=None)
    th = b.lerp(over, slub2, slub)
    col = b.mix(b.step(th, -.25, 1.25), dark, colour)
    col = b.mix(b.mul(b.inv(top), .85), col, [c * .28 for c in dark])
    big = b.noise(60, 5, .6)
    col = b.mix(b.mul(b.step(big, .35, .75), .2), col, [min(1, c * 1.22 + .01) for c in colour])
    e = b.edges(2.4)
    col = b.mix(b.mul(e, .42), col, [min(1, c * 1.7 + .03) for c in colour])
    dirt = b.mul(b.step(b.add(b.mul(b.hollow(9), .5), b.mul(b.noise(33, 6, .68), .9), b.mul(b.attr("touch").outputs["Fac"], .55)), .62, 1.1), soil)
    col = b.mix(dirt, col, (.055, .045, .034))
    rum = 0.
    if rumple:                                   # the memory of old folds, mm deep: long soft creases, their backs rubbed pale
        v1 = b.op("ABSOLUTE", b.op("SUBTRACT", b.noise(58, 2, .42, k=(.38, 1., 1.)), .5))
        v2 = b.op("ABSOLUTE", b.op("SUBTRACT", b.noise(21, 1.5, .4, k=(.5, 1., 1.)), .5))
        keep = b.step(b.noise(80, 2), .38, .62)
        ridge = b.add(b.inv(b.step(v1, 0., .13)), b.mul(b.inv(b.step(v2, 0., .12)), .3))
        rum = b.mul(ridge, keep)
        col = b.mix(b.mul(rum, .12), col, [min(1, c * 1.45 + .02) for c in colour])
    lint = b.mul(b.noise(.18, 2, .6, k=(1, .3, 1)), fuzz)
    r = b.lerp(b.mul(b.step(big, .3, .7), wax), .92, .5)
    return b.out(color=col, rough=r, sheen=sheen, sheen_rough=.5, spec=.25, normal=b.bump(b.add(top, b.mul(lint, .35), b.mul(th, .3), b.mul(rum, rumple / depth) if rumple else 0.), depth))


def web(name, colour, dark, pitch=1.6, depth=.35, soil=.35):
    """Woven strap, x along it: a herringbone rib with a bound edge."""
    b = B(name)
    x, y, _ = b.xyz(b.rest())
    zig = b.op("PINGPONG", b.op("DIVIDE", y, pitch * 4), 1.)
    u = b.op("FRACT", b.add(b.op("DIVIDE", x, pitch), b.mul(zig, 2.)))
    v = b.op("FRACT", b.op("DIVIDE", y, pitch * .8))
    hu = b.op("SINE", b.mul(u, 3.14159))
    hv = b.op("SINE", b.mul(v, 3.14159))
    h = b.op("SQRT", b.op("MAXIMUM", 0., b.mul(hu, b.lerp(.5, 1., hv))))
    n = b.noise(28, 5, .6)
    col = b.mix(b.mul(b.inv(h), .75), b.mix(b.step(n, .3, .75), colour, dark), [c * .3 for c in dark])
    e = b.edges(1.2)
    col = b.mix(b.mul(e, .35), col, [min(1, c * 1.7 + .02) for c in colour])
    col = b.mix(b.mul(b.step(b.add(b.noise(20, 6, .7), b.mul(b.attr("touch").outputs["Fac"], .4)), .5, .95), soil), col, (.06, .048, .035))
    return b.out(color=col, rough=.8, sheen=.25, spec=.3, normal=b.bump(b.add(h, b.mul(b.noise(.2, 2), .3)), depth))


def thread(name, colour, twist=.7):
    b = B(name)
    x, y, _ = b.xyz(b.rest())
    s = b.op("SINE", b.add(b.mul(x, 6.283 / twist), b.mul(y, 6.283 / 1.6)))
    col = b.mix(b.step(b.add(s, b.noise(6)), -.4, 1.4), [c * .55 for c in colour], colour)
    return b.out(color=col, rough=.62, sheen=.3, normal=b.bump(s, .05))


# ---------------------------------------------------------------- wood
def wood(name, light_, dark, ring=5.5, oil=.45, grey=.0, pore=.6, soil=.3, depth=.09, end=True):
    """Sawn and planed hardwood; x runs with the grain. Rings cut at a slant, pores as short dark strokes, hand polish on edges."""
    b = B(name)
    x, y, z = b.xyz(b.rest())
    w = b.n("TexNoise")
    b.put(w.inputs["Vector"], b.rest((.0013, .016, .016))), b.put(w.inputs["Scale"], 1.), b.put(w.inputs["Detail"], 1.)
    wx, wy, _ = b.xyz(w.outputs[1])
    wx, wy = b.mul(b.op("SUBTRACT", wx, .5), 46.), b.mul(b.op("SUBTRACT", wy, .5), 46.)
    # the tree's heart lies some 70 mm beside the board
    cy = b.add(b.mul(b.op("SINE", b.op("DIVIDE", y, 28.6)), 42.), 70., wx)
    cz = b.add(b.mul(b.op("SINE", b.op("DIVIDE", z, 21.)), 28.), 42., wy)
    rad = b.op("SQRT", b.add(b.mul(cy, cy), b.mul(cz, cz)))
    a = b.op("FRACT", b.op("DIVIDE", b.add(rad, b.mul(b.noise(1., 2, vec=b.rest((.0011, .02, .02))), 4.)), ring))
    late = b.mul(b.step(a, .25, .92), b.inv(b.step(a, .94, 1.)))
    late = b.mul(late, b.lerp(b.step(b.noise(1., 2, vec=b.rest((.0016, .06, .06))), .3, .7), .35, 1.))      # some years' rings are hardly there
    own = b.add(b.n("ObjectInfo").outputs["Random"], b.mul(b.op("SUBTRACT", b.noise(1., 1, vec=b.rest((.0004, .013, .013))), .5), 1.6))     # every board its own tree
    fibre = b.noise(1., 4, .62, vec=b.rest((.012, 1.7, 1.7)))
    streak = b.noise(1., 3, .55, vec=b.rest((.003, .12, .12)))
    p = b.mul(b.step(b.cells(1., vec=b.rest((.11, 2.1, 2.1))), .24, .06), b.lerp(late, 1., .3), b.step(b.noise(1., 3, .6, vec=b.rest((.012, .09, .09))), .42, .68))
    col = b.mix(b.add(b.mul(late, .55), b.mul(b.step(streak, .3, .7), .30), b.mul(b.op("SUBTRACT", fibre, .5), .75)), light_, dark)
    col = b.mix(b.mul(p, pore), col, [c * .28 for c in dark])
    col = b.mix(b.mul(b.step(own, .1, .9), .62), col, b.mix(.5, col, dark))
    h = b.add(b.mul(fibre, .32), b.mul(late, .05), b.mul(p, -.5))              # planed and sanded: the rings are seen, not felt
    foot = b.xyz(b.n("NewGeometry").outputs["Position"])[2]
    foot = b.mul(b.inv(b.step(b.add(foot, b.mul(b.noise(9, 4, .7), .03)), .010, .075)), .75)
    if grey:
        g = b.mul(b.step(b.add(b.noise(80, 5, .6), b.mul(b.up(), .22), b.mul(fibre, .25)), .45, .95), grey)
        col = b.mix(g, col, b.mix(late, (.40, .37, .33), (.20, .18, .16)))
    e = b.edges(1.6)
    col = b.mix(b.mul(e, .25), col, [min(1, c * 1.25) for c in light_])
    d = b.add(foot, b.mul(b.step(b.add(b.noise(26, 6, .68), b.mul(b.hollow(6), .5), b.mul(b.attr("touch").outputs["Fac"], .45)), .62, 1.05), soil))
    col = b.mix(d, col, (.060, .042, .028))
    r = b.lerp(b.step(b.noise(50, 5, .6), .3, .75), .62 - .3 * oil, .78 - .22 * oil)
    r = b.lerp(b.mul(p, .8), r, .95)
    r = b.lerp(b.mul(e, .5), r, .3)
    return b.out(color=col, rough=r, ior=1.5, spec=.45, coat=b.mul(b.step(b.noise(1., 4, .6, vec=b.rest((.01, .05, .05))), .25, .7), oil * .7, b.inv(d)), coat_rough=.22, normal=b.bump(h, depth * .55))
