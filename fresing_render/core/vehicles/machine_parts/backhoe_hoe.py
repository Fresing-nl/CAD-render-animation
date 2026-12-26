"""What a backhoe loader has behind (task 0891f): a frame across the machine with a foot in a tube on each side, a carriage that slides along it, on that
the post that swings, the boom, the stick and the bucket on its two links. It takes the place of the legs (``Legs``): the machine stands on its feet to dig.

Everything is drawn pointing forward (x' = away from the machine) and put on turned round; ``Behind`` keeps the two apart: its places are (x', height).
"""
from __future__ import annotations

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, pick, rounded, tube
from ..kit import TOP, Model, m3
from ._kit import SIDE, Legs, Move, Node, Number, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, rbox
from .digger_arms import bits

FACING = np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]])          # (y, z) seen from in front
UPRIGHT = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])          # what turns about y stands up
ROUND = (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0)              # half a turn about z
MOVES = (Move("legs", "Feet down", 0.0, 100.0, "%", 5.0), Move("slide", "Arm along its frame, to the left", -.55, .55, "m", .01), Move("swing", "Arm swung to the left", -90.0, 90.0, "°", 1.0),
         Move("hoe", "Digging boom at", -45.0, 95.0, "°", 1.0, 95.0), Move("dip", "Digging stick bent", -150.0, -38.0, "°", 1.0, -150.0), Move("scoop", "Digging bucket turned", -92.0, 25.0, "°", 1.0, -80.0))


class Behind:
    """The arm's sizes, and its places on the machine."""
    def __init__(self, v):
        n = dict(v.n)
        self.B, self.S = n["hoe"], v.stick or round(.70 * n["hoe"], 2)
        self.s = s = n["hoe"] / 2.6
        self.xk = v.rear - .40 * s                                    # the king pins
        self.z = .86 * s + .04                                        # the boom's pin
        self.x = .26 * s
        self.up = .115 * self.B
        self.w = .21 * s
        self.k = .56 * s                                              # the bucket's size, as a digger's

    def at(self, x, z, y=0.0):
        return self.xk - x, y, z

    def seen(self, q):
        return np.array([self.xk - q[0], 0.0, q[2]])


