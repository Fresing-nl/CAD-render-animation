"""The two arms of a loader on steel tracks (task 0891f, round 2) with the bucket's one cylinder over a rocker the other way round ("Z").

Its numbers are read from the side and front view of a loader of 22 t (``tasks/0891/REF-crawler-loader.md``), metres: x from the front idler's middle, z from the
ground; ``k`` = this one's size against that. ``geo`` = where everything is; the body and the cab ask it."""
from __future__ import annotations

from types import SimpleNamespace

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, pick, rounded, tube
from ..kit import FRONT, Model
from ._kit import SIDE, Arm, Move, Node, Number, Put, Ram, Rig, Shape, angle_xz, back_of, hooks_at, hose, linked, math, np, plate, rbox

A, B = (-1.030, 1.870), (1.390, .265)                                 # the arms' pin, the bucket's as it drives
M, TOP, LOW, EAR = (.844, 1.552), (.821, 2.029), (.682, .642), (1.381, .523)      # the rocker's pins, the link's on the bucket
SEAT = (-.835, 2.024)                                                 # the tipping cylinder's pin on the body
FOOT, HAND = (-1.080, 1.260), (.470, 1.100)                           # the lifting cylinder's
YA, T = .4735, .045                                                   # an arm's middle, half as thick
DOWN, UP = -6.0, 83.0
MOVES = (Move("raise", "Arms up", DOWN, UP, "°", .5, 4.0), Move("tip", "Bucket tipped back", -45.0, 40.0, "°", 1.0, 36.0))


def geo(v) -> SimpleNamespace:
    x, _y, z = v.arm
    k = z / A[1]
    S = lambda p: (x + (p[0] - A[0]) * k, p[1] * k)                   # noqa: E731    a place of the drawing on this machine
    return SimpleNamespace(k=k, S=S, M=lambda P: np.stack([np.asarray(S(q)) for q in np.asarray(P, float)[:, :2]]), y=v.arm_wide / 2)


def high_at(v, a) -> float:
    k, a = v.arm[2] / A[1], math.radians(a)
    return v.arm[2] + k * (math.sin(a) * (B[0] - A[0]) + math.cos(a) * (B[1] - A[1]))


def up_to(v) -> float:
    """The smaller machine's arms go less far up."""
    return UP if v.arm[2] / A[1] > .975 else 76.9


def work(v):
    low, most = math.ceil((v.arm[2] + .3) * 20) / 20, math.floor(high_at(v, up_to(v) - .2) * 20 + .4) / 20
    if v.height is None:
        return {"height": most}, []
    bad = [] if low - .005 <= v.height <= most + .005 else [(f"These arms lift the bucket's pin to between {low:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
    return {"height": min(most, max(low, v.height))}, bad


def rig(v, base) -> Rig:
    g = geo(v)
    k, y = g.k, g.y
    P = lambda q, yy=0.0: (g.S(q)[0], yy, g.S(q)[1])                  # noqa: E731
    pin, out = P(B), .13 * k + back_of(v)
    m, low, ear = P(M), P(LOW), P(EAR)
    bar = math.hypot(ear[0] - low[0], ear[2] - low[2])
    nodes = [Node("arms", "Lifting arms", base, P(A), "y", lambda p, at: p["raise"]), Node("bucket", "Tool", "arms", pin, "y", lambda p, at: p["tip"] - p["raise"]),
             Node("rocker", "Rocker", "arms", m, "y", lambda p, at: linked(m, low, at("bucket", ear, "arms"), bar, -1)),
             Node("bar", "Link", "rocker", low, "y", lambda p, at: angle_xz(at("bucket", ear, "rocker") - np.array(low)) - angle_xz(np.array(ear) - np.array(low)))]
    z = .15 * k
    s = (round(k, 4),)
    puts = [Put("crawler_beams", {"sizes": s, "wide": round(2 * y, 4), "klass": f"FR L{v.klass.replace('_', '')}"}, "arms", P(A), "arm"), Put("crawler_rocker", {"sizes": s}, "rocker", m, "arm"), Put("crawler_link", {"sizes": s}, "bar", low, "arm"),
            Put("crawler_ears", {"sizes": s, "wide": round(2 * y, 4), "long": round(out - back_of(v), 4), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - z, 3)}, "bucket", pin, "arm"),
            Put("crawler_towers", {"sizes": s, "wide": round(2 * y, 4)}, base, (v.arm[0] - A[0] * k, 0.0, 0.0), "arm")]
    rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, P(FOOT, q * y)), ("arms", P(HAND, q * y)), .068 * k) for q, t in ((1, "left"), (-1, "right"))]
    rams.append(Ram("tip", "Tipping cylinder", (base, P(SEAT)), ("rocker", P(TOP)), .078 * k))
    lines = [hose(f"arm_hose_{i + 1}", "Hose to the arms", base, (base, P((-.780, 1.725), q * .22 * k)), (.35, 0, .94), ("arms", P((-.62, 1.90), q * (y - (T + .030) * k))), (.9, 0, -.2), .016 * k, 1.15) for i, q in enumerate(BOTH)]
    a = v.height
    lo, hi = 0.0, UP
    for _i in range(40):
        c = (lo + hi) / 2
        lo, hi = (c, hi) if high_at(v, c) < a else (lo, c)
    return Rig([Move("raise", "Arms up", DOWN, round(lo, 1), "°", .5, 4.0), MOVES[1]], nodes, puts, rams, lines, ("bucket", (pin[0] + out, 0.0, pin[2] - z)), [("arms", pin), ("rocker", P(TOP))])


