"""The one arm of a loader one gets into from the side (task 0891f, round 2): pinned behind the cab on the right, down along it, and in front to a second, short leg
on the left, so that the tool hangs on two pins as on the others.

Its numbers are read from the side and top view of a track loader of 3.9 t (``tasks/0891/REF-skid-steer.md``), metres: x from the front of its track, z from the
ground; ``k`` = this one's size against that. ``geo`` = where everything is; the body and the cab ask it."""
from __future__ import annotations

from types import SimpleNamespace

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, pick, rounded, tube
from ..kit import Model
from ._kit import SIDE, Arm, Move, Node, Number, Put, Ram, Rig, Shape, back_of, hooks_at, hose, math, np, plate, rbox
from .skid_arms import AHEAD, LEVER, eye, outline

HIGH = 3.02                                                           # how high the drawn one's bucket pin goes
PZ, PIN = .155, .062                                                  # the pin with the bucket flat on the ground
R = (-2.260, 1.590)                                                   # the arm's pin
KNEE = (-.168, .872)                                                  # the tipping cylinders' pins on the arm
G, H = (-2.120, .630), (-1.170, 1.100)                                # the lifting cylinder's two pins
Y = .350                                                              # the arm's middle to the right of the machine's
T, TL = .080, .046                                                    # half as thick as the arm, as its left leg
MOVES = (Move("raise", "Arm up", 0.0, 64.0, "°", .5, 2.5), Move("tip", "Bucket tipped back", -45.0, 30.0, "°", 1.0, 25.0))


def geo(v) -> SimpleNamespace:
    x, _y, z = v.arm
    k = z / R[1]
    S = lambda p: (x + (p[0] - R[0]) * k, p[1] * k)                   # noqa: E731    a place of the drawing on this machine
    return SimpleNamespace(k=k, S=S, M=lambda P: np.stack([np.asarray(S(q)) for q in np.asarray(P, float)[:, :2]]), y=v.arm_wide / 2, pin=(x + (PIN - R[0]) * k, PZ))


def high_at(v, a) -> float:
    g = geo(v)
    dx, dz = g.pin[0] - v.arm[0], PZ - v.arm[2]
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return v.arm[2] + s * dx + c * dz


def angle_for(v, z, most=64.0) -> float:
    lo, hi = 0.0, most
    for _k in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if high_at(v, m) < z else (lo, m)
    return lo


def work(v):
    up = dict(v.n)["up"]
    low, most = math.ceil((v.top + .15) * 20) / 20, math.floor(high_at(v, 63.8) * 20) / 20
    if v.height is None:
        return {"height": round(min(up, most), 2)}, []
    bad = [] if low - .005 <= v.height <= most + .005 else [(f"This arm lifts the bucket's pin to between {low:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
    return {"height": min(most, max(low, v.height))}, bad


def rig(v, base) -> Rig:
    g = geo(v)
    k, y, S = g.k, g.y, g.S
    P = lambda q, yy=0.0: (S(q)[0], yy, S(q)[1])                      # noqa: E731
    pin, out = (g.pin[0], 0.0, PZ), AHEAD * k + back_of(v)
    nodes = [Node("arms", "Lifting arm", base, P(R), "y", lambda p, at: p["raise"]), Node("bucket", "Tool", "arms", pin, "y", lambda p, at: p["tip"] - p["raise"])]
    a = math.radians(LEVER[1])
    lever = (pin[0] + LEVER[0] * k * math.cos(a), pin[2] + LEVER[0] * k * math.sin(a))
    name = f"FR {'T' if v.run.startswith('skid_track') else 'S'} {v.klass.replace('_', '')}"
    sizes = (round(k, 4), round(PZ / k, 4))
    puts = [Put("onearm_beam", {"sizes": sizes, "klass": name, "wide": round(2 * y, 4)}, "arms", (P(R)[0], -y, P(R)[2]), "arm"),
            Put("skid_plate", {"sizes": (round(k, 4),), "wide": round(2 * y, 4), "long": round(out - back_of(v), 4), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - PZ, 3)}, "bucket", pin, "arm"),
            Put("onearm_feet", {"sizes": (round(k, 4),), "wide": round(2 * y, 4)}, base, (v.arm[0] - R[0] * k, 0.0, 0.0), "arm")]
    rams = [Ram("raise_right", "Lifting cylinder", (base, P(G, -y)), ("arms", P(H, -y)), .050 * k)]
    rams += [Ram(f"tip_{t}", f"Tipping cylinder, {t}", ("arms", P(KNEE, s * y)), ("bucket", (lever[0], s * y, lever[1])), .030 * k) for s, t in ((1, "left"), (-1, "right"))]
    lines = [hose(f"arm_hose_{i + 1}", "Hose to the arm", base, (base, P((-1.90 - .05 * i, 1.12), -y + (T + .035) * k)), (0, 0, 1), ("arms", P((-2.02 + .045 * i, 1.46 - .012 * i), -y + (T + .012) * k)), (-.6, 0, .8), .0105 * k, 1.12) for i in range(2)]
    top = angle_for(v, v.height)
    moves = [Move("raise", "Arm up", 0.0, round(top, 1), "°", .5, round(angle_for(v, .26 * k), 1)), MOVES[1]]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (pin[0] + out, 0.0, 0.0)), [("arms", pin), ("arms", P((-.20, 1.11)))])