def rig(v, base) -> Rig:
    b = Behind(v)
    s, B, S, k, x, z = b.s, b.B, b.S, bits(b.k), b.x, b.z
    P = b.at
    W, zf = v.width, .34 * s                                          # the feet hang this high
    yt = W / 2 - .095 * s
    slide = round(yt - .10 * s - .52 * s, 2)
    x1, x2 = x + B, x + B + S
    low, high, ear = (x2 + k["rocker"][0], z + k["rocker"][1]), (x2 + k["arm"][0], z + k["arm"][1]), (x2 + k["ear"][0], z + k["ear"][1])
    flat = lambda q: np.array([q[0], 0.0, q[1]])                      # noqa: E731
    nodes = [Node("slide", "Carriage of the digging arm", base, P(0, z), "slide", lambda p, at: p["slide"], (0.0, 1.0, 0.0)),
             Node("post", "Post that swings", "slide", P(0, z), "z", lambda p, at: p["swing"]),
             Node("hoe", "Digging boom", "post", P(x, z), "y", lambda p, at: -p["hoe"]), Node("dip", "Digging stick", "hoe", P(x1, z), "y", lambda p, at: -p["dip"]),
             Node("scoop", "Digging bucket", "dip", P(x2, z), "y", lambda p, at: -p["scoop"]),
             Node("scoop_rocker", "Rocker of the digging bucket", "dip", P(*low), "y", lambda p, at: -linked(flat(low), flat(high), b.seen(at("scoop", P(*ear), "dip")), k["bar"], 1)),
             Node("scoop_bar", "Link of the digging bucket", "scoop_rocker", P(*high), "y", lambda p, at: -angle_xz(b.seen(at("scoop", P(*ear), "scoop_rocker")) - flat(high)))]
    t = v.wide if v.wide is not None else round(.60 * s, 2)
    puts = [Put("hoe_frame", {"wide": round(W, 3), "high": round(s, 4), "long": round(.40 * s, 3), "drop": round(zf, 3)}, base, P(0, 0), "leg", (1, 1), ROUND), Put("hoe_carriage", {"high": round(s, 4), "r": round(z, 3)}, "slide", P(0, 0), "leg", (1, 1), ROUND),
            Put("hoe_post", {"high": round(s, 4), "r": round(z, 3), "wide": round(b.w, 3)}, "post", P(0, 0), "arm", (1, 1), ROUND),
            Put("hoe_boom", {"long": round(B, 3), "bend": round(b.up, 3), "wide": round(b.w, 3), "high": round(s, 4)}, "hoe", P(x, z), "arm", (1, 1), ROUND),
            Put("hoe_stick", {"long": round(S, 3), "wide": round(b.w * .62, 3), "high": round(s, 4), "r": round(b.k, 4)}, "dip", P(x1, z), "arm", (1, 1), ROUND),
            Put("scoop_rocker", {"long": round(high[1] - low[1], 4), "wide": round(b.w * .62, 3), "r": round(.034 * s, 3)}, "scoop_rocker", P(*low), "arm", (1, 1), ROUND),
            Put("scoop_bar", {"long": round(k["bar"], 4), "wide": round(b.w * .62, 3), "r": round(.034 * s, 3)}, "scoop_bar", P(*high), "arm", (1, 1), ROUND),
            Put("buckets", {"part": "digging", "sizes": (t, b.k, "used")}, "scoop", P(x2, z), "tool", (1, 1), ROUND)]
    marks = []
    for q, n, i in ((1, "left", "l"), (-1, "right", "r")):
        nodes.append(Node(f"hoe_foot_{i}", f"Foot, {n}", base, (b.xk + .32 * s, q * yt, zf), "slide", lambda p, at: zf * p["legs"] / 100, (0.0, 0.0, -1.0)))
        puts.append(Put("hoe_foot", {"high": round(s, 4)}, f"hoe_foot_{i}", (b.xk + .32 * s, q * yt, zf), "leg"))
        marks.append((f"hoe_foot_{i}", (b.xk + .32 * s, q * yt, zf)))
    ya, yl = .47 * s, .100 * s
    t = np.radians(np.arange(-90, 91))
    way = np.hypot(yl * np.cos(t) - .03 * s, ya - yl * np.sin(t))     # a swing cylinder is shortest somewhere on the way, not at an end
    span = float(way.min()) - .004, float(way.max()) + .004
    rams = [Ram(f"swing_{n}", f"Swing cylinder, {n}", ("slide", P(-.03 * s, z - (.40 if q > 0 else .325) * s, q * ya)), ("post", P(-yl, z - (.40 if q > 0 else .325) * s)), .026 * s, (0.0, 0.0, 1.0), span) for q, n in ((1, "left"), (-1, "right"))]
    foot = (x + .27 * s * math.cos(math.radians(-58)), z + .27 * s * math.sin(math.radians(-58)))
    rams += [Ram("hoe", "Cylinder of the digging boom", ("post", P(*foot)), ("hoe", P(x + .40 * B, z + .80 * b.up)), .048 * s), Ram("dip", "Cylinder of the digging stick", ("hoe", P(x + .40 * B, z + b.up + .275 * s)), ("dip", P(x1 - .35 * s, z + .070 * s)), .045 * s),
             Ram("scoop", "Cylinder of the digging bucket", ("dip", P(x1 + .02 * s, z + .26 * s)), ("scoop_rocker", P(*high)), .040 * s)]
    lines = []
    for j, q in enumerate(BOTH):
        y = q * b.w * .30
        lines += [hose(f"hoe_hose_{j + 1}", "Hose to the digging boom", "post", ("post", P(.18 * s, z + .10 * s, q * .149 * s)), (0, 0, 1), ("hoe", P(x + .22 * B, z + b.up * .55, q * (b.w / 2 + .016))), (1, 0, .5), .010, 1.10),
                  hose(f"dip_hose_{j + 1}", "Hose to the digging stick", "hoe", ("hoe", P(x1 - .34 * s, z + .13 * s, q * (b.w / 2 + .014))), (-1, 0, .5), ("dip", P(x1 + .30 * s, z + .13 * s, q * (b.w / 2 + .010))), (1, 0, .8), .009, 1.12)]
    moves = [MOVES[0], Move("slide", MOVES[1].label, -slide, slide, "m", .01), *MOVES[2:]]
    marks += [("hoe", P(x1, z)), ("dip", P(x2, z)), ("dip", P(x1 - .35 * s, z + .070 * s)), ("scoop", P(x2 + 1.15 * b.k, z - .44 * b.k)), ("scoop_rocker", P(*high))]
    return Rig(moves, nodes, puts, rams, lines, None, marks)