# --------------------------------------------------------------------------------------------- the shapes
# one arm from the side, (x, z, how round the corner is): from the rear pin along the upper edge, over the knee, down to the bucket's pin and back below
BEAM = [(-1.170, 2.010, .14), (-.930, 2.020, .10), (-.500, 1.935, .6), (.020, 1.855, .8), (.330, 1.765, .35), (.550, 1.640, .20), (.760, 1.720, .10), (.955, 1.660, .11), (.940, 1.420, .20), (.830, 1.060, .8), (1.025, .750, .5), (1.262, .415, .12), (1.492, .368, .10), (1.492, .162, .10),
        (1.130, .195, .15), (.790, .545, .3), (.560, .860, .10), (.590, .985, .06), (.585, 1.190, .09), (.330, 1.290, .20), (-.030, 1.440, .5), (-.560, 1.645, .5), (-.920, 1.765, .12), (-1.170, 1.740, .13)]


def M_(k, P, o=A):
    return (np.asarray(P, float)[..., :2] - o) * k


def line_(P, k, n, o=A):
    P = np.asarray(P, float)
    return rounded(M_(k, P, o), P[:, 2] * k, n)


@drawn
def beams(v):
    """Both arms from their pin at 0 down to the bucket's: thick plates with cast eyes, two tubes between them, the rocker on the front one."""
    (k,), y = v.sizes, v.wide / 2
    t, mat = T * k, "body"
    p = lambda q, yy=0.0: (float(M_(k, q)[0]), yy, float(M_(k, q)[1]))      # noqa: E731
    o = line_(BEAM, k, pick(5, 2, 1))
    if K.light():
        o = M_(k, [(-1.17, 1.75), (-.03, 1.43), (.40, 1.0), (.56, .80), (1.13, .17), (1.5, .20), (1.3, .43), (.83, 1.1), (.95, 1.66), (.56, 1.66), (.02, 1.88), (-1.1, 2.0)])
    out = []
    for s in BOTH:
        out.append(X.slab("LIFT ARM", mat, o, SIDE, s * y - t, s * y + t, pick(.007, 0, 0), seg=1, angle=30))
        if not X.near():
            continue
        for q, r, e in ((A, .125, .020), (B, .100, .018), (M, .115, .012)):
            out += [X.turned("ARM EYE", mat, [(0, 0), (r * k, 0), (r * k, e * k - .004), (r * k - .005, e * k), (0, e * k)], pick(20, 9, 5)).moved(np.diag([1.0, w, w * 1.0]), p(q, s * y + w * t)) for w in (BOTH if K.close() or q == M else ())]
        out += X.pin("ARM PIN", p(A, s * y), t + .040 * k, .055 * k, 0, 60, side=(s,)) + X.pin("BUCKET PIN", p(B, s * y), t + .062 * k, .048 * k, s, 150, side=(s,))
        # the lifting cylinder's rod in a fork: a plate on each side of the arm, welded along its lower edge
        e = rounded(M_(k, [(.610, 1.290), (.300, 1.325), (-.100, 1.480), (-.100, 1.445), (.200, 1.300), (.345, 1.200), (.385, 1.015), (.575, 1.015)]), [.06 * k, .01, .01, .01, .2 * k, .10 * k, .080 * k, .080 * k], pick(5, 2, 1))
        out += [X.slab("CYLINDER EAR", mat, e, SIDE, *sorted((s * y + q * (t - .004), s * y + q * (t + .026 * k))), pick(.004, 0, 0), seg=1) for q in BOTH]
        out += X.pin("CYLINDER PIN", p(HAND, s * y), t + .040 * k, .040 * k, 0, 90, side=(s,))
        out += X.pipe([(*p(q)[:1], s * (y - t - .020 * k), p(q)[2]) for q in ((-.60, 1.885), (-.02, 1.79), (.24, 1.70))], .013 * k, .15 * k) if K.close() else []
    for q, r in ((M, .082), ((.250, 1.500), .085)):
        x, _y, z = p(q)
        out.append(X.turned("CROSS TUBE", mat, [(0, -y + t - .003), (r * k, -y + t - .003), (r * k, y - t + .003), (0, y - t + .003)], pick(30, 10, 5)).moved(t=(x, 0, z)))
        for s in BOTH:
            out += few(X.turned("CROSS TUBE", mat, [(.05 * k, -.002), ((r + .026) * k, -.002), ((r + .004) * k, .022 * k), (.05 * k, .022 * k)], 32).moved(np.diag([1.0, -s, -s * 1.0]), (x, s * (y - t), z)))
    if K.close():                                                     # grease lines go to the front pins
        for s in BOTH:
            out.append(tube("PIPE", "blackpaint", K.through([(p(q)[0], s * (y - t - .008), p(q)[2]) for q in ((.25, 1.62), (.55, 1.50), (.80, 1.10), (1.05, .62), (1.27, .36))], .16), .005, 5))
    if v.klass and X.near():
        for s in BOTH:
            q = X.bold(v.klass, .150 * k)
            if q:
                x, _y, z = p((-.020, 1.600))
                w = K.against((x, s * (y + t + .0008), z), (0, s, 0))
                lean = s * math.atan(.215)
                Q = np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1.0]])
                mid = min(a.V[:, 0].min() for a in q) + max(a.V[:, 0].max() for a in q)
                for a in q:
                    a.mat = "blackpaint"
                out += [a.moved(t=(-mid / 2, 0, 0)).moved(Q).moved(*w) for a in q]
    m = Model(X.flat(out))
    m.far = [plate("LIFT ARM", mat, M_(k, [(-1.17, 1.75), (-.03, 1.43), (.55, .85), (1.2, .17), (1.5, .3), (.85, 1.1), (.56, 1.66), (-1.1, 2.0)]), SIDE, s * y - t, s * y + t, 0) for s in BOTH]
    return m