# --------------------------------------------------------------------------------------------- the shapes
# from the side, (x, z, how round the corner is): from the rear pin along the lower edge to the front, down the leg, round the bucket's pin, up in front, back over the top
BEAM = [(-2.352, 1.494, .092), (-2.040, 1.225, .40), (-1.930, 1.020, .16), (-1.560, .985, .8), (-1.200, .968, .8), (-.465, .761, .35), (-.284, .655, .20), (-.200, .420, .30), (-.205, .235, .05), (-.030, .166, .05), (.055, .096, .068), (.140, .150, .068),
        (.112, .270, .06), (.020, .400, .06), (-.034, .500, .12), (-.090, .800, .3), (-.104, 1.000, .07), (-.190, 1.108, .10), (-.360, 1.135, .20), (-.577, 1.112, .6), (-1.603, 1.376, 2.0), (-2.130, 1.686, .10), (-2.352, 1.686, .092)]
LEFT = [(-.236, .800, .05), (-.180, .520, .20), (-.180, .220, .04), (-.030, .166, .05), (.055, .096, .068), (.140, .150, .068), (.112, .270, .06), (.020, .400, .06), (-.050, .560, .20), (-.090, .800, .1), (-.100, .945, .066), (-.236, .945, .066)]


def shaped(P, k, low):
    """The outline as it is on this machine; the bucket's pin stays at its height, whatever the size."""
    P = np.array(P)
    P[:, 1] += np.clip((.52 - P[:, 1]) / (.52 - PZ), 0, 1) * (low - PZ)
    return (outline(P, pick(8, 3, 1)) - R) * k


def cheeks(name, mat, o, y, t, e, shut, open_):
    """A box of two cheeks with a plate all round between them, ``open_`` = where there is none."""
    out = [X.slab(name, mat, o, SIDE, *sorted((y + q * t, y + q * (t - e))), pick(.004, 0, 0), seg=1) for q in BOTH]
    c = cross(o)
    ring = c.offset(-shut, X.m3.JoinType.Round, 2.0, 24) - c.offset(-shut - e, X.m3.JoinType.Round, 2.0, 24)
    for a in open_:
        ring = ring - cross(a)
    return out + [K.sheet(name + " WEB", mat, q, SIDE, y - t + e - .002, y + t - e + .002, 0) for q in ring.simplify(pick(.0012, .005, .01)).decompose()]


