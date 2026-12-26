"""The two arms of a skid steer loader (task 0891f): pinned at the very back, beside the driver, down in front of the wheels to the plate that holds the tool.

``geo`` = where everything on such a machine is, worked out from the plan: the body, the towers and the arms ask it. Its numbers are those of a machine of
3.8 t whose bucket's pin goes up to 3.15 m; ``k`` = this one's size against that. Two ways up: round one pin, or on a short link behind and a bar in front
of it, so that the bucket's pin goes nearly straight up and still stands well before the wheels at the top.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..kit import Model
from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, pick, rounded, tube
from ._kit import SIDE, back_of, hooks_at, Arm, Move, Node, Number, Put, Ram, Rig, Shape, angle_xz, hose, linked, math, np, plate, rbox

PZ = .155                                                             # the pin's height with the bucket flat on the ground
C, REAR = (-1.62, 1.48), (-1.66, 1.52)                               # the arms' pin: round one pin; on the link
A, B, D = (-1.62, .74), (-.555, .985), (-1.29, 1.20)                 # the link's foot, the bar's foot, the bar's pin on the arm
G, H = (-1.70, .76), (-.50, 1.10)                                    # the lifting cylinder's two pins
KNEE, LEVER = (.405, 1.105), (.24, 54.0)                             # the tipping cylinder's pin on the arm; on the plate: how far from the bucket's pin, at what angle
PIN = .62
SPAN = PIN - C[0]                                                     # from the arms' pin forward to the bucket's, 1 = metres on a 3.8 t


def ahead(v, k) -> float:
    """From the bucket's pin to the tool's x = 0."""
    return .14 * k + .070 + back_of(v)


def geo(v) -> SimpleNamespace:
    x, _y, z = v.arm
    k, y = z / C[1], v.arm_wide / 2
    S = lambda p: (x + (p[0] - C[0]) * k, p[1] * k)                   # noqa: E731    a place of the drawing on this machine
    return SimpleNamespace(k=k, S=S, y=y, t=.060 * k, hb=y - .122 * k, tower=(.090 * k, .104 * k), pin=(x + SPAN * k, PZ))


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
    P = lambda q, yy=0.0: (S(q)[0], yy, S(q)[1])                      # noqa: E731
    pin, out = (g.pin[0], 0.0, PZ), ahead(v, k)
    rear = REAR if straight else C
    nodes, puts = [], []
    if straight:
        a, b, long = P(A), P(B), math.dist(S(B), S(D))
        nodes += [Node("link", "Rear links", base, a, "y", lambda p, at: f(p["raise"])[0]), Node("arms", "Lifting arms", "link", P(REAR), "y", lambda p, at: p["raise"] - f(p["raise"])[0]),
                  Node("control", "Control links", base, b, "y", lambda p, at: angle_xz(at("arms", P(D)) - np.array(b)))]
        for s in BOTH:
            puts += [Put("skid_link", {"sizes": (round(k, 4), round((REAR[0] - A[0]) * k, 4), round((REAR[1] - A[1]) * k, 4))}, "link", (a[0], s * y, a[2]), "arm", (1, s)),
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
    rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, at(P(G), s)), ("arms", at(P(H), s)), .040 * k) for s, t in ((1, "left"), (-1, "right"))]
    rams += [Ram(f"tip_{t}", f"Tipping cylinder, {t}", ("arms", at(P(KNEE), s)), ("bucket", at(lever, s)), .033 * k) for s, t in ((1, "left"), (-1, "right"))]
    # two hoses from the engine's side over the rear pins to the pipes along each arm
    lines = [hose(f"arm_hose_{t}_{i + 1}", f"Hose to the arms, {t}", base, (base, P((-1.47 - .05 * i, 1.215), s * (g.hb - (.075 + .03 * i) * k))), (0, 0, 1), ("arms", P((-1.16, 1.33 + .016 - .032 * i), s * (y - g.t - .014 * k))), (-1, 0, .25), .0105 * k, 1.06)
             for s, t in ((1, "left"), (-1, "right")) for i in range(2)]
    puts.append(Put("skid_feet", {"sizes": (round(k, 4), straight, round(v.deck, 4)), "wide": round(2 * y, 4), "thick": round(g.hb, 4)}, base, (v.arm[0] - C[0] * k, 0.0, 0.0), "arm"))
    top = angle_for(v, v.height)
    moves = [Move("raise", "Arms up", 0.0, round(top, 1), "°", .5, round(angle_for(v, .26 * k), 1)), MOVES[1]]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (pin[0] + out, 0.0, 0.0)), [("arms", pin), ("arms", P((KNEE[0], 1.22)))])


MOVES = (Move("raise", "Arms up", 0.0, 74.0, "°", .5, 2.5), Move("tip", "Bucket tipped back", -45.0, 30.0, "°", 1.0, 25.0))


# --------------------------------------------------------------------------------------------- the shapes
def outline(rear, low, n) -> np.ndarray:
    """An arm from the side, in the drawing's own coordinates: round its two pins, the knee in front."""
    c, z = rear, low
    P = [(c[0] - .095, c[1] - .095), (c[0] + .16, c[1] - .105), (-.62, 1.105), (.10, .985), (.365, .885), (.490, .52), (PIN - .078, z - .078), (PIN + .078, z - .078), (PIN + .070, z + .20), (.560, .84), (.515, 1.20), (.29, 1.215), (-.62, 1.325), (c[0] + .20, c[1] + .090), (c[0] - .095, c[1] + .095)]
    return rounded(P, [.092, .5, 1.6, .9, .16, .7, .076, .076, .8, .6, .115, .5, 1.8, .6, .092], n)