# --------------------------------------------------------------------------------------------- its shapes, x forward = away from the machine
@drawn
def frame(v):
    """Across the machine: two rails the carriage slides on, a tube at each end the foot comes out of."""
    s, W, d = v.high, v.wide, v.long
    x0, zl, zu, yt = -d, .60 * s, 1.20 * s, W / 2 - .095 * s
    out = []
    for z in (zl, zu):
        out.append(X.slab("SLIDE RAIL", "blackpaint", rounded([(x0 + .02 * s, z - .055 * s), (x0 + .11 * s, z - .055 * s), (x0 + .11 * s, z + .055 * s), (x0 + .02 * s, z + .055 * s)], .008, pick(2, 1, 1)), SIDE, -yt, yt, 0))
        out += X.few(rbox("SLIDE FACE", "steel", (.004, 2 * yt - .17 * s, .07 * s), (x0 + .111 * s, 0, z), 0, 0))
    out.append(X.slab("REAR PLATE", "blackpaint", [(-yt, zl), (yt, zl), (yt, zu), (-yt, zu)], FACING, x0, x0 + .03 * s, 0))
    for q in BOTH:
        y, x = q * yt, x0 + .08 * s
        o = rounded([(x - .065 * s, y - .065 * s), (x + .065 * s, y - .065 * s), (x + .065 * s, y + .065 * s), (x - .065 * s, y + .065 * s)], .016 * s, pick(4, 2, 1))
        hole = rounded([(x - .052 * s, y - .052 * s), (x + .052 * s, y - .052 * s), (x + .052 * s, y + .052 * s), (x - .052 * s, y + .052 * s)], .010 * s, pick(3, 1, 1))
        out.append(X.slab("FOOT TUBE", "body", o, TOP, .44 * s, 1.36 * s, pick(.003, 0, 0), seg=1, holes=[hole] if X.near() else []))
        out += [X.slab("FOOT TUBE", "body", o, TOP, 1.355 * s, 1.372 * s, 0)] if X.near() else []
        out += X.few(X.pin("FOOT PIN", (x, y, 1.27 * s), .085 * s, .018 * s, 0), X.slab("FOOT COLLAR", "body", K.grown(o, .012 * s), TOP, .44 * s, .50 * s, .003, holes=[hole]))
        out += X.few([rbox("REFLECTOR FOIL", "seal" if i % 2 else "lens_red", (.002, .10 * s, .05 * s), (x + .066 * s, y, (.86 + .05 * i) * s), 0, 0) for i in range(6)])
    M = Model(X.flat(out))
    M.boxes = [((.10 * s, 2 * yt, .7 * s), (x0 + .06 * s, 0, .9 * s))]
    return M


