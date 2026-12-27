"""The two arms of a skid steer loader (task 0891f, drawn again after real ones in round 2): pinned at the very back above the engine, down along the cab in one bent
plate and in front of the wheels to the plate that holds the tool.

``geo`` = where everything on such a machine is, worked out from the plan: the body, the cab and the arms ask it. Its numbers are read from the side and top
view of a track loader of 3.7 t (``tasks/0891/REF-skid-steer.md``), metres: x from the middle of its front idler, z from the ground; ``k`` = this one's size
against that. Two ways up: round one pin, or on a short link behind and a long bar under the arm, so that the bucket's pin goes nearly straight up and
still stands well before the wheels at the top.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..kit import Model
from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, pick, rounded, tube
from ._kit import SIDE, back_of, hooks_at, Arm, Move, Node, Number, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, plate, rbox

HIGH = 3.023                                                          # how high the drawn one's bucket pin goes
PZ, PIN = .155, .315                                                  # the pin's height with the bucket flat on the ground; its x
C, REAR = (-1.830, 1.475), (-1.667, 1.830)                            # the arms' pin: round one pin; on the link
A, B, D = (-1.914, 1.200), (-.115, .885), (-1.387, 1.150)             # the link's foot, the bar's foot, the bar's pin on the arm
G, H = (-1.690, .630), (-1.400, 1.410)                                # the lifting cylinder's two pins
G1, H1 = (-1.720, .740), (-.960, 1.215)                               # … on arms that turn round one pin
KNEE, LEVER = (.115, .850), (.175, 61.0)                              # the tipping cylinder's pin on the arm; on the plate: how far from the bucket's pin, at what angle
T, GAP = .046, .034                                                   # half an arm's thickness; free between it and the hood
AHEAD = .135                                                          # from the bucket's pin to the face the tool hangs on
SPAN = PIN - REAR[0]


def ahead(v, k) -> float:
    """From the bucket's pin to the tool's x = 0."""
    return AHEAD * k + back_of(v)


def geo(v) -> SimpleNamespace:
    x, _y, z = v.arm
    k, y = z / REAR[1], v.arm_wide / 2
    S = lambda p: (x + (p[0] - REAR[0]) * k, p[1] * k)                # noqa: E731    a place of the drawing on this machine
    return SimpleNamespace(k=k, S=S, y=y, t=T * k, hb=y - (T + GAP) * k, out=y + .096 * k, pin=(x + SPAN * k, PZ))


def lift(v):
    """How the arms go up: (the link's angle, the bucket's pin (x, z)) at an angle of the arms."""
    g = geo(v)
    p = np.array(g.pin)

    def turned(q, a):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        return np.array([c * q[0] - s * q[1], s * q[0] + c * q[1]])
    if v._module.id == "skid_radial":
        c = np.array(g.S(C))
        return lambda a: (0.0, c + turned(p - c, a))
    a_, b_, c_, d_ = (np.array(g.S(q)) for q in (A, B, REAR, D))
    r, side = float(np.hypot(*(d_ - b_))), 1
    v0 = b_ - (d_ - c_) - a_
    side = 1 if v0[0] * (c_ - a_)[1] - v0[1] * (c_ - a_)[0] > 0 else -1

    def at(a):
        t = b_ - turned(d_ - c_, a)
        q = linked((a_[0], 0, a_[1]), (c_[0], 0, c_[1]), (t[0], 0, t[1]), r, side)
        return q, a_ + turned(c_ - a_, q) + turned(p - c_, a)
    return at


def angle_for(v, z, most=74.0) -> float:
    f, lo, hi = lift(v), 0.0, most
    for _k in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m)[1][1] < z else (lo, m)
    return lo


def work(v):
    f, up = lift(v), dict(v.n)["up"]
    low, most = math.ceil((v.top + .15) * 20) / 20, math.floor(f(73.5)[1][1] * 20) / 20
    if v.height is None:
        return {"height": round(min(up, most), 2)}, []
    bad = [] if low - .005 <= v.height <= most + .005 else [(f"These arms lift the bucket's pin to between {low:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
    return {"height": min(most, max(low, v.height))}, bad


def rig(v, base) -> Rig:
    g, f, straight = geo(v), lift(v), v._module.id == "skid_vertical"
    k, y, S = g.k, g.y, g.S
    P = lambda q, yy=0.0, dz=0.0: (S(q)[0], yy, S(q)[1] - dz * k)     # noqa: E731
    pin, out = (g.pin[0], 0.0, PZ), ahead(v, k)
    rear = REAR if straight else C
    nodes, puts = [], []
    if straight:
        a, b, long = P(A), P(B), math.dist(S(B), S(D))
        nodes += [Node("link", "Rear links", base, a, "y", lambda p, at: f(p["raise"])[0]), Node("arms", "Lifting arms", "link", P(REAR), "y", lambda p, at: p["raise"] - f(p["raise"])[0]),
                  Node("control", "Control links", base, b, "y", lambda p, at: angle_xz(at("arms", P(D)) - np.array(b)))]
        for s in BOTH:
            puts += [Put("skid_link", {"sizes": (round(k, 4),)}, "link", (a[0], s * y, a[2]), "arm", (1, s)),
                     Put("skid_bar", {"sizes": (round(k, 4),), "long": round(long, 4)}, "control", (b[0], s * y, b[2]), "arm", (1, s))]
    else:
        nodes.append(Node("arms", "Lifting arms", base, P(C), "y", lambda p, at: p["raise"]))
    nodes.append(Node("bucket", "Tool", "arms", pin, "y", lambda p, at: p["tip"] - p["raise"]))
    lever = (pin[0] + LEVER[0] * k * math.cos(math.radians(LEVER[1])), 0.0, pin[2] + LEVER[0] * k * math.sin(math.radians(LEVER[1])))
    name = f"FR {'T' if v.run.startswith('skid_track') else 'S'} {v.klass.replace('_', '')}"
    for s in BOTH:
        puts.append(Put("skid_arm", {"sizes": (round(k, 4), round(PZ / k, 4), straight), "side": s, "klass": name}, "arms", (P(rear)[0], s * y, P(rear)[2]), "arm"))
    puts += [Put("skid_cross", {"sizes": (round(k, 4), round(PZ / k, 4)), "wide": round(2 * (y - g.t), 4)}, "arms", pin, "arm"),
             Put("skid_plate", {"sizes": (round(k, 4),), "wide": round(2 * y, 4), "long": round(out - back_of(v), 4), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - PZ, 3)}, "bucket", pin, "arm")]
    at = lambda q, s: (q[0], s * y, q[2])                             # noqa: E731
    rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, at(P(G if straight else G1), s)), ("arms", at(P(H if straight else H1), s)), .038 * k) for s, t in ((1, "left"), (-1, "right"))]
    rams += [Ram(f"tip_{t}", f"Tipping cylinder, {t}", ("arms", at(P(KNEE), s)), ("bucket", at(lever, s)), .030 * k) for s, t in ((1, "left"), (-1, "right"))]
    # two hoses from the engine's side over the rear pins to the pipes along each arm
    lines = [hose(f"arm_hose_{t}_{i + 1}", f"Hose to the arms, {t}", base, (base, P((-1.560 - .05 * i, 1.425), s * (g.hb - (.050 + .03 * i) * k))), (0, 0, 1), ("arms", P(PIPES[straight][0], s * (y - g.t - .012 * k), .024 * i)), PIPES[straight][2], .0095 * k, 1.10)
             for s, t in ((1, "left"), (-1, "right")) for i in range(2)]
    puts.append(Put("skid_feet", {"sizes": (round(k, 4), straight, round(v.deck, 4)), "wide": round(2 * y, 4), "thick": round(g.hb, 4), "long": round(g.out, 4)}, base, (v.arm[0] - REAR[0] * k, 0.0, 0.0), "arm"))
    top = angle_for(v, v.height)
    moves = [Move("raise", "Arms up", 0.0, round(top, 1), "°", .5, round(angle_for(v, .26 * k), 1)), MOVES[1]]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (pin[0] + out, 0.0, 0.0)), [("arms", pin), ("arms", P((KNEE[0], 1.11)))])


MOVES = (Move("raise", "Arms up", 0.0, 74.0, "°", .5, 2.5), Move("tip", "Bucket tipped back", -45.0, 30.0, "°", 1.0, 25.0))


# --------------------------------------------------------------------------------------------- the shapes
# from the side, (x, z, how round the corner is): from the rear pin along the lower edge, down the leg, round the bucket's pin, up in front and back over the top
LEG = [(-.110, .938, .25), (-.018, .860, .22), (.076, .490, .12), (.196, .372, .12), (.240, .265, .10), (.226, .172, .06), (.262, .082, .062), (.374, .086, .066), (.347, .215, .5), (.289, .526, 2.0), (.231, .803, 1.4), (.180, 1.075, .030)]
STRAIGHT = [(-1.746, 1.752, .072), (-1.690, 1.716, .05), (-1.612, 1.505, .30), (-1.404, 1.350, .05), (-1.428, 1.200, .30), (-1.434, 1.102, .047), (-1.338, 1.102, .047), (-1.322, 1.160, .06), (-1.235, 1.278, .11), (-1.020, 1.232, .8), (-.321, 1.043, 1.0), *LEG,
            (-.500, 1.284, 2.5), (-1.110, 1.490, .9), (-1.310, 1.566, .45), (-1.560, 1.806, .6), (-1.640, 1.906, .070), (-1.744, 1.906, .072)]
RADIAL = [(-1.922, 1.384, .088), (-1.640, 1.378, .5), (-1.060, 1.238, 1.0), (-.321, 1.043, 1.0), *LEG, (-.500, 1.284, 2.5), (-1.000, 1.420, 2.0), (-1.600, 1.560, .8), (-1.922, 1.566, .088)]
SLOT = {True: [(-1.300, 1.452, .035), (-1.215, 1.462, .05), (-.990, 1.360, .035), (-.985, 1.304, .025), (-1.040, 1.302, .05), (-1.290, 1.384, .035)], False: [(-1.500, 1.462, .035), (-1.150, 1.392, .035), (-1.150, 1.330, .030), (-1.500, 1.408, .030)]}
PIPES = {True: ((-1.490, 1.632), [(-1.490, 1.632), (-1.330, 1.500), (-1.080, 1.392), (-.500, 1.196), (-.160, 1.086), (.030, 1.030)], (-.55, 0, .85)),
         False: ((-1.500, 1.500), [(-1.500, 1.500), (-1.080, 1.392), (-.500, 1.196), (-.160, 1.086), (.030, 1.030)], (-1, 0, .25))}


def outline(P, n) -> np.ndarray:
    q = np.array(P)
    return rounded(q[:, :2], q[:, 2], n)


def eye(name, at, q, r, high, mat="body"):
    """The collar round a pin's hole on a plate that looks to ``q``."""
    e = .006 if K.close() else 0
    return X.turned(name, mat, [(0, -.002), (r, -.002), (r, high - e), *([(r - .29 * e, high - .29 * e), (r - e, high)] if e else []), (0, high)], pick(28, 8, 6)).moved(np.diag([1.0, q, 1.0 * q]), at)