def eye(name, at, q, r, high, mat="body"):
    """The collar round a pin's hole on a plate that looks to ``q``."""
    e = .006 if K.close() else 0
    return X.turned(name, mat, [(0, -.002), (r, -.002), (r, high - e), *([(r - .29 * e, high - .29 * e), (r - e, high)] if e else []), (0, high)], pick(34, 12, 6)).moved(np.diag([1.0, q, 1.0 * q]), at)


@drawn
def arm(v):
    """One arm, its middle at y = 0, its rear pin at 0: two cheeks with a plate all round between them, open in front where the tipping cylinder lies."""
    (k, low, straight), s = v.sizes, v.side
    rear = REAR if straight else C
    M = lambda q: (np.asarray(q, float) - rear) * k                   # noqa: E731
    o = M(outline(rear, low, pick(9, 4, 1)))
    t, e = .060 * k, .011 * k
    if not X.near():
        m = Model([X.slab("LIFT ARM", "body", o, SIDE, -t, t, 0)])
        m.far = [plate("LIFT ARM", "body", M([(rear[0] - .09, rear[1]), (-.62, 1.105), (.30, .90), (PIN - .08, low), (PIN + .08, low), (.51, 1.20), (-.62, 1.32)]), SIDE, -t, t, 0)]
        return m
    out = [X.slab("LIFT ARM", "body", o, SIDE, *sorted((q * t, q * (t - e))), pick(.0035, 0, 0), seg=1) for q in BOTH]
    c = cross(o)
    ring = c.offset(-.012 * k, X.m3.JoinType.Round, 2.0, 24) - c.offset(-.022 * k, X.m3.JoinType.Round, 2.0, 24)
    ring = ring - cross(M([(.43, 1.12), (.47, .42), (.575, .30), (.55, 0), (.90, -.1), (.90, 1.12)])) - cross(M([(rear[0] - .3, 0), (rear[0] + .02, 0), (rear[0] + .02, 2), (rear[0] - .3, 2)]))
    if not straight:                                                  # room for the lifting cylinder, that lies along the arm when it is up
        ring = ring - cross(M([(-1.15, .9), (-.42, .9), (-.42, 1.18), (-.62, 1.215), (-1.15, 1.31)]))
    for q in ring.simplify(pick(.0012, .005, .01)).decompose():
        out.append(K.sheet("LIFT ARM WEB", "body", q, SIDE, -t + e - .002, t - e + .002, 0))
    z, p = low, lambda a, b: (float(M((a, b))[0]), 0.0, float(M((a, b))[1]))
    for (a, b), r in (((rear[0], rear[1]), .066), ((PIN, z), .058)):  # the eyes, their collars proud of the cheeks
        for q in BOTH:
            x, _y, zz = p(a, b)
            out.append(eye("ARM EYE", (x, q * t, zz), q, r * k, .010 * k))
    out += X.pin("ARM PIN", p(*rear), t + (.018 if straight else .038) * k, .032 * k, s, 70, side=(s,)) + X.pin("BUCKET PIN", p(PIN, z), t + .022 * k, .029 * k, s, 150, side=(s,))
    out += X.pin("CYLINDER PIN", p(*KNEE), t + .014 * k, .022 * k, 0, 60, side=(s,))
    # the lifting cylinder's pin hangs under the arm between two ears
    x, _y, zz = p(*H)
    ear = rounded(M([(H[0] - .115, 1.20), (H[0] - .048, H[1] - .046), (H[0] + .048, H[1] - .046), (H[0] + .115, 1.18)]), [.01, .046 * k, .046 * k, .01], pick(10, 3, 1))
    for q in BOTH:
        out.append(X.slab("CYLINDER EAR", "body", ear, SIDE, *sorted((q * (t - e - .011 * k), q * (t - e + .001))), 0))
    out += X.pin("CYLINDER PIN", (x, 0, zz), t + .012 * k, .024 * k, 0, -90, side=(s,))
    if straight:                                                    # the bar's eye on the inner side
        x, _y, zz = p(*D)
        out.append(X.slab("LINK EAR", "body", rounded(M([(D[0] - .12, 1.30), (D[0] - .055, D[1] - .055), (D[0] + .055, D[1] - .055), (D[0] + .13, 1.28)]), [.02, .052 * k, .052 * k, .02], pick(11, 4, 1)), SIDE, *sorted((-s * (t - e), -s * (t + .006 * k))), pick(.003, 0, 0), seg=1))
        out += X.pin("LINK PIN", (x, -s * .078 * k, zz), .030 * k, .024 * k, -s, 90, side=(-s,))
    # pipes along the inner side in their clamps, up to the couplings on the left arm's knee and the tipping cylinder
    y = -s * (t + .014 * k)
    line = [(-1.16, 1.33), (-.62, 1.235), (.12, 1.125), (.27, 1.115)]
    for i in range(pick(3, 2, 0)):
        d = .032 * i - .032
        out += X.pipe([(*M(q)[:1], y, float(M(q)[1]) + d * k) for q in line], .0085 * k, .10 * k)
    for a, b in ((-1.02, 1.305), (-.40, 1.202), (.02, 1.138)):
        x, _y, zz = p(a, b)
        out += X.clamp((x, -s * t, zz), (0, -s, 0), (1, 0, -.15), 3, .032 * k, .009 * k)
    if s > 0:                                                         # the couplings for a tool with its own motor
        x, _y, zz = p(.20, 1.245)
        out.append(X.slab("COUPLING BLOCK", "blackpaint", rounded([(x - .055 * k, zz - .030 * k), (x + .055 * k, zz - .030 * k), (x + .055 * k, zz + .045 * k), (x - .055 * k, zz + .045 * k)], .010, 3), SIDE, -t * .95, t * .95, pick(.004, 0, 0), seg=1))
        for i, m in enumerate(("zinc", "zinc", "brass")):
            yy = (i - 1) * .036 * k
            c_ = [(0, 0), (.0145 * k, 0), (.0145 * k, .030 * k), (.0115 * k, .034 * k), (.0115 * k, .052 * k), (0, .052 * k)]
            out.append(X.revolve("COUPLING", m, [(a, b) for a, b in c_[::-1]], pick(16, 5, 5), "z").moved(X.laying((1, 0, .35)), (x + .050 * k, yy, zz + .012 * k)))
            out += few(X.revolve("COUPLING CAP", "gasred" if i < 2 else "plastic", [(0, .012 * k), (.0145 * k, .012 * k), (.0150 * k, 0), (0, 0)], 14, "z").moved(X.laying((1, 0, .35)), (x + .050 * k + .049 * k, yy, zz + .030 * k)))
    # tipping cylinder's hoses over the knee
    for i in BOTH:
        q = [(.27, 1.115 - .016 * i), (.33, 1.125 - .016 * i), (.372 - .012 * i, 1.045 - .02 * i), (.390 - .012 * i, 1.015 - .02 * i)]
        L = K.through([(float(M(a)[0]), y * (1 if j < 3 else .55), float(M(a)[1])) for j, a in enumerate(q)], pick(.012, .05, 1) * k)
        out += few(tube("HOSE", "hose", L, .0085 * k, 7), eye("HOSE GROMMET", (float(M(q[3])[0]) - .004, -s * t, float(M(q[3])[1]) + .008), -s, .017 * k, .007 * k, "rubber"))
    if v.klass:                                                        # what it is called, large on its outer side
        x, _y, zz = p(-.66, 1.222)
        q = X.bold(v.klass, .098 * k)
        if q:
            w = K.against((x, s * (t + .0008), zz), (0, s, 0))
            lean = math.radians(9.6 * s)
            R = np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1.0]])
            out += [a.moved(t=(-(a.V[:, 0].max() + a.V[:, 0].min()) / 2, 0, 0)).moved(R).moved(*w) for a in q]
    return Model(X.flat(out))