ROCK = [(.700, 2.115, .115), (.950, 2.115, .115), (1.020, 1.560, .30), (.820, .640, .115), (.650, .530, .115), (.560, .640, .115), (.670, 1.450, .35)]


@drawn
def rocker(v):
    """A tall cast lever, a fork at its upper end for the cylinder and at its lower one for the link."""
    (k,) = v.sizes
    n = pick(9, 3, 1)
    o = line_(ROCK, k, n, M)
    p = lambda q, yy=0.0: (float(M_(k, q, M)[0]), yy, float(M_(k, q, M)[1]))      # noqa: E731
    h, t = .125 * k, .036 * k
    out = [X.slab("ROCKER", "body", o, SIDE, *sorted((s * h, s * (h - t))), pick(.007, 0, 0), seg=pick(2, 1, 1)) for s in BOTH]
    # between its cheeks: a solid middle, open round the two pins
    c = cross(K.grown(o, -.016 * k)) - cross(K.circle(*p(TOP)[::2], .165 * k, 28)) - cross(K.circle(*p(LOW)[::2], .150 * k, 28)) - cross(K.circle(0, 0, .083 * k, 24)) - cross([p(TOP)[::2], (-1, p(TOP)[2] + .5), (-1, p(TOP)[2] - .2)])
    out += [K.sheet("ROCKER WEB", "body", q, SIDE, -h + t - .002, h - t + .002, 0) for q in c.simplify(.002).decompose() if q.area() > .01 * k * k]
    if X.near():
        out += [q for s in BOTH for q in X.boss("ROCKER EYE", (0, s * h, 0), .018 * k, .150 * k, .083 * k)]
    for q in (TOP, LOW):
        out += X.pin("ROCKER PIN", p(q), h + .026 * k, .045 * k, 1, 90 if q is TOP else -90)
    return Model(X.flat(out))