@drawn
def beam(v):
    """The arm from its rear pin at 0 down to the bucket's pin, the short leg on the other side and the two tubes between them."""
    (k, low), yl = v.sizes, v.wide
    M = lambda q: (np.asarray(q, float) - R) * k                      # noqa: E731
    p = lambda a, b, y=0.0: (float(M((a, b))[0]), y, float(M((a, b))[1]))      # noqa: E731
    o, t, e, mat = shaped(BEAM, k, low), T * k, .011 * k, "greypaint"
    if not X.near():
        m = Model([X.slab("LIFT ARM", mat, o, SIDE, -t, t, 0), X.slab("LIFT ARM", mat, shaped(LEFT, k, low), SIDE, yl - TL * k, yl + TL * k, 0), rbox("CROSS TUBE", mat, (.12 * k, yl, .12 * k), p(-.110, .450, yl / 2), 0, 0)])
        m.far = [plate("LIFT ARM", mat, M([(-2.33, 1.5), (-1.9, 1.02), (-.3, .68), (-.18, .2), (.1, .1), (-.09, 1.05), (-.5, 1.13), (-2.13, 1.68)]), SIDE, -t, t, 0)]
        return m
    front = M([(-.150, .930), (-.150, .30), (-.05, .26), (-.05, 0), (.4, 0), (.4, .930)])
    out = cheeks("LIFT ARM", mat, o, 0, t, e, .012 * k, [front, M([(-1.95, .7), (-1.02, .7), (-1.02, 1.0), (-1.30, 1.06), (-1.95, 1.06)]), M([(-2.6, 1.40), (-2.12, 1.40), (-2.12, 1.8), (-2.6, 1.8)])])
    out += cheeks("LIFT ARM", mat, shaped(LEFT, k, low), yl, TL * k, .010 * k, .012 * k, [front])
    for (a, b), r, h in ((R, .070, t), ((PIN, low), .050, t), (H, .052, t)):
        x, _y, z = p(a, b)
        out += [eye("ARM EYE", (x, q * h, z), q, r * k, .010 * k, mat) for q in BOTH]
    x, _y, z = p(PIN, low)
    out += [eye("ARM EYE", (x, yl + q * TL * k, z), q, .050 * k, .009 * k, mat) for q in BOTH]
    out += X.pin("ARM PIN", p(*R), t + .030 * k, .034 * k, -1, 70) + X.pin("BUCKET PIN", p(PIN, low), t + .018 * k, .026 * k, -1, 150, side=(-1,)) + X.pin("BUCKET PIN", p(PIN, low, yl), TL * k + .018 * k, .026 * k, 1, 150, side=(1,))
    out += X.pin("CYLINDER PIN", p(*KNEE), t + .012 * k, .021 * k, 0, 60, side=(-1,)) + X.pin("CYLINDER PIN", p(*KNEE, yl), TL * k + .012 * k, .021 * k, 0, 60, side=(1,)) + few(*X.pin("CYLINDER PIN", p(*H), t + .014 * k, .024 * k, 0, -90, side=(-1,)))
    # between the legs: a large tube, a step on it, a smaller one above it
    for (a, b), r in (((-.112, .455), .062), ((-.160, .275), .034)):
        x, _y, z = p(a, b)
        out.append(X.turned("CROSS TUBE", mat, [(0, t - e), (r * k, t - e), (r * k, yl - TL * k + .006), (0, yl - TL * k + .006)], pick(38, 14, 6)).moved(t=(x, 0, z)))
    x, _y, z = p(-.112, .455)
    for q, y in ((1, t), (-1, yl - TL * k)):
        out += few(X.turned("CROSS TUBE", mat, [(.05 * k, -.002), (.084 * k, -.002), (.066 * k, .020 * k), (.05 * k, .020 * k)], 34).moved(np.diag([1.0, q, q * 1.0]), (x, y, z)))
    zt = z + .064 * k
    a, b = t + .06 * k, yl - (TL + .05) * k
    out.append(X.slab("STEP", "blackpaint", rounded([(x - .055 * k, zt - .030 * k), (x + .050 * k, zt - .030 * k), (x + .050 * k, zt + .010), (x - .055 * k, zt + .010)], .006, 2), SIDE, a, b, pick(.002, 0, 0), seg=1))
    if K.close():
        for i in range(4):
            for y in np.linspace(a + .03, b - .03, 13):
                out.append(X.slab("STEP TREAD", "greypaint", K.circle(0, 0, .008, 6), np.eye(3), 0, .004, 0).moved(t=(x - .040 * k + .025 * k * i, y + (.018 if i % 2 else 0), zt + .010)))
    # pipes along the side that looks to the cab, the couplings and hoses in front
    y = t + .013 * k
    line = [(-1.975, 1.448), (-1.60, 1.260), (-.62, .985), (-.27, .905), (-.215, .800), (-.205, .640)]
    for i in range(pick(3, 2, 0)):
        out += X.pipe([(float(M(q)[0]), y, float(M(q)[1]) - .026 * i * k) for q in line], .0085 * k, .10 * k)
    if K.close():
        for a, m in ((-1.40, -.28), (-.95, -.28), (-.55, -.23)):
            x, _y, zz = p(a, float(np.interp(a, [q[0] for q in line], [q[1] for q in line])) - .026)
            out += X.clamp((x, t, zz), (0, 1, 0), (1, 0, m), 3, .026 * k, .0085 * k)
        for i in BOTH:                                                # over the knee to the cylinder
            q = [(-.300, 1.060 - .014 * i), (-.215, 1.055 - .014 * i), (-.180 - .010 * i, .990), (-.172 - .010 * i, .945)]
            out.append(tube("HOSE", "hose", K.through([(float(M(a)[0]), -(t + .012 * k) if j < 3 else -t * .5, float(M(a)[1])) for j, a in enumerate(q)], .010 * k), .0085 * k, 7))
    # the block with the couplings for a tool with its own motor, on the leg's outer side
    x, _y, zz = p(-.205, .600)
    ys = -(t + .034 * k)
    out.append(X.slab("COUPLING BLOCK", "blackpaint", rounded([(x - .040 * k, zz - .075 * k), (x + .040 * k, zz - .075 * k), (x + .040 * k, zz + .075 * k), (x - .040 * k, zz + .075 * k)], .010, 3), SIDE, ys, -t + .002, pick(.004, 0, 0), seg=1))
    for i in range(3 if K.close() else 0):
        out.append(X.revolve("COUPLING", "zinc", [(0, .050 * k), (.0110 * k, .050 * k), (.0110 * k, .030 * k), (.0140 * k, .028 * k), (.0140 * k, 0), (0, 0)], 16, "z").moved(X.laying((1, 0, .2)), (x + .038 * k, (ys - t) / 2, zz + (i - 1) * .046 * k)))
    # the orange light on the knee, on its foot
    x, _y, zz = p(-.330, 1.128)
    out += [rbox("LAMP FOOT", "blackpaint", (.05 * k, .06 * k, .06 * k), (x, -t * .3, zz + .030 * k), .006, 1 if K.close() else 0)]
    out.append(X.turned("SIDE MARKER", "lens_amber", [(0, 0), (.030 * k, 0), (.030 * k, .008), (.022 * k, .016), (0, .018)], pick(26, 9, 5)).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]).T @ np.diag([1, 1, 1.0]), (x + .025 * k, -t * .3, zz + .032 * k)))
    if v.klass:                                                       # what it is called, large and white on its outer side
        q = X.bold(v.klass, .150 * k)
        if q:
            x, _y, zz = p(-.960, .965)
            w = K.against((x, -t - .0008, zz), (0, -1, 0))
            lean = -math.atan(.262)
            Q = np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1.0]])
            mid = min(a.V[:, 0].min() for a in q) + max(a.V[:, 0].max() for a in q)
            for a in q:
                a.mat = "white"
            out += [a.moved(t=(-mid / 2, 0, 0)).moved(Q).moved(*w) for a in q]
    return Model(X.flat(out))