def in_line(P, x):
    """The height and the slope of a line of points at a place."""
    P = np.asarray(P, float)
    i = int(np.clip(np.searchsorted(P[:, 0], x) - 1, 0, len(P) - 2))
    m = (P[i + 1, 1] - P[i, 1]) / (P[i + 1, 0] - P[i, 0])
    return P[i, 1] + m * (x - P[i, 0]), m


@drawn
def arm(v):
    """One arm, its middle at y = 0, its rear pin at 0: two cheeks with a plate all round between them, open in front where the tipping cylinder lies."""
    (k, low, straight), s = v.sizes, v.side
    rear, h = (REAR, H) if straight else (C, H1)
    M = lambda q: (np.asarray(q, float) - rear) * k                   # noqa: E731
    P = np.array(STRAIGHT if straight else RADIAL)
    P[:, 1] += np.clip((.52 - P[:, 1]) / (.52 - PZ), 0, 1) * (low - PZ)      # the bucket's pin stays at its height, whatever the size
    o = M(outline(P, pick(7, 2, 1)))
    t, e = T * k, .010 * k
    if not X.near():
        m = Model([X.slab("LIFT ARM", "body", o, SIDE, -t, t, 0)])
        m.far = [plate("LIFT ARM", "body", M([(rear[0] - .07, rear[1]), (-1.2, 1.29), (-.05, .90), (PIN - .08, low), (PIN + .06, low), (.19, 1.06), (-1.2, 1.53)]), SIDE, -t, t, 0)]
        return m
    slot = M(outline(SLOT[straight], pick(6, 2, 1)))
    a = X.slab("LIFT ARM", "body", o, SIDE, t - e, t, pick(.0035, 0, 0), seg=1, holes=[slot], both=False)
    out = [a, a.mirrored()]
    c = cross(o)
    ring = c.offset(-.010 * k, X.m3.JoinType.Round, 2.0, 24) - c.offset(-.019 * k, X.m3.JoinType.Round, 2.0, 24)
    h0 = cross(slot)
    ring = ring + (h0.offset(.009 * k, X.m3.JoinType.Round, 2.0, 24) - h0.offset(.001, X.m3.JoinType.Round, 2.0, 24))
    ring = ring - cross(M([(.150, 1.02), (.150, .30), (.225, .26), (.225, 0), (.6, 0), (.6, 1.02)]))                                       # the tipping cylinder comes out here
    if straight:                                                    # the bar's eye goes in here, and the lifting cylinder, that lies along the arm when it is up
        ring = ring - cross(M([(-1.70, 1.0), (-1.24, 1.0), (-1.24, 1.29), (-1.385, 1.345), (-1.40, 1.36), (-1.54, 1.475), (-1.66, 1.68), (-1.80, 1.6)]))
    else:
        ring = ring - cross(M([(-2.0, 1.30), (-1.80, 1.30), (-1.80, 1.62), (-2.0, 1.62)])) - cross(M([(-1.50, 1.0), (-.80, 1.0), (-.80, 1.19), (-.9, 1.225), (-1.42, 1.36), (-1.50, 1.36)]))
    for q in ring.simplify(pick(.0012, .005, .01)).decompose():
        out.append(K.sheet("LIFT ARM WEB", "body", q, SIDE, -t + e - .002, t - e + .002, 0))
    p = lambda a, b: (float(M((a, b))[0]), 0.0, float(M((a, b))[1]))  # noqa: E731
    eyes = [*([] if straight else [(rear, .060)]), ((PIN, low), .050), (h, .046), *([(D, .038)] if straight else [])]
    for (a, b), r in eyes:                                          # the eyes, their collars proud of the cheeks
        for q in BOTH:
            x, _y, zz = p(a, b)
            out.append(eye("ARM EYE", (x, q * t, zz), q, r * k, .008 * k))
    out += X.pin("ARM PIN", p(*rear), t + (.024 if straight else .034) * k, .029 * k, s, 70, side=(s,)) + X.pin("BUCKET PIN", p(PIN, low), t + .018 * k, .026 * k, s, 150, side=(s,))
    out += X.pin("CYLINDER PIN", p(*KNEE), t + .012 * k, .020 * k, 0, 60, side=(s,)) + (X.pin("CYLINDER PIN", p(*h), t + .014 * k, .022 * k, 0, -90, side=(s,)) if K.close() else [])
    if straight and K.close():
        out += X.pin("LINK PIN", p(*D), t + .013 * k, .020 * k, 0, 120, side=(s,))
    # pipes along the inner side in their clamps, up to the couplings on the left arm's knee and the tipping cylinder
    y = -s * (t + .012 * k)
    line = PIPES[straight][1]
    for i in range(pick(2, 1, 0)):
        d = -.024 * i
        out += X.pipe([(*M(q)[:1], y, float(M(q)[1]) + d * k) for q in line], .0080 * k, .10 * k)
    for a in (-1.02, -.62, -.24):
        b, m = in_line(line, a)
        x, _y, zz = p(a, b - .012)
        out += X.clamp((x, -s * t, zz), (0, -s, 0), (1, 0, m), 2, .024 * k, .008 * k)
    if s > 0:                                                         # the couplings for a tool with its own motor
        x, _y, zz = p(-.060, 1.186)
        out.append(X.slab("COUPLING BLOCK", "blackpaint", rounded([(x - .055 * k, zz - .040 * k), (x + .055 * k, zz - .040 * k), (x + .055 * k, zz + .040 * k), (x - .055 * k, zz + .040 * k)], .010, 3), SIDE, -t * .95, t * .95, pick(.004, 0, 0), seg=1))
        for i, m in enumerate(("zinc", "zinc", "brass") if K.close() else ()):
            yy = (i - 1) * .029 * k
            c_ = [(0, 0), (.0125 * k, 0), (.0125 * k, .030 * k), (.0100 * k, .034 * k), (.0100 * k, .052 * k), (0, .052 * k)]
            out.append(X.revolve("COUPLING", m, [(a, b) for a, b in c_[::-1]], pick(16, 5, 5), "z").moved(X.laying((1, 0, .35)), (x + .050 * k, yy, zz + .012 * k)))
            out += few(X.revolve("COUPLING CAP", "gasred" if i < 2 else "plastic", [(0, .012 * k), (.0125 * k, .012 * k), (.0130 * k, 0), (0, 0)], 14, "z").moved(X.laying((1, 0, .35)), (x + .050 * k + .049 * k, yy, zz + .030 * k)))
    # tipping cylinder's hoses over the knee
    for i in BOTH:
        q = [(.030, 1.018 - .013 * i), (.070, 1.018 - .013 * i), (.088 - .010 * i, .965 - .012 * i), (.092 - .010 * i, .935 - .014 * i)]
        L = K.through([(float(M(a)[0]), y * (1 if j < 3 else .55), float(M(a)[1])) for j, a in enumerate(q)], pick(.012, .05, 1) * k)
        out += few(tube("HOSE", "hose", L, .0080 * k, 6), eye("HOSE GROMMET", (float(M(q[3])[0]) - .004, -s * t, float(M(q[3])[1]) + .008), -s, .015 * k, .006 * k, "rubber")) if i > 0 else few(tube("HOSE", "hose", L, .0080 * k, 6))
    # a bow in front of the knee that keeps the hoses to the tool clear of the wheel
    q = [(.182, 1.040), (.262, 1.036), (.297, 1.000), (.297, .872), (.270, .838), (.220, .838)]
    out += few(tube("HOSE GUARD", "blackpaint", K.through([(float(M(a)[0]), s * (t - e * .5), float(M(a)[1])) for a in q], .034 * k), .0095 * k, 8))
    if v.klass:                                                        # what it is called, large on its outer side
        xw, zw = -.610, 1.166 if straight else 1.160
        x, _y, zz = p(xw, zw)
        q = X.bold(v.klass, .105 * k)
        if q:
            w = K.against((x, s * (t + .0008), zz), (0, s, 0))
            lean = math.atan(.302) * s
            R = np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1.0]])
            mid = min(a.V[:, 0].min() for a in q) + max(a.V[:, 0].max() for a in q)
            out += [a.moved(t=(-mid / 2, 0, 0)).moved(R).moved(*w) for a in q]
    return Model(X.flat(out))