@drawn
def carriage(v):
    """The plate that slides: jaws round both rails, two eyes for the king pins, an eye at each end for a swing cylinder."""
    s, z = v.high, v.r
    out, xp = [], -.2875 * s
    o = rounded([(-.36 * s, .52 * s), (.36 * s, .52 * s), (.36 * s, 1.28 * s), (-.36 * s, 1.28 * s)], .05 * s, pick(5, 2, 1))
    out.append(X.slab("CARRIAGE", "body", o, FACING, xp, xp + .045 * s, pick(.006, 0, 0), seg=1))
    n = pick(32, 10, 3)
    for zc, t in ((z - .235 * s, .05 * s), (z + .30 * s, .05 * s)):   # the eyes of the king pins, below and above the post
        eye = np.concatenate([[(xp + .04 * s, .16 * s), (xp + .04 * s, -.16 * s)], np.stack([.085 * s * np.cos(a := np.linspace(-math.pi / 2, math.pi / 2, n)), .085 * s * np.sin(a)], 1)])
        out.append(X.slab("KING EYE", "body", K._ccw(eye), TOP, zc - t / 2, zc + t / 2, pick(.005, 0, 0), seg=1))
        if X.near():
            out.append(X.turned("KING PIN", "castiron", [(0, -t * .8), (.046 * s, -t * .8), (.046 * s, t * .8), (0, t * .8)], pick(20, 9, 5)).moved(UPRIGHT, (0, 0, zc)))
    for q in BOTH:
        zq = z - (.325 if q > 0 else .40) * s                         # (turned round: its left is the machine's right)
        for d in (-.034 * s, .034 * s) if X.near() else ():
            out.append(X.slab("CYLINDER FOOT", "body", rounded([(xp + .03 * s, q * .40 * s), (xp + .03 * s, q * .54 * s), (.0 * s, q * .51 * s), (.0 * s, q * .43 * s)][::q], .03 * s, pick(4, 1, 1)), TOP, zq + d - .006 * s, zq + d + .006 * s, 0))
        out.append(rbox("CYLINDER FOOT", "body", (.045 * s, .20 * s, .20 * s), (xp + .0225 * s, q * .44 * s, z - .32 * s), 0, 0))
        out += [tube("CYLINDER PIN", "castiron", [(-.03 * s, q * .47 * s, zq - .05 * s), (-.03 * s, q * .47 * s, zq + .05 * s)], .016 * s, pick(12, 6, 4))] if X.near() else []
    for zz in (.60 * s, 1.20 * s):                                    # the jaws hold the rails from above and below
        for d in (-.072 * s, .072 * s):
            out += X.few([rbox("CARRIAGE JAW", "castiron", (.09 * s, .16 * s, .024 * s), (xp - .035 * s, q * .24 * s, zz + d), .003, 1) for q in BOTH], [X.screw((xp + .045 * s, q * y_ * s, zz + d * .8), (1, 0, 0), .016) for q in BOTH for y_ in (.20, .28)])
    M = Model(X.flat(out))
    M.boxes = [((.08 * s, .72 * s, .76 * s), (xp, 0, .9 * s))]
    return M