@drawn
def link(v):
    """The bar from the rocker to the bucket, as it lies when the bucket is flat."""
    (k,) = v.sizes
    a = np.array([0.0, 0.0])
    b = M_(k, EAR, LOW)
    L = float(np.hypot(*b))
    r, h = .085 * k, .070 * k
    o = rounded([(-r, -r), (r, -r), (2.3 * r, -.62 * r), (L - 2.3 * r, -.62 * r), (L - r, -r), (L + r, -r), (L + r, r), (L - r, r), (L - 2.3 * r, .62 * r), (2.3 * r, .62 * r), (r, r), (-r, r)],
                [r * .98, .5 * r, r, r, .5 * r, r * .98, r * .98, .5 * r, r, r, .5 * r, r * .98], pick(7, 3, 1))
    c, s = b / L
    out = [X.slab("LINK", "body", o, SIDE, -h, h, pick(.010, .005, 0), seg=pick(2, 1, 1)).moved(np.array([[c, 0, -s], [0, 1.0, 0], [s, 0, c]]))]
    del a
    return Model(X.flat(out))


@drawn
def ears(v):
    """What is welded to the bucket: a plate on both sides of each arm, a pair in the middle for the link."""
    (k,), y, L = v.sizes, v.wide / 2, v.long
    t, r = .016 * k, .105 * k
    x, z = M_(k, EAR, B)
    n = pick(7, 3, 1)
    out = []
    low = [(-r, -r), (L + .010, -r - .02 * k), (L + .010, 1.9 * r), (.4 * r, 1.45 * r), (-r, r)]
    up = [(x - r * .95, z - r * .95), (x + .4 * r, z - r * .95), (L + .010, z - 1.6 * r), (L + .010, z + 1.3 * r), (x + .4 * r, z + r * .95), (x - r * .95, z + r * .95)]
    for s in BOTH:
        for q in BOTH:
            out.append(X.slab("BUCKET EAR", "greypaint", rounded(low, [r * .97, .01, .01, .05 * k, r * .97], n), SIDE, *sorted((s * y + q * (T + .024) * k, s * y + q * (T + .024) * k + q * 2 * t)), pick(.004, 0, 0), seg=1))
        out.append(X.slab("BUCKET EAR", "greypaint", rounded(up, [r * .93, .05 * k, .01, .01, .05 * k, r * .93], n), SIDE, *sorted((s * .086 * k, s * .086 * k + s * 2 * t)), pick(.004, 0, 0), seg=1))
    out += X.pin("BUCKET PIN", (x, 0, z), .145 * k, .043 * k, 1, 90)
    a, b = -r - .02 * k, max(v.high, z + 1.35 * r)
    w = max(y + .10 * k, v.bend)                                      # it leaves room for the arms' heels when the bucket hangs right down
    o = [(-w, a)]
    for q in (-y, y):
        o += [(q - (T + .020) * k, a), (q - (T + .020) * k, .2 * r), (q + (T + .020) * k, .2 * r), (q + (T + .020) * k, a)]
    out.append(X.slab("EAR PLATE", "greypaint", o + [(w, a), (w, b), (-w, b)], FRONT, L - .030, L, pick(.004, 0, 0), seg=1))
    return Model(X.flat(out))