@drawn
def across(v):
    """The tube between the arms' legs with a step on it, seen from the bucket's pin."""
    (k, low), w = v.sizes, v.wide / 2
    x, z = (.262 - PIN) * k, (.430 - low) * k
    r = .040 * k
    out = [X.turned("CROSS TUBE", "body", [(0, -w - .002), (r, -w - .002), (r, w + .002), (0, w + .002)], pick(34, 14, 6)).moved(t=(x, 0, z))]
    if X.near():
        out += few([X.turned("CROSS TUBE", "body", [(r * .9, 0), (r + .020 * k, 0), (r + .003, .020 * k), (r * .9, .020 * k)], 34).moved(np.diag([1.0, -q, -q * 1.0]), (x, q * w, z)) for q in BOTH])
        zt = z + r + .004
        n, a = pick(5, 3, 1), .30 * w
        out.append(X.slab("STEP", "blackpaint", rounded([(x - .050 * k, zt - .030 * k), (x + .045 * k, zt - .030 * k), (x + .045 * k, zt + .008), (x - .050 * k, zt + .008)], .006, 2), SIDE, -2.0 * a, 2.0 * a, pick(.002, 0, 0), seg=1))
        for i in range(n if K.close() else 0):
            for y in np.linspace(-1.85, 1.85, 15) * a:
                out.append(X.slab("STEP TREAD", "greypaint", K.circle(0, 0, .008, 6), TOP_, 0, .004, 0).moved(t=(x - .034 * k + .017 * k * i, y + (.02 if i % 2 else 0), zt + .008)))
    return Model(X.flat(out))