@drawn
def post(v):
    """The post between the king pins: a casting that opens in two cheeks for the boom's pin and, under it, the boom cylinder's; its lever for the swing cylinders below."""
    s, z, w = v.high, v.r, v.wide
    t, c = .024 * s, w / 2 + .010 * s
    fx, fz = .26 * s + .27 * s * math.cos(math.radians(-58)), z + .27 * s * math.sin(math.radians(-58))
    out = []
    o = rounded([(-.07 * s, z - .205 * s), (fx - .03 * s, fz - .055 * s), (fx + .055 * s, fz - .04 * s), (fx + .060 * s, fz + .05 * s), (.345 * s, z - .02 * s), (.345 * s, z + .08 * s), (.20 * s, z + .085 * s), (.06 * s, z + .27 * s), (-.07 * s, z + .27 * s)],
                np.array([.03, .05, .05, .05, .06, .07, .07, .10, .03]) * s, pick(7, 3, 1))
    for q in BOTH:
        out.append(X.slab("SWING POST", "castiron", o, SIDE, *sorted((q * c, q * (c + t))), pick(.005, 0, 0), seg=1))
        if X.near():
            out += X.boss("PIN EYE", (.26 * s, q * (c + t * .7), z), t * .8, .068 * s, mat="castiron") + X.boss("PIN EYE", (fx, q * (c + t * .7), fz), t * .8, .048 * s, mat="castiron")
    if X.near():
        out += X.pin("BOOM PIN", (.26 * s, 0, z), c + t * 1.8, .036 * s, 1, 120) + X.pin("CYLINDER PIN", (fx, 0, fz), c + t * 1.7, .026 * s, 1, -60)
    n = pick(20, 9, 3)
    a = np.linspace(math.pi / 2, 3 * math.pi / 2, n)
    disc = np.concatenate([np.stack([.082 * s * np.cos(a) - .0 * s, (c + .003) * np.sin(a)], 1), [(.03 * s, -(c + .003)), (.03 * s, c + .003)]])
    for z0, z1 in ((z - .205 * s, z - .14 * s), (z + .16 * s, z + .270 * s)):
        out.append(X.slab("SWING POST", "castiron", K._ccw(disc), TOP, z0, z1, pick(.005, 0, 0), seg=1))
    out.append(rbox("SWING POST", "castiron", (.04 * s, 2 * c + .01, .36 * s), (-.045 * s, 0, z + .03 * s), 0, 0))
    if X.near():                                                      # the lever under the lower king eye
        out.append(X.turned("KING PIN", "castiron", [(0, 0), (.040 * s, 0), (.040 * s, .11 * s), (0, .11 * s)], pick(20, 9, 5)).moved(UPRIGHT, (0, 0, z - .29 * s)))
        lever = hulled(.060 * s, -.100 * s, .036 * s, pick(24, 10, 6))
        out += [X.slab("SWING LEVER", "castiron", lever, TOP, z - q * s - .008 * s, z - q * s + .008 * s, 0) for q in (.2895, .3625, .4375)]
        out += [tube("LEVER PIN", "castiron", [(-.100 * s, 0, z - .455 * s), (-.100 * s, 0, z - .28 * s)], .017 * s, pick(12, 6, 4))]
    return Model(X.flat(out))


def hulled(r0, x1, r1, n):
    """The outline round two circles on the x axis."""
    a = np.concatenate([X.circle(0, 0, r0, n), X.circle(x1, 0, r1, n)])
    return K._ccw(m3.CrossSection.hull_points([tuple(q) for q in a]).to_polygons()[0])