@drawn
def across(v):
    """The tube between the arms low in front, a plate to step on over it, seen from the bucket's pin."""
    (k, low), w = v.sizes, v.wide / 2
    x, z = -.078 * k, (.40 - low) * k
    r = .046 * k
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


@drawn
def link(v):
    """The short links behind: a plate on each side of the arm from their foot at 0 to the arm's pin at ``to``."""
    k, x, z = v.sizes
    r, n = .058 * k, pick(9, 4, 1)
    L = math.hypot(x, z)
    o = rounded([(-r, -r), (r, -r), (r * .72, L * .5), (r, L + r), (-r, L + r), (-r * .72, L * .5)], [r * .98, r * .98, .8 * k, r * .98, r * .98, .8 * k], n)
    a = math.atan2(z, x) - math.pi / 2
    o = o @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])
    out = []
    for q in BOTH:
        out.append(X.slab("REAR LINK", "body", o, SIDE, *sorted((q * .066 * k, q * .080 * k)), pick(.004, 0, 0), seg=pick(2, 1, 1)))
        out += X.pin("LINK PIN", (0, q * .086 * k, 0), .026 * k, .027 * k, 0, 90, side=(q,)) if X.near() else []
    out.append(rbox("REAR LINK WEB", "body", (.026 * k, .134 * k, .12 * k), (x * .74 - r * .60, 0, z * .74), 0, 0)) if X.near() else None
    return Model(X.flat(out))