POST = [(-.900, 1.120, .04), (-.895, 1.900, .12), (-.965, 2.075, .13), (-1.150, 2.075, .10), (-1.215, 1.840, .25), (-1.290, 1.560, .10), (-1.290, 1.120, .04)]


@drawn
def towers(v):
    """The two towers in front of the cab: each arm and each lifting cylinder stands between two plates; between them the seat of the tipping cylinder."""
    (k,), y = v.sizes, v.wide / 2
    n = pick(9, 3, 1)
    o = line_(POST, k, n, (0, 0))
    out = []
    h0, h1 = (T + .044) * k, (T + .070) * k
    for s in BOTH:
        for q in BOTH:
            a, b = sorted((s * y + q * h0, s * y + q * h1))
            out.append(X.slab("ARM TOWER", "body", o, SIDE, a, b, pick(.006, 0, 0), seg=pick(2, 1, 1)))
            if X.near():
                for c, r in ((A, .110), (FOOT, .100)):
                    out += X.boss("TOWER EYE", (c[0] * k, s * y + q * h1, c[1] * k), .012 * k, r * k, edge=.005)
        if X.near():
            c = cross(o)
            ring = (c.offset(-.014 * k, X.m3.JoinType.Round, 2.0, 24) - c.offset(-.032 * k, X.m3.JoinType.Round, 2.0, 24)) ^ cross(M_(k, [(-1.5, 1.0), (-1.205, 1.0), (-1.205, 2.2), (-1.5, 2.2)], (0, 0)))
            out += [K.sheet("ARM TOWER", "body", q, SIDE, s * y - h0 - .002, s * y + h0 + .002, 0) for q in ring.simplify(.001).decompose() if q.area() > 1e-4]
            out.append(rbox("ARM TOWER", "body", (.36 * k, 2 * h0 + .004, .020), (-1.095 * k, s * y, 1.135 * k), 0, 0))
            out += X.pin("CYLINDER PIN", (FOOT[0] * k, s * y, FOOT[1] * k), h1 + .024 * k, .042 * k, s, 90, side=(s,))
    x, z = SEAT[0] * k, SEAT[1] * k
    for q in BOTH:
        out.append(X.slab("CYLINDER SEAT", "body", rounded(M_(k, [(-.745, 1.925), (-.745, 2.115), (-.925, 2.115), (-1.120, 1.900), (-1.120, 1.640), (-.700, 1.640)], (0, 0)), [.088 * k, .088 * k, .088 * k, .1 * k, .01, .05 * k], n), SIDE, *sorted((q * .105 * k, q * .145 * k)), pick(.005, 0, 0), seg=1))
    out += X.pin("CYLINDER PIN", (x, 0, z), .170 * k, .046 * k, 1, 180)
    return Model(X.flat(out))


STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": .9, "tip": (-40.0,)}}
MODULES = (
    Arm("crawler_lift", "Loader arms", None, asks=("arm", "arm_wide", "face", "lifts", "top", "klass"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",), stands=STANDS, fields=(Number("height", "Bucket's pin up to", 2.2, 4.5, .05),)),
    Shape("crawler_beams", "Lifting arms", beams, asks=("sizes", "wide", "klass")), Shape("crawler_rocker", "Rocker", rocker, asks=("sizes",)), Shape("crawler_link", "Link", link, asks=("sizes",)),
    Shape("crawler_ears", "Bucket ears", ears, asks=("sizes", "wide", "long", "bend", "high")), Shape("crawler_towers", "The arms' towers", towers, asks=("sizes", "wide")))