@drawn
def boom(v):
    """From the post's pin at 0 to the stick's at (``long``, 0), bent up; two plates with a box between them, open below where its cylinder lies, a fork in front."""
    L, up, w, s = v.long, v.bend, v.wide, v.high
    t = .018 * s
    h = .17 * s
    o = rounded([(-.075 * s, -.075 * s), (.09 * s, -.075 * s), (.30 * L, up - .86 * h), (.52 * L, up - .80 * h), (L - .10 * s, -.085 * s), (L + .085 * s, -.085 * s), (L + .085 * s, .085 * s), (L - .06 * s, .10 * s), (.60 * L, up + .40 * h), (.34 * L, up + .80 * h), (.12 * L, .105 * s), (.0, .085 * s), (-.075 * s, .075 * s)],
                np.array([.07, .15, .9, 1.1, .4, .075, .075, .2, 1.1, .9, .6, .10, .07]) * s, pick(9, 6, 1))
    top = lambda x: float(np.interp(x, [0, .12 * L, .34 * L, .60 * L, L], [.085 * s, .105 * s, up + .80 * h, up + .40 * h, .10 * s]))      # noqa: E731
    low = lambda x: float(np.interp(x, [0, .30 * L, .52 * L, L], [-.075 * s, up - .86 * h, up - .80 * h, -.085 * s]))      # noqa: E731
    out = []
    for q in BOTH:
        out.append(X.slab("DIG BOOM", "body", o, SIDE, *sorted((q * (w / 2 - t), q * w / 2)), pick(.004, 0, 0), seg=1))
    e = L - .30 * s
    xs = np.linspace(.47 * L, e, pick(9, 6, 3))
    box = [(x, low(x) + .016 * s) for x in xs] + [(x, top(x) - .016 * s) for x in np.linspace(e, .12 * L, pick(14, 8, 4))] + [(x, top(x) - .034 * s) for x in np.linspace(.12 * L, .46 * L, pick(9, 6, 3))]
    out.append(X.slab("DIG BOOM", "body", box, SIDE, -w / 2 + t - .001, w / 2 - t + .001, 0))
    fx, fz = .40 * L, up + .275 * s
    for q in BOTH:                                                    # the ears of the stick's cylinder on its back
        out += [] if K.light() else [X.slab("BOOM EAR", "body", rounded([(fx - .17 * s, top(fx) - .03 * s), (fx + .17 * s, top(fx) - .03 * s), (fx + .055 * s, fz + .050 * s), (fx - .055 * s, fz + .050 * s)], .045 * s, pick(6, 2, 1)), SIDE, *sorted((q * .044 * s, q * .062 * s)), pick(.003, 0, 0), seg=1)]
    if X.near():
        out += X.pin("CYLINDER PIN", (fx, 0, fz), .078 * s, .026 * s, 1, 90) + X.pin("CYLINDER PIN", (.40 * L, 0, .80 * up), w / 2 + .02 * s, .028 * s, 1, 30) + X.pin("STICK PIN", (L, 0, 0), w / 2 + .024 * s, .036 * s, 1, 170)
        for q in BOTH:
            out += X.boss("BOOM EYE", (L, q * (w / 2 + .004 * s), 0), .012 * s, .066 * s) + X.boss("BOOM EYE", (.40 * L, q * (w / 2 + .003 * s), .80 * up), .009 * s, .052 * s)
        y = w / 2 + .014
        out += X.few([X.pipe([(.24 * L, q * y, up * .72), (.50 * L, q * y, up + .02 * s), (.80 * L, q * y, up * .42 + .02 * s), (L - .34 * s, q * y, .13 * s)], .009, .15) for q in BOTH], [X.clamp((.62 * L, q * w / 2, up * .86 + .01 * s), (0, q, 0), (1, 0, -.35), 1, .03, .009) for q in BOTH])
    M = Model(X.flat(out))
    M.far = [X.slab("DIG BOOM", "body", [(0, -.1 * s), (.4 * L, up - h), (L, -.1 * s), (L, .1 * s), (.4 * L, up + h), (0, .1 * s)], SIDE, -w / 2, w / 2, 0)]
    return M