@drawn
def control(v):
    """The bar from the frame to the arm: flat, an eye at both ends, on the arm's inner side."""
    (k,), L = v.sizes, v.long
    r = .050 * k
    o = rounded([(-r, -r), (r, -r), (2.6 * r, -.62 * r), (L - 2.6 * r, -.62 * r), (L - r, -r), (L + r, -r), (L + r, r), (L - r, r), (L - 2.6 * r, .62 * r), (2.6 * r, .62 * r), (r, r), (-r, r)],
                [.98 * r, .6 * r, 1.4 * r, 1.4 * r, .6 * r, .98 * r, .98 * r, .6 * r, 1.4 * r, 1.4 * r, .6 * r, .98 * r], pick(8, 3, 1))
    out = [X.slab("CONTROL LINK", "body", o, SIDE, -.098 * k, -.076 * k, pick(.005, 0, 0), seg=pick(2, 1, 1))]
    return Model(X.flat(out + (X.pin("LINK PIN", (0, -.095 * k, 0), .030 * k, .024 * k, 1, 90, side=(1,)) if X.near() else [])))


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
    ear = rounded([(-r, -r), (r, -r * 1.05), (xe, z0), (xe, lz + .035 * k), (lx + .040 * k, lz + .040 * k), (lx - .040 * k, lz + .040 * k)], [.98 * r, .03, .01, .01, .036 * k, .038 * k], n)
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


@drawn
def feet(v):
    """What the arms' pins stand on, seen from the body: the eyes in the towers, and for the bars a bracket on the body's side. Its places are the drawing's times ``k``."""
    (k, straight, up), y, hb = v.sizes, v.wide / 2, v.thick
    if not X.near():
        return [rbox("PIN EYE", "body", (.06 * k, 2 * y, .06 * k), ((A if straight else C)[0] * k, 0, (A if straight else C)[1] * k), 0, 0)]
    out = []
    x, z = (np.array(A if straight else C)) * k
    r = (.046 if straight else .056) * k
    for s in BOTH:
        for q in BOTH:
            out.append(eye("TOWER EYE", (x, s * y + q * .104 * k, z), q, r, .011 * k))
        out += X.pin("TOWER PIN", (x, s * y, z), .121 * k, .028 * k, s, 120, side=(s,)) if not straight else [X.pin("TOWER PIN", (x, s * y + q * .101 * k, z), .019 * k, .027 * k, 0, 120, side=(q,)) for q in BOTH]
        if straight:
            xb, zb = np.array(B) * k
            yb = y - .100 * k
            o = rounded([(xb - .15 * k, up - .10), (xb + .17 * k, up - .10), (xb + .052 * k, zb + .052 * k), (xb - .052 * k, zb + .052 * k)], [.01, .01, .05 * k, .05 * k], pick(7, 3, 1))
            out.append(X.slab("LINK FOOT", "body", o, SIDE, *sorted((s * (yb - .016 * k), s * (yb - .001))), pick(.003, 0, 0), seg=1))
            out += X.pin("LINK PIN", (xb, s * (yb - .006 * k), zb), .022 * k, .024 * k, 0, 90, side=(-s,))
    return Model(X.flat(out))


STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": 1.0, "tip": (-40.0,)}}
FIELDS = (Number("height", "Bucket's pin up to", 2.0, 4.0, .05),)
MODULES = (
    *(Arm(i, label, None, weight=w, asks=("arm", "arm_wide", "face", "lifts", "top", "n", "klass", "run", "deck"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",), stands=STANDS, fields=FIELDS)
      for i, label, w in (("skid_vertical", "Arms that go straight up", 5), ("skid_radial", "Arms round one pin", 3))),
    Shape("skid_arm", "Lifting arm", arm, asks=("sizes", "side", "klass")), Shape("skid_cross", "Tube between the arms", across, asks=("sizes", "wide")), Shape("skid_link", "Rear link", link, asks=("sizes",)),
    Shape("skid_feet", "Feet of the arms", feet, asks=("sizes", "wide", "thick")), Shape("skid_bar", "Control link", control, asks=("sizes", "long")), Shape("skid_plate", "Tool holder", holder, asks=("sizes", "wide", "long", "bend", "high")))