TOP_ = np.eye(3)


REAR_LINK = [(-1.970, 1.144, .055), (-1.858, 1.144, .055), (-1.850, 1.300, .3), (-1.812, 1.480, .3), (-1.742, 1.640, .4), (-1.598, 1.770, .062), (-1.600, 1.897, .064), (-1.730, 1.893, .15), (-1.868, 1.848, .07), (-1.936, 1.370, .5)]


@drawn
def link(v):
    """The short links behind: a plate on each side of the arm from their foot at 0 up to the arm's pin."""
    k = v.sizes[0]
    o = (outline(REAR_LINK, pick(9, 4, 1)) - A) * k
    C_ = (np.array(REAR) - A) * k
    out = []
    for q in BOTH:
        out.append(X.slab("REAR LINK", "body", o, SIDE, *sorted((q * .050 * k, q * .062 * k)), pick(.0035, 0, 0), seg=pick(2, 1, 1)))
        if X.near():
            out.append(eye("REAR LINK", (C_[0], q * .062 * k, C_[1]), q, .050 * k, .006 * k))
    if X.near():                                                      # what holds the two together, behind
        c = cross(o)
        ring = (c.offset(-.010 * k, X.m3.JoinType.Round, 2.0, 24) - c.offset(-.020 * k, X.m3.JoinType.Round, 2.0, 24)) ^ cross([(-.2 * k, .09 * k), (.02 * k, .09 * k), (.050 * k, .56 * k), (-.2 * k, .56 * k)])
        out += [K.sheet("REAR LINK WEB", "body", q, SIDE, -.052 * k, .052 * k, 0) for q in ring.simplify(.001).decompose()]
    return Model(X.flat(out))