@drawn
def stick(v):
    """From the boom's end at 0 to the bucket's pin at (``long``, 0): a box, behind it the ear its cylinder pulls, on its back the foot of the bucket's cylinder."""
    L, w, s = v.long, v.wide, v.high
    k = bits(v.r)
    ex, ez = -.35 * s, .070 * s
    rx, rz = L + k["rocker"][0], k["rocker"][1]
    o = rounded([(.0, -.080 * s), (.10 * s, -.105 * s), (.60 * s, -.10 * s), (L - .10 * s, -.060 * s), (L + .058 * s, -.058 * s), (L + .058 * s, .052 * s), (rx, rz + .045 * s), (.55 * s, .095 * s), (.12 * s, .112 * s), (-.080 * s, .095 * s), (-.080 * s, -.070 * s)],
                np.array([.10, .15, 1.0, .4, .055, .055, .3, .8, .5, .06, .05]) * s, pick(16, 7, 1))
    out = [X.slab("DIG STICK", "body", o, SIDE, -w / 2, w / 2, pick(.008, .004, 0), seg=pick(2, 1, 1))]
    fx, fz = .02 * s, .26 * s
    ear = rounded([(ex - .056 * s, ez - .056 * s), (ex, ez - .056 * s), (.14 * s, -.085 * s), (.17 * s, .080 * s), (.0, .115 * s), (ex, ez + .056 * s), (ex - .056 * s, ez + .056 * s)], np.array([.055, .1, .06, .06, .3, .1, .055]) * s, pick(10, 8, 1))
    for q in BOTH:                                                    # two cheeks reach behind the pin, the cylinder between them
        out.append(X.slab("STICK CHEEK", "body", ear, SIDE, *sorted((q * (w / 2 - .003), q * (w / 2 + .012 * s))), pick(.003, 0, 0), seg=1))
        out.append(X.slab("STICK EAR", "body", rounded([(fx - .12 * s, .13 * s), (fx + .20 * s, .12 * s), (fx + .055 * s, fz + .050 * s), (fx - .050 * s, fz + .050 * s)], .042 * s, pick(6, 2, 1)), SIDE, *sorted((q * .042 * s, q * .058 * s)), pick(.003, 0, 0), seg=1))
    if X.near():
        out += X.pin("CYLINDER PIN", (fx, 0, fz), .074 * s, .024 * s, 1, 90) + X.pin("CYLINDER PIN", (ex, 0, ez), w / 2 + .022 * s, .026 * s, 1, 160)
        for q in BOTH:
            out += X.boss("STICK EYE", (0, q * (w / 2 + .013 * s), 0), .006 * s, .060 * s) + X.boss("STICK EYE", (rx, q * (w / 2 - .001), rz), .004, .046 * s) + X.boss("STICK EYE", (L, q * (w / 2 + .000 * s), 0), .006, .052 * s)
    M = Model(X.flat(out))
    M.far = [X.slab("DIG STICK", "body", [(ex, ez), (0, -.1 * s), (L, -.05 * s), (L, .05 * s), (.2 * s, .16 * s)], SIDE, -w / 2, w / 2, 0)]
    return M


@drawn
def rocker(v):
    """A pair of plates from the stick (0) to the bucket cylinder's end (up ``long``)."""
    L, r, h = v.long, v.r, v.wide / 2
    out = [X.slab("SCOOP ROCKER", "castiron", rounded([(-1.35 * r, -1.35 * r), (1.35 * r, -1.35 * r), (1.0 * r, L * .5), (1.35 * r, L + 1.35 * r), (-1.35 * r, L + 1.35 * r), (-1.0 * r, L * .5)], [1.3 * r, 1.3 * r, 6 * r, 1.3 * r, 1.3 * r, 6 * r], pick(8, 4, 1)), SIDE, *sorted((q * (h + .006), q * (h + .006 + .55 * r))), pick(.004, 0, 0), seg=1) for q in BOTH]
    if X.near():
        out += X.pin("ROCKER PIN", (0, 0, 0), h + 2.0 * r, .60 * r, 1, -90) + X.pin("ROCKER PIN", (0, 0, L), h + 2.0 * r, .60 * r, 1, 90)
    return Model(X.flat(out))


