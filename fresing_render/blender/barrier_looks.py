"""The looks of fences, walls and hedges (task 1015f): one node recipe per row of ``core/barrier_kinds/_looks.py``. Used by
``maker_extras._look``.

A point tells its look three numbers (the attribute ``TINT``, written by ``maker_extras._fill``): its **tone** 0 … 1 (one per
board, stone or leaf), its **age** 0 … 1, and how many **metres over the ground** it stands. From these: wood turns silver, paint
peels from below, steel rusts, walls go green at the foot. One bump per material (more would each work everything out again)."""

from __future__ import annotations

TINT = "fr_barrier"


class _T:
    """A node tree written in short words. Values are sockets or numbers."""

    def __init__(self, nt):
        self.N, self.L = nt.nodes, nt.links
        self.b = nt.nodes["Principled BSDF"]
        a = self.N.new("ShaderNodeAttribute")
        a.attribute_name = TINT
        sep = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(a.outputs["Vector"], sep.inputs[0])
        self.tone, self.age, self.up = sep.outputs
        u = self.N.new("ShaderNodeUVMap")
        u.uv_map = "UVMap"
        self.uv = u.outputs[0]
        g = self.N.new("ShaderNodeNewGeometry")
        self.at, self.normal = g.outputs["Position"], g.outputs["Normal"]

    def _in(self, n, k, v):
        if v is None:
            return
        if hasattr(v, "links"):
            self.L.new(v, n.inputs[k])
        else:
            n.inputs[k].default_value = v

    def op(self, kind, a, b=None, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath")
        n.operation, n.use_clamp = kind, clamp
        for k, v in enumerate((a, b, c)):
            self._in(n, k, v)
        return n.outputs[0]

    def part(self, x, a, b, lo=0.0, hi=1.0):
        """``x`` from a … b to lo … hi, held there."""
        n = self.N.new("ShaderNodeMapRange")
        for k, v in enumerate((x, a, b, lo, hi)):
            self._in(n, k, v)
        return n.outputs[0]

    def xyz(self, v):
        n = self.N.new("ShaderNodeSeparateXYZ")
        self.L.new(v, n.inputs[0])
        return n.outputs

    def vec(self, x, y, z=0.0):
        n = self.N.new("ShaderNodeCombineXYZ")
        for k, v in enumerate((x, y, z)):
            self._in(n, k, v)
        return n.outputs[0]

    def noise(self, v, scale, detail=3.0, rough=0.55, by=(1.0, 1.0, 1.0)):
        if by != (1.0, 1.0, 1.0):
            m = self.N.new("ShaderNodeVectorMath")
            m.operation = "MULTIPLY"
            m.inputs[1].default_value = by
            self.L.new(v, m.inputs[0])
            v = m.outputs[0]
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value, n.inputs["Roughness"].default_value = scale, detail, rough
        self.L.new(v, n.inputs["Vector"])
        return n.outputs["Fac"]

    def white(self, v):
        n = self.N.new("ShaderNodeTexWhiteNoise")
        n.noise_dimensions = "3D"
        self.L.new(v, n.inputs["Vector"])
        return n.outputs["Value"]

    def mix(self, t, a, b, how="MIX"):
        n = self.N.new("ShaderNodeMix")
        n.data_type, n.blend_type = "RGBA", how
        self._in(n, 0, t)
        for k, c in ((6, a), (7, b)):
            self._in(n, k, (*c, 1.0) if isinstance(c, tuple) else c)
        return n.outputs[2]

    def ramp(self, x, dark, pale, lo=0.0, hi=1.0):
        return self.mix(self.part(x, lo, hi), dark, pale)

    def grey(self, x, lo, hi, a=0.0, b=1.0):
        """A shade to multiply with."""
        v = self.part(x, a, b, lo, hi)
        n = self.N.new("ShaderNodeCombineColor")
        for k in range(3):
            self.L.new(v, n.inputs[k])
        return n.outputs[0]

    def bump(self, height, strength, deep):
        n = self.N.new("ShaderNodeBump")
        n.inputs["Strength"].default_value, n.inputs["Distance"].default_value = strength, deep
        self.L.new(height, n.inputs["Height"])
        self.L.new(n.outputs[0], self.b.inputs["Normal"])

    def done(self, colour, rough, **more):
        self._in(self.b, "Base Color", (*colour, 1.0) if isinstance(colour, tuple) else colour)
        self._in(self.b, "Roughness", rough)
        for k, v in more.items():
            self._in(self.b, k.replace("_", " "), v)

    def green(self, colour, much=1.0):
        """What damp and years leave: dark splashes and algae at the foot, moss on what looks up."""
        wet = self.noise(self.at, 2.1, 5.0, 0.6)
        foot = self.op("MULTIPLY", self.part(self.op("ADD", self.up, self.op("MULTIPLY", self.op("SUBTRACT", wet, 0.5), 1.3)), 0.62, 0.0), self.part(
            self.age, 0.12, 1.0, 0.0, 0.95 * much))
        top = self.op("MULTIPLY", self.part(self.xyz(self.normal)[2], 0.35, 0.85),
                      self.op("MULTIPLY", self.part(self.noise(self.at, 6.0, 5.0, 0.7), 0.62, 0.40), self.part(self.age, 0.35, 1.0, 0.0, 0.95 * much)))
        colour = self.mix(foot, colour, self.ramp(wet, (0.052, 0.062, 0.026), (0.115, 0.125, 0.058), 0.35, 0.65))
        return self.mix(top, colour, self.ramp(wet, (0.050, 0.075, 0.016), (0.120, 0.150, 0.035), 0.3, 0.7))


def _wood(T, new, old, coat=None, knots=0.0):
    grain = T.noise(T.uv, 1.0, 4.0, 0.6, (55.0, 2.4, 1.0))
    wide = T.noise(T.uv, 1.0, 2.0, 0.5, (11.0, 0.55, 1.0))
    g = T.op("ADD", T.op("MULTIPLY", grain, 0.6), T.op("MULTIPLY", wide, 0.4))
    fresh = T.ramp(g, tuple(0.62 * c for c in new), tuple(min(1.0, 1.30 * c) for c in new), 0.32, 0.68)
    grey = T.ramp(g, tuple(0.55 * c for c in old), tuple(min(1.0, 1.25 * c) for c in old), 0.32, 0.68)
    gone = T.part(T.op("ADD", T.age, T.op("MULTIPLY", T.op("SUBTRACT", T.noise(T.at, 1.7), 0.5), 0.25)), 0.10, 0.62)
    c = T.mix(gone, fresh, grey)
    c = T.mix(1.0, c, T.grey(T.tone, 0.72, 1.18), "MULTIPLY")
    rough = 0.78
    if knots:                                               # bamboo: a ring every so many metres
        ring = T.op("LESS_THAN", T.op("PINGPONG", T.xyz(T.uv)[1], knots / 2), 0.008)
        c = T.mix(ring, c, tuple(0.45 * x for x in new))
        rough = 0.5
    if coat:
        peel = T.noise(T.uv, 1.0, 6.0, 0.72, (34.0, 7.0, 1.0))
        off = T.op("ADD", T.op("MULTIPLY", T.age, 0.62), T.part(T.up, 0.45, 0.0, 0.0, 0.10))
        bare = T.op("GREATER_THAN", T.op("ADD", peel, off), T.op("ADD", 1.02, T.op("MULTIPLY", T.op("SUBTRACT", 0.5, T.tone), 0.10)))
        paint = T.mix(T.part(T.age, 0.0, 1.0, 0.0, 0.55), T.mix(1.0, coat, T.grey(T.noise(T.at, 5.0, 4.0), 0.86, 1.02, 0.3, 0.6), "MULTIPLY"),
                      T.mix(1.0, coat, T.ramp(wide, (0.45, 0.45, 0.40), (0.85, 0.84, 0.78), 0.3, 0.7), "MULTIPLY"))
        c = T.mix(bare, paint, c)
        rough = T.mix(bare, (0.42,) * 3, (0.85,) * 3)
        T.bump(T.op("SUBTRACT", T.op("MULTIPLY", grain, 0.35), bare), 0.35, 0.0015)
    else:
        T.bump(grain, 0.30, 0.0025)
    at_foot = T.op("ADD", T.up, T.op("MULTIPLY", T.op("SUBTRACT", wide, .5), .35))
    damp = T.op("MULTIPLY", T.age, T.part(at_foot, .25, .02))
    stain = T.ramp(T.noise(T.uv, 1., 3., .52, (28., 6., 1.)), (.12, .105, .055), (.50, .46, .32))
    T.done(T.green(T.mix(damp, c, stain, "MULTIPLY"), .8), rough)


def _reed(T, new, old):
    u = T.xyz(T.uv)
    stalk = T.white(T.vec(T.op("FLOOR", T.op("DIVIDE", u[0], 0.0075)), T.op("FLOOR", T.op("DIVIDE", u[1], 1.9)), 1.0))
    bent = T.op("PINGPONG", u[0], 0.00375)
    c = T.mix(T.part(T.age, 0.05, 0.7), T.ramp(stalk, tuple(0.45 * x for x in new), tuple(1.25 * x for x in new)),
              T.ramp(stalk, tuple(0.45 * x for x in old), tuple(1.25 * x for x in old)))
    c = T.mix(1.0, c, T.grey(bent, 0.35, 1.0, 0.0, 0.0016), "MULTIPLY")
    T.bump(T.op("ADD", bent, T.op("MULTIPLY", stalk, 0.002)), 0.8, 1.0)
    T.done(T.green(c, 0.6), 0.7)


def _boards(T, new, old, wide):
    """A wooden fence seen from afar: boards told apart by their shade and a dark joint."""
    u = T.xyz(T.uv)
    k = T.op("FLOOR", T.op("DIVIDE", u[0], wide))
    one = T.white(T.vec(k, 3.0, T.op("MULTIPLY", T.tone, 0.0)))
    c = T.mix(T.part(T.age, 0.1, 0.62), T.ramp(one, tuple(0.7 * x for x in new), tuple(1.15 * x for x in new)),
              T.ramp(one, tuple(0.7 * x for x in old), tuple(1.15 * x for x in old)))
    joint = T.op("LESS_THAN", T.op("PINGPONG", u[0], wide / 2), 0.006)
    T.done(T.green(T.mix(joint, c, (0.02, 0.018, 0.015)), 0.6), 0.8)


def _metal(T, colour, metallic, rough):
    big = T.noise(T.at, 2.6, 5.0, 0.65)
    fine = T.noise(T.at, 38.0, 4.0, 0.7)
    base = T.mix(1.0, colour, T.grey(big, 0.80, 1.12, 0.3, 0.7), "MULTIPLY")
    run = T.noise(T.at, 1.0, 4.0, 0.6, (24.0, 24.0, 1.4))      # streaks run down
    much = T.op("ADD", T.op("MULTIPLY", big, 0.45), T.op("ADD", T.op("MULTIPLY", run, 0.35), T.op("MULTIPLY", fine, 0.20)))
    rust = T.part(T.op("ADD", much, T.op("ADD", T.op("MULTIPLY", T.age, 0.235), T.part(T.up, 0.25, 0.0, 0.0, 0.04))), 0.72, 0.80)
    rust = T.op("MULTIPLY", rust, T.part(T.age, 0.28, 0.5))
    c = T.mix(rust, base, T.ramp(fine, (0.060, 0.024, 0.012), (0.260, 0.105, 0.042), 0.3, 0.7))
    T.done(T.mix(T.part(T.age, 0.2, 1.0, 0.0, 0.22), c, (0.16, 0.15, 0.12)), T.part(rust, 0.0, 1.0, rough, 0.88),
           Metallic=T.part(rust, 0.0, 1.0, metallic, 0.0))


def _net(T, way, du, dv, wire, colour):
    """A sheet with holes: a net's wires, or upright pales."""
    u = T.xyz(T.uv)

    def bar(x, every, thick):
        return T.op("LESS_THAN", T.op("PINGPONG", x, every / 2), thick / 2)
    if way == "cross":
        k = 2 ** -0.5
        on = T.op("MAXIMUM", bar(T.op("MULTIPLY", T.op("ADD", u[0], u[1]), k), du, wire), bar(T.op("MULTIPLY", T.op("SUBTRACT", u[0], u[1]), k), dv, wire))
    elif way == "grid":
        on = T.op("MAXIMUM", bar(u[0], du, wire), bar(u[1], dv, wire))
    elif way == "slot":                                      # plastic netting: long holes, round at their ends
        a, b = T.op("DIVIDE", T.op("PINGPONG", u[0], du / 2), du / 2 - wire / 2), T.op("DIVIDE", T.op("PINGPONG", u[1], dv / 2), dv / 2 - wire / 2)
        hole = T.op("ADD", T.op("POWER", T.op("SUBTRACT", T.op("DIVIDE", du / 2, du / 2 - wire / 2), a), 4.0),
                    T.op("POWER", T.op("SUBTRACT", T.op("DIVIDE", dv / 2, dv / 2 - wire / 2), b), 4.0))
        on = T.op("GREATER_THAN", hole, 1.0)
    else:
        on = bar(u[0], du, wire)
    T._in(T.b, "Alpha", on)
    fade = T.mix(T.part(T.age, 0.2, 1.0, 0.0, 0.5), colour, tuple(0.35 * c + 0.18 for c in colour))
    T.done(fade, 0.5, Metallic=0.0)


def _brick(T, bond):
    """Bricks on the wall's own metres: long and short ones as the bond lays them, 10 mm joints."""
    u, v, _w = T.xyz(T.uv)
    course = 0.0625
    p, half, j = 0.22, 0.11, 0.010
    row = T.op("FLOOR", T.op("DIVIDE", v, course))
    odd = T.op("FLOORED_MODULO", row, 2.0)
    f = T.op("FLOORED_MODULO", v, course)
    if bond == "flemish":
        x = T.op("ADD", u, T.op("MULTIPLY", odd, (p + half) / 2))
        k = T.op("FLOOR", T.op("DIVIDE", x, p + half))
        r = T.op("FLOORED_MODULO", x, p + half)
        short = T.op("GREATER_THAN", r, p)
        cell = T.op("ADD", T.op("MULTIPLY", k, 2.0), short)
        q = T.op("SUBTRACT", r, T.op("MULTIPLY", short, p))
        long = T.op("SUBTRACT", p, T.op("MULTIPLY", short, half))
    elif bond == "english":
        long = T.op("SUBTRACT", p, T.op("MULTIPLY", odd, half))
        x = T.op("ADD", u, T.op("MULTIPLY", odd, half / 2))
        cell, q = T.op("FLOOR", T.op("DIVIDE", x, long)), T.op("FLOORED_MODULO", x, long)
    else:
        long = p
        x = T.op("ADD", u, T.op("MULTIPLY", odd, half))
        cell, q = T.op("FLOOR", T.op("DIVIDE", x, p)), T.op("FLOORED_MODULO", x, p)
    one = T.white(T.vec(cell, row, 0.0))
    d = T.op("MINIMUM", T.op("MINIMUM", q, T.op("SUBTRACT", long, q)), T.op("MINIMUM", f, T.op("SUBTRACT", course, f)))
    ragged = T.op("ADD", d, T.op("MULTIPLY", T.op("SUBTRACT", T.noise(T.at, 60.0, 3.0), 0.5), 0.004))
    face = T.part(ragged, j / 2 - 0.0012, j / 2 + 0.0016)
    c = T.mix(face, T.mix(T.part(T.age, 0.1, 0.9), (0.36, 0.34, 0.295), (0.20, 0.185, 0.155)), _clay(T, one))
    white = T.part(T.op("ADD", T.noise(T.at, 1.3, 5.0, 0.65), T.op("MULTIPLY", T.age, 0.12)), 0.66, 0.80, 0.0, 0.35)      # lime that came out
    c = T.mix(white, c, (0.42, 0.36, 0.30))
    T.bump(T.op("ADD", face, T.op("MULTIPLY", T.op("ADD", one, T.noise(T.at, 70.0, 3.0)), 0.18)), 0.65, 0.006)
    T.done(T.green(c), 0.88)


def _clay(T, one):
    """A brick's own colour by a number of its own."""
    c = T.mix(T.part(one, 0.0, 0.75), (0.165, 0.055, 0.036), (0.355, 0.135, 0.075))
    c = T.mix(T.part(one, 0.92, 0.95, 0.0, 0.7), c, (0.130, 0.055, 0.045))                     # one burnt darker here and there
    return T.mix(1.0, c, T.grey(T.noise(T.at, 34.0, 5.0, 0.7), 0.72, 1.16, 0.3, 0.7), "MULTIPLY")


def _clay_one(T):
    T.bump(T.noise(T.at, 75.0, 4.0, 0.7), 0.35, 0.003)
    T.done(T.green(_clay(T, T.tone)), 0.88)


def _rubble(T, high, long, joint, gap, dark=(0.165, 0.155, 0.135), pale=(0.40, 0.375, 0.325)):
    """Stones of all sizes, told apart by cells stretched along the courses; ``gap`` = how wide the joints are."""
    bend = T.N.new("ShaderNodeTexNoise")
    bend.inputs["Scale"].default_value = 3.0
    T.L.new(T.uv, bend.inputs["Vector"])
    m = T.N.new("ShaderNodeVectorMath")
    m.operation = "MULTIPLY_ADD"
    T.L.new(bend.outputs["Color"], m.inputs[0])
    m.inputs[1].default_value = (0.09, 0.05, 0.0)
    T.L.new(T.uv, m.inputs[2])
    s = T.N.new("ShaderNodeVectorMath")
    s.operation = "MULTIPLY"
    s.inputs[1].default_value = (1.0 / long, 1.0 / high, 0.0)
    T.L.new(m.outputs[0], s.inputs[0])
    cells = []
    for feature in ("F1", "DISTANCE_TO_EDGE"):
        n = T.N.new("ShaderNodeTexVoronoi")
        n.voronoi_dimensions, n.feature = "2D", feature
        n.inputs["Scale"].default_value = 1.0
        n.inputs["Randomness"].default_value = 0.72
        T.L.new(s.outputs[0], n.inputs["Vector"])
        cells.append(n)
    col = T.N.new("ShaderNodeSeparateColor")
    T.L.new(cells[0].outputs["Color"], col.inputs[0])
    d = cells[1].outputs["Distance"]
    fine = T.noise(T.at, 26.0, 5.0, 0.7)
    face = T.part(T.op("ADD", d, T.op("MULTIPLY", T.op("SUBTRACT", fine, 0.5), 0.05)), gap * 0.6, gap * 1.35)
    c = T.mix(1.0, T.ramp(col.outputs[0], dark, pale), T.grey(fine, 0.68, 1.22, 0.3, 0.7), "MULTIPLY")
    c = T.mix(T.part(col.outputs[1], 0.7, 1.0, 0.0, 0.5), c, tuple(x * y for x, y in zip(pale, (1.05, 0.82, 0.60))))
    T.bump(T.op("ADD", T.part(d, 0.0, 0.24), T.op("MULTIPLY", fine, 0.16)), 0.9, 0.045 if gap < 0.06 else 0.028)
    T.done(T.green(T.mix(face, joint, c)), 0.92)


def _stone(T, dark, pale):
    p = T.op("ADD", T.op("MULTIPLY", T.noise(T.uv, 9.0, 6.0, 0.7), 0.7), T.op("MULTIPLY", T.noise(T.at, 60.0, 5.0, 0.8), 0.3))
    c = T.mix(1.0, T.ramp(T.tone, dark, pale), T.grey(p, 0.62, 1.25, 0.3, 0.7), "MULTIPLY")
    lichen = T.op("MULTIPLY", T.part(T.noise(T.at, 13.0, 4.0, 0.6), 0.60, 0.66), T.part(T.age, 0.25, 1.0, 0.0, 0.75))
    c = T.mix(lichen, c, (0.40, 0.40, 0.33))
    T.bump(p, 0.9, 0.030)
    T.done(T.green(c), 0.92)


def _plain(T, colour, rough, grain):
    p = T.noise(T.at, 21.0, 6.0, 0.7)
    big = T.noise(T.at, 1.6, 4.0)
    c = T.mix(1.0, colour, T.grey(p, 1.0 - grain, 1.0 + 0.5 * grain, 0.3, 0.7), "MULTIPLY")
    c = T.mix(1.0, c, T.grey(T.tone, 0.86, 1.08), "MULTIPLY")
    c = T.mix(T.op("MULTIPLY", T.part(big, 0.62, 0.36), T.part(T.age, 0.05, 1.0, 0.10, 0.75)), c, tuple(0.42 * x for x in colour))
    T.bump(p, 0.25, 0.003)
    T.done(T.green(c), rough)


def _cast(T, colour):
    """Concrete from a mould: the joints of its boards, the cones of its ties, runs from the top."""
    u, v, _w = T.xyz(T.uv)
    p = T.noise(T.at, 17.0, 6.0, 0.7)
    seam = T.op("MAXIMUM", T.op("LESS_THAN", T.op("PINGPONG", u, 0.675), 0.003), T.op("LESS_THAN", T.op("PINGPONG", T.up, 0.60), 0.003))
    cone = T.op("LESS_THAN", T.op("SQRT", T.op("ADD", T.op("POWER", T.op("SUBTRACT", T.op("PINGPONG", u, 0.675), 0.3375), 2.0),
                                               T.op("POWER", T.op("SUBTRACT", T.op("PINGPONG", T.up, 0.60), 0.30), 2.0))), 0.017)
    part = T.white(T.vec(T.op("FLOOR", T.op("DIVIDE", u, 1.35)), T.op("FLOOR", T.op("DIVIDE", T.up, 1.2)), 2.0))
    run = T.noise(T.at, 1.0, 5.0, 0.65, (9.0, 9.0, 0.5))
    c = T.mix(1.0, T.mix(1.0, colour, T.grey(p, 0.84, 1.10, 0.3, 0.7), "MULTIPLY"), T.grey(part, 0.88, 1.06), "MULTIPLY")
    c = T.mix(T.op("MULTIPLY", T.part(run, 0.52, 0.70), T.part(T.age, 0.05, 1.0, 0.05, 0.8)), c, (0.13, 0.128, 0.115))
    line = T.op("MAXIMUM", seam, cone)
    T.bump(T.op("SUBTRACT", T.op("MULTIPLY", p, 0.15), line), 0.5, 0.006)
    T.done(T.green(T.mix(T.op("MULTIPLY", line, 0.6), c, (0.12, 0.118, 0.11))), 0.8)


def _block(T, long, high, gap):
    u, v, _w = T.xyz(T.uv)
    row = T.op("FLOOR", T.op("DIVIDE", v, high))
    x = T.op("ADD", u, T.op("MULTIPLY", T.op("FLOORED_MODULO", row, 2.0), long / 2))
    q, f = T.op("PINGPONG", x, long / 2), T.op("PINGPONG", v, high / 2)
    one = T.white(T.vec(T.op("FLOOR", T.op("DIVIDE", x, long)), row, 0.0))
    face = T.part(T.op("MINIMUM", q, f), gap / 2 - 0.001, gap / 2 + 0.002)
    p = T.noise(T.at, 48.0, 5.0, 0.75)
    c = T.mix(1.0, T.ramp(one, (0.31, 0.305, 0.285), (0.44, 0.43, 0.40)), T.grey(p, 0.70, 1.15, 0.3, 0.7), "MULTIPLY")
    c = T.mix(T.op("MULTIPLY", T.part(T.noise(T.at, 1.5, 5.0), 0.60, 0.35), T.part(T.age, 0.1, 1.0, 0.05, 0.6)), c, (0.14, 0.137, 0.12))
    T.bump(T.op("ADD", face, T.op("MULTIPLY", p, 0.30)), 0.6, 0.006)
    T.done(T.green(T.mix(face, (0.30, 0.29, 0.265), c)), 0.93)


def _render(T, coat, under):
    """Render: dirty under its top and at the foot, cracked, and in patches gone down to the bricks."""
    p = T.noise(T.at, 90.0, 3.0, 0.6)
    big = T.noise(T.at, 1.15, 6.0, 0.62)
    c = T.mix(1.0, coat, T.grey(big, 0.88, 1.05, 0.3, 0.7), "MULTIPLY")
    run = T.noise(T.at, 1.0, 5.0, 0.65, (11.0, 11.0, 0.45))
    c = T.mix(T.op("MULTIPLY", T.part(run, 0.50, 0.72), T.part(T.age, 0.05, 1.0, 0.0, 0.75)), c, (0.20, 0.19, 0.155))
    cell = T.N.new("ShaderNodeTexVoronoi")
    cell.feature = "DISTANCE_TO_EDGE"
    cell.inputs["Scale"].default_value = 1.1
    bend = T.N.new("ShaderNodeTexNoise")
    bend.inputs["Scale"].default_value, bend.inputs["Detail"].default_value = 3.5, 6.0
    T.L.new(T.at, bend.inputs["Vector"])
    m = T.N.new("ShaderNodeVectorMath")
    m.operation = "MULTIPLY_ADD"
    m.inputs[1].default_value = (0.75, 0.75, 0.75)
    for k, v in ((0, bend.outputs["Color"]), (2, T.at)):
        T.L.new(v, m.inputs[k])
    T.L.new(m.outputs[0], cell.inputs["Vector"])
    crack = T.op("MULTIPLY", T.part(T.op("ADD", cell.outputs["Distance"], T.part(T.noise(T.at, 1.3), 0.45, 0.6, 0.0, 0.02)), 0.006, 0.002),
                 T.part(T.age, 0.35, 0.6))
    c = T.mix(T.op("MULTIPLY", crack, 0.7), c, (0.08, 0.075, 0.065))
    off = T.op("GREATER_THAN", T.op("ADD", big, T.op("ADD", T.op("MULTIPLY", T.age, 0.20), T.part(T.up, 0.7, 0.0, 0.0, 0.06))), 0.80)
    c = T.mix(off, c, T.mix(1.0, under, T.grey(T.noise(T.at, 14.0, 5.0), 0.6, 1.2, 0.3, 0.7), "MULTIPLY"))
    T.bump(T.op("SUBTRACT", T.op("MULTIPLY", p, 0.18), off), 0.45, 0.012)
    T.done(T.green(c), 0.9)


def _leaf(T, dark, pale, gloss):
    """A leaf: its own shade, a pale middle rib, some light through it."""
    u = T.xyz(T.uv)
    c = T.ramp(T.tone, tuple(0.75 * x for x in dark), tuple(1.12 * x for x in pale))
    c = T.mix(T.part(T.op("ABSOLUTE", T.op("SUBTRACT", u[0], 0.5)), 0.06, 0.0, 0.0, 0.35), c, tuple(min(1.0, 1.7 * x) for x in pale))
    c = T.mix(T.op("MULTIPLY", T.op("GREATER_THAN", T.white(T.vec(T.tone, T.tone, 4.0)), 0.95), T.part(T.age, 0.3, 1.0)), c, (0.20, 0.13, 0.04))
    T.done(c, gloss, Transmission_Weight=0.0, Subsurface_Weight=0.0)
    thin = T.N.new("ShaderNodeBsdfTranslucent")
    T.L.new(T.mix(1.0, c, (1.0, 0.95, 0.45), "MULTIPLY"), thin.inputs[0])
    both = T.N.new("ShaderNodeMixShader")
    both.inputs[0].default_value = 0.28
    out = next(n for n in T.N if n.type == "OUTPUT_MATERIAL")
    T.L.new(T.b.outputs[0], both.inputs[1])
    T.L.new(thin.outputs[0], both.inputs[2])
    T.L.new(both.outputs[0], out.inputs[0])


def _fill(T, dark, pale, size):
    """The green behind the leaves, and a whole hedge from afar: light tips, dark between them."""
    n = T.N.new("ShaderNodeTexVoronoi")
    n.inputs["Scale"].default_value = 1.0 / size
    T.L.new(T.at, n.inputs["Vector"])
    col = T.N.new("ShaderNodeSeparateColor")
    T.L.new(n.outputs["Color"], col.inputs[0])
    d = T.op("ADD", n.outputs["Distance"], T.op("MULTIPLY", col.outputs[0], 0.35))
    c = T.ramp(d, pale, dark, 0.12, 0.85)
    c = T.mix(1.0, c, T.grey(T.noise(T.at, 1.4, 5.0), 0.55, 1.15, 0.3, 0.68), "MULTIPLY")
    T.bump(T.op("SUBTRACT", 1.0, n.outputs["Distance"]), 0.5, 0.4 * size)
    T.done(c, 0.8)


def _twiggy(T, dark, pale):
    """A bare hedge: twigs drawn as thin winding lines, air between them (its shells stand behind each other)."""
    def lines(scale, stretch, wide):
        n = T.noise(T.at, scale, 3.0, 0.55, stretch)
        return T.op("LESS_THAN", T.op("ABSOLUTE", T.op("SUBTRACT", n, 0.5)), wide)
    on = T.op("MAXIMUM", T.op("MAXIMUM", lines(7.0, (1.0, 1.0, 0.45), 0.016), lines(11.0, (1.0, 1.0, 0.8), 0.018)), lines(15.0, (1.0, 1.0, 0.35), 0.024))
    T._in(T.b, "Alpha", on)
    T.done(T.ramp(T.noise(T.at, 9.0, 4.0), dark, pale, 0.3, 0.7), 0.85)


def _soil(T):
    p = T.noise(T.at, 14.0, 6.0, 0.7)
    c = T.mix(T.part(T.noise(T.at, 2.2, 5.0, 0.65), 0.40, 0.56), T.ramp(p, (0.040, 0.028, 0.018), (0.125, 0.090, 0.058), 0.3, 0.7),
              T.ramp(p, (0.045, 0.072, 0.016), (0.120, 0.160, 0.045), 0.3, 0.7))
    T.bump(p, 0.8, 0.03)
    T.done(c, 0.95)


_RECIPES = {"wood": _wood, "reed": _reed, "boards": _boards, "metal": _metal, "net": _net, "brick": _brick, "clay": _clay_one, "rubble": _rubble,
            "stone": _stone, "plain": _plain, "cast": _cast, "block": _block, "render": _render, "leaf": _leaf, "fill": _fill, "twiggy": _twiggy, "soil": _soil}


def builder(look: str):
    """fn(node tree) for one of ``barrier_kinds``' looks, None for another."""
    from ..core.barrier_kinds import _looks
    row = _looks.LOOKS.get(look)
    if row is None:
        return None
    return lambda nt: _RECIPES[row[2]](_T(nt), **row[3])