@drawn
def control(v):
    """The long bar under the arm, from the frame in front to the arm's rear end: an eye at both ends."""
    (k,), L = v.sizes, v.long
    r = .036 * k
    o = rounded([(-r, -r), (r, -r), (3.2 * r, -.80 * r), (L - 3.2 * r, -.80 * r), (L - r, -r), (L + r, -r), (L + r, r), (L - r, r), (L - 3.2 * r, .80 * r), (3.2 * r, .80 * r), (r, r), (-r, r)],
                [.98 * r, .6 * r, 1.4 * r, 1.4 * r, .6 * r, .98 * r, .98 * r, .6 * r, 1.4 * r, 1.4 * r, .6 * r, .98 * r], pick(8, 3, 1))
    out = [X.slab("CONTROL LINK", "body", o, SIDE, -.021 * k, .021 * k, pick(.006, 0, 0), seg=pick(3, 1, 1))]
    if X.near():
        out += [X.turned("CONTROL LINK EYE", "body", [(0, -.031 * k), (r * .84, -.031 * k), (r * .84, .031 * k), (0, .031 * k)], pick(28, 10, 6)).moved(t=(x, 0, 0)) for x in (0, L)]
    return Model(X.flat(out))


@drawn
def holder(v):
    """What the tool hangs on, from the bucket's pin at 0: a pair of ears at each arm with the lever for its cylinder, a frame between them, two handles that
    push the wedges down into the tool's lower edge."""
    (k,), w, xe = v.sizes, v.wide / 2, v.long
    r, n = .052 * k, pick(8, 3, 1)
    a = math.radians(LEVER[1])
    lx, lz = LEVER[0] * k * math.cos(a), LEVER[0] * k * math.sin(a)
    out = []
    z0, z1 = -.115 * k, lz + .045 * k
    ear = rounded([(-r, -r), (r, -r * 1.05), (xe, z0), (xe, lz + .035 * k), (lx + .040 * k, lz + .040 * k), (lx - .040 * k, lz + .040 * k)], [.98 * r, .012, .01, .01, .036 * k, .038 * k], n)
    for q in BOTH:
        for e in BOTH:
            y = q * w + e * .034 * k
            out.append(X.slab("PLATE EAR", "blackpaint", ear, SIDE, y - .007 * k, y + .007 * k, pick(.002, 0, 0), seg=1))
        if X.near():
            out += X.pin("CYLINDER PIN", (lx, q * w, lz), .046 * k, .022 * k, 0, 90, side=(q,))
            out.append(X.turned("PLATE EYE", "blackpaint", [(.029 * k, -.045 * k), (.046 * k, -.045 * k), (.046 * k, .045 * k), (.029 * k, .045 * k)], pick(26, 10, 6)).moved(t=(0, q * w, 0)))
    # the frame: a sheet with a turned upper edge the tool's lip hangs on, two windows to look through
    W, hm = w + .085 * k, max(v.high, z1 + .02)
    o = [(-W, z0), (W, z0), (W, z1), (v.bend + .06, z1), (v.bend, hm), (-v.bend, hm), (-v.bend - .06, z1), (-W, z1)]
    m = min(w - .10 * k, W - .16)
    hole = [rounded([(c0, z0 + .10 * k), (c1, z0 + .10 * k), (c1, z1 - .06 * k), (c0, z1 - .06 * k)], .025 * k, pick(5, 2, 1)) for c0, c1 in ((-m, -.05 * k), (.05 * k, m))] if X.near() else ()
    out.append(X.slab("TOOL PLATE", "blackpaint", rounded(o, [.02, .02, .02, .03, .02, .02, .03, .02], pick(4, 1, 1)), X.FRONT, xe - .014 * k, xe, pick(.003, 0, 0), seg=1, holes=hole))
    out.append(X.slab("TOOL PLATE", "blackpaint", [(xe - .055 * k, z0), (xe - .004, z0), (xe - .004, z0 + .012 * k), (xe - .055 * k, z0 + .012 * k)], SIDE, -W + .01, W - .01, 0))
    if X.near():
        for q in BOTH:                                                # the wedge, its rod in two guides, its lever
            y = q * (w - .115 * k)
            x = xe - .034 * k
            out += [tube("WEDGE", "worn", [(x, y, z0 - .010 * k), (x, y, z0 + .17 * k)], .0125 * k, pick(14, 6, 4)), rbox("WEDGE GUIDE", "blackpaint", (.045 * k, .048 * k, .030 * k), (x, y, z0 + .055 * k), 0, 0)]
            h = K.through([(x - .006 * k, y, z0 + .16 * k), (x - .026 * k, y + q * .012 * k, z0 + .24 * k), (x - .030 * k, y - q * .030 * k, z0 + .36 * k)], pick(.012, .05, 1))
            out += [tube("LEVER", "gasred", h, .0095 * k, pick(12, 6, 4)), X.boss("LEVER EYE", (x, y, z0 + .165 * k), .016 * k, .024 * k, mat="blackpaint")]
    return Model(X.flat(out))