TOWER = [(-2.400, .90, .02), (-1.960, .90, .02), (-2.040, 1.330, .20), (-2.158, 1.590, .20), (-2.170, 1.692, .098), (-2.350, 1.692, .098), (-2.362, 1.500, .30)]


@drawn
def feet(v):
    """The tower behind the cab the arm hangs in, and the eye of the lifting cylinder."""
    (k,), y = v.sizes, v.wide / 2
    o = outline(TOWER, pick(9, 3, 1)) * k
    out = []
    for q in BOTH:
        a, b = sorted((-y + q * (T + .014) * k, -y + q * (T + .030) * k))
        out.append(X.slab("ARM TOWER", "greypaint", o, SIDE, a, b, pick(.005, 0, 0), seg=pick(2, 1, 1)))
        if X.near():
            x, z = R[0] * k, R[1] * k
            out.append(eye("ARM TOWER", (x, -y + q * (T + .030) * k, z), q, .066 * k, .010 * k, "greypaint"))
            x, z = G[0] * k, G[1] * k
            out.append(X.slab("CYLINDER FOOT", "chassis", rounded([(x - .16 * k, z - .16 * k), (x + .10 * k, z - .16 * k), (x + .046 * k, z + .046 * k), (x - .046 * k, z + .046 * k)], [.01, .01, .045 * k, .045 * k], pick(7, 3, 1)), SIDE, *sorted((-y + q * .056 * k, -y + q * .072 * k)), pick(.003, 0, 0), seg=1))
    if X.near():
        c = cross(o)
        ring = (c.offset(-.012 * k, X.m3.JoinType.Round, 2.0, 24) - c.offset(-.024 * k, X.m3.JoinType.Round, 2.0, 24)) ^ cross([(-3 * k, .92 * k), (-2.30 * k, .92 * k), (-2.315 * k, 1.36 * k), (-3 * k, 1.36 * k)])
        out += [K.sheet("ARM TOWER", "greypaint", q, SIDE, -y - (T + .016) * k, -y + (T + .016) * k, 0) for q in ring.simplify(.001).decompose()]
        out += X.pin("CYLINDER PIN", (G[0] * k, -y, G[1] * k), .080 * k, .026 * k, 0, 90, side=(-1,))
    return Model(X.flat(out))


STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": 1.0, "tip": (-40.0,)}}
FIELDS = (Number("height", "Bucket's pin up to", 2.0, 4.0, .05),)
MODULES = (
    Arm("onearm_lift", "One arm, on the right", None, weight=1, asks=("arm", "arm_wide", "face", "lifts", "top", "n", "klass", "run"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",), stands=STANDS, fields=FIELDS),
    Shape("onearm_beam", "The one lifting arm", beam, asks=("sizes", "klass", "wide")), Shape("onearm_feet", "The arm's tower", feet, asks=("sizes", "wide")))