@drawn
def bar(v):
    """The link between the rocker and the bucket: a plate on each side of the rocker, joined next to the bucket."""
    L, r, h = v.long, v.r, v.wide / 2 + .010 + .55 * v.r
    o = rounded([(-1.3 * r, -1.3 * r), (1.0 * r, -1.3 * r), (2.4 * r, -.80 * r), (L - 2.4 * r, -.80 * r), (L - 1.0 * r, -1.3 * r), (L + 1.3 * r, -1.3 * r), (L + 1.3 * r, 1.3 * r), (L - 1.0 * r, 1.3 * r), (L - 2.4 * r, .80 * r), (2.4 * r, .80 * r), (1.0 * r, 1.3 * r), (-1.3 * r, 1.3 * r)],
                [1.25 * r, .8 * r, 1.4 * r, 1.4 * r, .8 * r, 1.25 * r, 1.25 * r, .8 * r, 1.4 * r, 1.4 * r, .8 * r, 1.25 * r], pick(7, 3, 1))
    out = [X.slab("SCOOP LINK", "castiron", o, SIDE, *sorted((q * h, q * (h + .55 * r))), pick(.003, 0, 0), seg=1) for q in BOTH]
    out.append(rbox("SCOOP LINK", "castiron", (1.1 * r, 2 * h + .004, 1.2 * r), (L - 2.4 * r, 0, 0), pick(.004, 0, 0), pick(1, 0, 0)))
    return Model(X.flat(out))


@drawn
def foot(v):
    """The leg inside its tube, a plate under it; 0 = under the plate."""
    s = v.high
    q = .049 * s
    out = [X.slab("FOOT LEG", "steel" if not X.near() else "greypaint", rounded([(-q, -q), (q, -q), (q, q), (-q, q)], .010 * s, pick(3, 1, 1)), TOP, .05 * s, .95 * s, 0)]
    out.append(X.slab("FOOT PLATE", "castiron", rounded([(-.13 * s, -.080 * s), (.13 * s, -.080 * s), (.13 * s, .080 * s), (-.13 * s, .080 * s)], .03 * s, pick(5, 2, 1)), TOP, 0, .022 * s, pick(.004, 0, 0), seg=1))
    out += X.few(X.slab("FOOT RIB", "castiron", [(-.11 * s, .02 * s), (.11 * s, .02 * s), (.05 * s, .085 * s), (-.05 * s, .085 * s)], SIDE, -.058 * s, -.050 * s, 0), X.slab("FOOT RIB", "castiron", [(-.11 * s, .02 * s), (.11 * s, .02 * s), (.05 * s, .085 * s), (-.05 * s, .085 * s)], SIDE, .050 * s, .058 * s, 0))
    return Model(X.flat([*out, rbox("FOOT PLATE", "castiron", (.12 * s, .11 * s, .05 * s), (0, 0, .045 * s), 0, 0)]))


def fits(v):
    b = Behind(v)
    lo, hi = round(.58 * b.B, 2), round(.80 * b.B, 2)
    out = [(f"To this boom goes a stick of {lo:g} to {hi:g} m, not {v.stick:g}", ("stick",))] if v.stick is not None and not lo - 1e-6 <= v.stick <= hi + 1e-6 else []
    most = round(1.0 * b.s, 2)
    return out + ([(f"A digging bucket of {v.wide:g} m is too wide for this arm: at most {most:g} m", ("wide",))] if v.wide is not None and v.wide > most + 1e-6 else [])


MODULES = (
    Legs("hoe", "Digging arm that slides, and two feet", None, asks=("rear", "width", "n"), room=lambda v: .30, rig=rig, moves=MOVES, fits=fits, fields=(Number("stick", "Length of the digging stick", 1.2, 2.2, .05), Number("wide", "Width of the digging bucket", .30, 1.0, .05))),
    Shape("hoe_frame", "Frame of the digging arm", frame, asks=("wide", "high", "long", "drop")), Shape("hoe_carriage", "Carriage", carriage, asks=("high", "r")), Shape("hoe_post", "Post that swings", post, asks=("high", "r", "wide")),
    Shape("hoe_boom", "Digging boom", boom, asks=("long", "bend", "wide", "high")), Shape("hoe_stick", "Digging stick", stick, asks=("long", "wide", "high", "r")), Shape("scoop_rocker", "Rocker of the digging bucket", rocker, asks=("long", "wide", "r")),
    Shape("scoop_bar", "Link of the digging bucket", bar, asks=("long", "wide", "r")), Shape("hoe_foot", "Foot", foot, asks=("high",)))