SHELF = .775                                                          # the upper side of the ledge over the wheels
HEAD = [(-2.036, 1.200, .02), (-1.660, 1.200, .02), (-1.716, 1.420, .15), (-1.745, 1.568, .085), (-1.905, 1.568, .085), (-2.036, 1.330, .10)]        # what holds the arms that turn round one pin


@drawn
def feet(v):
    """What the arms' pins stand on, seen from the body: the eyes in the side plates, a head on them for arms round one pin, a bracket on the ledge for the bars."""
    (k, straight, _up), y, hb, yo = v.sizes, v.wide / 2, v.thick, v.long
    top = A if straight else C
    if not X.near():
        return [rbox("PIN EYE", "body", (.08 * k, 2 * y, .08 * k), (top[0] * k, 0, top[1] * k), 0, 0)]
    out = []
    for s in BOTH:
        sides = ((s * yo, s), (s * hb, -s))                          # the outer plate's outside and the hood's side
        if not straight:
            h = outline(HEAD, pick(8, 3, 1)) * k
            out += [X.slab("ARM HEAD", "body", h, SIDE, *sorted((s * (yo - .013 * k), s * (yo + .003))), pick(.0035, 0, 0), seg=1), X.slab("ARM HEAD", "body", h, SIDE, *sorted((s * (hb - .003), s * (hb + .012 * k))), pick(.0035, 0, 0), seg=1)]
        for (a, b), r in ((top, .050 if straight else .062), (G if straight else G1, .040)):
            x, z = a * k, b * k
            out.append(eye("SIDE EYE", (x, sides[0][0], z), s, r * k, .009 * k))
            for q in BOTH:                                          # collars up to what turns between the plates
                y0, y1 = (y + .064 * k, yo - .011 * k) if q > 0 else (hb - .002, y - .064 * k)
                out.append(X.turned("COLLAR", "body", [(0, y0), (r * .72 * k, y0), (r * .72 * k, y1), (0, y1)], pick(24, 9, 5)).moved(np.diag([1.0, s, s * 1.0]), (x, 0, z)))
            out += X.pin("SIDE PIN", (x, s * (y + .010 * k), z), .095 * k, (.026 if r > .045 else .022) * k, s, 120, side=(s,))
        if straight:
            xb, zb = np.array(B) * k
            z0 = SHELF * k - .004
            o = rounded([(xb - .205 * k, z0), (xb + .120 * k, z0), (xb + .044 * k, zb + .042 * k), (xb - .046 * k, zb + .042 * k)], [.01, .01, .042 * k, .042 * k], pick(7, 3, 1))
            for q in BOTH:
                out.append(X.slab("BAR FOOT", "body", o, SIDE, *sorted((s * y + q * .033 * k, s * y + q * .045 * k)), pick(.003, 0, 0), seg=1))
            out += X.pin("LINK PIN", (xb, s * y, zb), .055 * k, .021 * k, 0, 90, side=(s,))
    return Model(X.flat(out))


STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": 1.0, "tip": (-40.0,)}}
FIELDS = (Number("height", "Bucket's pin up to", 2.0, 4.0, .05),)
MODULES = (
    *(Arm(i, label, None, weight=w, asks=("arm", "arm_wide", "face", "lifts", "top", "n", "klass", "run", "deck"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",), stands=STANDS, fields=FIELDS)
      for i, label, w in (("skid_vertical", "Arms that go straight up", 5), ("skid_radial", "Arms round one pin", 3))),
    Shape("skid_arm", "Lifting arm", arm, asks=("sizes", "side", "klass")), Shape("skid_cross", "Tube between the arms", across, asks=("sizes", "wide")), Shape("skid_link", "Rear link", link, asks=("sizes",)),
    Shape("skid_feet", "Feet of the arms", feet, asks=("sizes", "wide", "thick", "long")), Shape("skid_bar", "Control link", control, asks=("sizes", "long")), Shape("skid_plate", "Tool holder", holder, asks=("sizes", "wide", "long", "bend", "high")))
