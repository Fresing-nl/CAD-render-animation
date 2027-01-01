"""The two arms of the loader with the large cab (task 0891f, round 2): pinned behind the cab on a tower each, down along it, and in front of the wheels to the
plate that holds the tool. The rear half is drawn after a track loader of 3.9 t, the front half is the one of ``skid_arms`` (``tasks/0891/REF-skid-steer.md``),
metres: x from the front of its track, z from the ground; ``k`` = this one's size against that. ``geo`` = where everything is; the body and the cab ask it."""
from __future__ import annotations

from types import SimpleNamespace

from .. import earth_kit as X
from ..earth_kit import BOTH, K, cross, drawn, few, pick, rounded, tube
from ..kit import Model
from ._kit import SIDE, Arm, Move, Node, Number, Put, Ram, Rig, Shape, back_of, hooks_at, hose, math, np, plate
from .skid_arms import AHEAD, KNEE as KNEE_, LEG as LEG_, LEVER, PIN as PIN_, T, eye, outline

HIGH = 3.02                                                           # how high the drawn one's bucket pin goes
DX = .215                                                             # the front half's zero lies this far behind the track's front
PZ, PIN = .155, round(PIN_ - DX, 4)                                                  # the pin with the bucket flat on the ground
R = (-2.260, 1.590)                                                   # the arm's pin
KNEE = (round(KNEE_[0] - DX, 4), KNEE_[1])                                                  # the tipping cylinders' pins on the arm
G, H = (-2.130, .800), (-1.100, 1.240)                                # the lifting cylinder's two pins
Y = .548                                                              # from the machine's middle to an arm's
MOVES = (Move("raise", "Arms up", 0.0, 64.0, "°", .5, 2.5), Move("tip", "Bucket tipped back", -45.0, 30.0, "°", 1.0, 25.0))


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
    bad = [] if low - .005 <= v.height <= most + .005 else [(f"These arms lift the bucket's pin to between {low:.2f} and {most:.2f} m, not {v.height:g}", ("height",))]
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
    puts = [Put("roomy_beam", {"sizes": sizes, "side": q, "klass": name}, "arms", (P(R)[0], q * y, P(R)[2]), "arm") for q in BOTH]
    puts += [Put("skid_cross", {"sizes": sizes, "wide": round(2 * (y - T * k), 4)}, "arms", pin, "arm"),
             Put("skid_plate", {"sizes": (round(k, 4),), "wide": round(2 * y, 4), "long": round(out - back_of(v), 4), "bend": round(hooks_at(v)[0] + .06, 3), "high": round(hooks_at(v)[2] + .06 - PZ, 3)}, "bucket", pin, "arm"),
             Put("roomy_feet", {"sizes": (round(k, 4),), "wide": round(2 * y, 4)}, base, (v.arm[0] - R[0] * k, 0.0, 0.0), "arm")]
    both = ((1, "left"), (-1, "right"))
    rams = [Ram(f"raise_{t}", f"Lifting cylinder, {t}", (base, P(G, s * y)), ("arms", P(H, s * y)), .038 * k) for s, t in both]
    rams += [Ram(f"tip_{t}", f"Tipping cylinder, {t}", ("arms", P(KNEE, s * y)), ("bucket", (lever[0], s * y, lever[1])), .030 * k) for s, t in both]
    lines = [hose(f"arm_hose_{t}_{i + 1}", f"Hose to the arms, {t}", base, (base, P((-1.990 - .05 * i, 1.488 - .013 * i), s * (y - .125 * k))), (-.3, .1 * s, 1), ("arms", P((-2.060, 1.500 - .026 * i), s * (y - (T + .013) * k))), (-.8, 0, .6), .0105 * k, 1.05)
             for s, t in both for i in range(2)]
    top = angle_for(v, v.height)
    moves = [Move("raise", "Arms up", 0.0, round(top, 1), "°", .5, round(angle_for(v, .26 * k), 1)), MOVES[1]]
    return Rig(moves, nodes, puts, rams, lines, ("bucket", (pin[0] + out, 0.0, 0.0)), [("arms", pin), ("arms", P((-.20, 1.11)))])


# --------------------------------------------------------------------------------------------- the shapes
# from the side, (x, z, how round the corner is): from the rear pin along the lower edge to the front, down the leg, round the bucket's pin, up in front, back over the top
BEAM = [(-2.352, 1.494, .092), (-2.040, 1.225, .40), (-1.930, 1.040, .16), (-1.560, .985, .8), (-1.100, .968, .8), *[(round(x - DX, 4), z, r) for x, z, r in LEG_],
        (-.360, 1.130, .5), (-.700, 1.165, .8), (-1.603, 1.376, 2.0), (-2.130, 1.686, .10), (-2.352, 1.686, .092)]


def shaped(P, k, low):
    """The outline as it is on this machine; the bucket's pin stays at its height, whatever the size."""
    P = np.array(P)
    P[:, 1] += np.clip((.52 - P[:, 1]) / (.52 - PZ), 0, 1) * (low - PZ)
    return (outline(P, pick(5, 2, 1)) - R) * k


def cheeks(name, mat, o, y, t, e, shut, open_):
    """A box of two cheeks with a plate all round between them, ``open_`` = where there is none."""
    a = X.slab(name, mat, o, SIDE, t - e, t, pick(.004, 0, 0), seg=1, both=False)
    out = [a.moved(t=(0, y, 0)), a.mirrored().moved(t=(0, y, 0))]
    c = cross(o)
    ring = c.offset(-shut, X.m3.JoinType.Round, 2.0, 24) - c.offset(-shut - e, X.m3.JoinType.Round, 2.0, 24)
    for a in open_:
        ring = ring - cross(a)
    return out + [K.sheet(name + " WEB", mat, q, SIDE, y - t + e - .002, y + t - e + .002, 0) for q in ring.simplify(pick(.0025, .008, .02)).decompose() if q.area() > 2e-4]


@drawn
def beam(v):
    """One arm, its middle at y = 0, from its rear pin at 0 down to the bucket's pin."""
    (k, low), s = v.sizes, v.side
    M = lambda q: (np.asarray(q, float) - R) * k                      # noqa: E731
    p = lambda a, b, y=0.0: (float(M((a, b))[0]), y, float(M((a, b))[1]))      # noqa: E731
    o, t, e, mat = shaped(BEAM, k, low), T * k, .010 * k, "greypaint"
    if not X.near():
        m = Model([X.slab("LIFT ARM", mat, o, SIDE, -t, t, 0)])
        m.far = [plate("LIFT ARM", mat, M([(-2.33, 1.5), (-1.9, 1.02), (-.3, .93), (-.02, .2), (.15, .1), (-.02, 1.07), (-.6, 1.14), (-2.13, 1.68)]), SIDE, -t, t, 0)]
        return m
    front = M([(-.065, 1.02), (-.065, .30), (.01, .26), (.01, 0), (.4, 0), (.4, 1.02)])      # here the tipping cylinder comes out, below the lifting one lies in it
    out = cheeks("LIFT ARM", mat, o, 0, t, e, .012 * k, [front, M([(-2.5, .7), (-.86, .7), (-.86, 1.06), (-1.0, 1.10), (-2.2, 1.40), (-2.5, 1.40)]), M([(-2.6, 1.40), (-2.12, 1.40), (-2.12, 1.8), (-2.6, 1.8)])])
    for (a, b), r in ((R, .070), ((PIN, low), .050), (H, .046)):
        x, _y, z = p(a, b)
        out += [eye("ARM EYE", (x, q * t, z), q, r * k, .008 * k, mat) for q in BOTH]
    out += X.pin("ARM PIN", p(*R), t + .034 * k, .032 * k, s, 70, side=(s,)) + X.pin("BUCKET PIN", p(PIN, low), t + .018 * k, .026 * k, s, 150, side=(s,))
    out += X.pin("CYLINDER PIN", p(*KNEE), t + .012 * k, .020 * k, 0, 60, side=(s,)) + few(*X.pin("CYLINDER PIN", p(*H), t + .014 * k, .022 * k, 0, -90, side=(s,)))
    # pipes along the side that looks to the cab, the couplings and hoses in front
    y = -s * (t + .013 * k)
    line = [(-2.060, 1.500), (-1.900, 1.440), (-1.60, 1.290), (-.75, 1.075), (-.36, 1.045), (-.180, 1.020)]
    for i in range(pick(2, 0, 0)):
        out += X.pipe([(float(M(q)[0]), y, float(M(q)[1]) - .026 * i * k) for q in line], .0085 * k, .22 * k)
    if K.close():
        for a, m in ((-1.40, -.23), (-.95, -.22), (-.45, -.08)):
            x, _y, zz = p(a, float(np.interp(a, [q[0] for q in line], [q[1] for q in line])) - .026)
            out += X.clamp((x, -s * t, zz + .013 * k), (0, -s, 0), (1, 0, m), 2, .026 * k, .0085 * k)
        for i in BOTH:                                                # over the knee to the cylinder
            q = [(-.185, 1.018 - .013 * i), (-.145, 1.018 - .013 * i), (-.127 - .010 * i, .965 - .012 * i), (-.123 - .010 * i, .935 - .014 * i)]
            out.append(tube("HOSE", "hose", K.through([(float(M(a)[0]), y * (1 if j < 3 else .55), float(M(a)[1])) for j, a in enumerate(q)], .012 * k), .0080 * k, 6))
    # the block with the couplings for a tool with its own motor, on the left leg's outer side
    x, _y, zz = p(-.080, .740)
    ys = t + .034 * k
    if s > 0:
        out.append(X.slab("COUPLING BLOCK", "blackpaint", rounded([(x - .040 * k, zz - .075 * k), (x + .040 * k, zz - .075 * k), (x + .040 * k, zz + .075 * k), (x - .040 * k, zz + .075 * k)], .010, 3), SIDE, t - .002, ys, pick(.004, 0, 0), seg=1))
    for i in range(2 if K.close() and s > 0 else 0):
        out.append(X.revolve("COUPLING", "zinc", [(0, .050 * k), (.0110 * k, .050 * k), (.0110 * k, .030 * k), (.0140 * k, .028 * k), (.0140 * k, 0), (0, 0)], 16, "z").moved(X.laying((1, 0, .2)), (x + .038 * k, (ys + t) / 2, zz + (i - .5) * .070 * k)))
    if v.klass:                                                       # what it is called, large and white on its outer side
        q = X.bold(v.klass, .100 * k)
        if q:
            x, _y, zz = p(-.830, 1.018)
            w = K.against((x, s * (t + .0008), zz), (0, s, 0))
            lean = math.atan(.13) * s
            Q = np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1.0]])
            mid = min(a.V[:, 0].min() for a in q) + max(a.V[:, 0].max() for a in q)
            for a in q:
                a.mat = "white"
            out += [a.moved(t=(-mid / 2, 0, 0)).moved(Q).moved(*w) for a in q]
    return Model(X.flat(out))


TOWER = [(-2.400, .90, .02), (-1.960, .90, .02), (-2.040, 1.330, .20), (-2.158, 1.590, .20), (-2.170, 1.692, .098), (-2.350, 1.692, .098), (-2.362, 1.500, .30)]


@drawn
def feet(v):
    """A tower on each side behind the cab that an arm hangs in, with the eye of its lifting cylinder."""
    (k,), y = v.sizes, v.wide / 2
    o = outline(TOWER, pick(9, 3, 1)) * k
    out = []
    for s in BOTH:
        for q in BOTH:                                                # the plate on each side of the arm
            out.append(X.slab("ARM TOWER", "greypaint", o, SIDE, *sorted((s * y + q * (T + .014) * k, s * y + q * (T + .040) * k)), pick(.005, 0, 0), seg=pick(2, 1, 1)))
            if X.near():
                x, z = G[0] * k, G[1] * k
                foot = [(x - .15 * k, z + .13 * k), (x - .10 * k, z - .07 * k), (x + .05 * k, z - .052 * k), (x + .052 * k, z + .05 * k), (x + .10 * k, z + .13 * k)]
                out.append(X.slab("CYLINDER FOOT", "greypaint", rounded(foot, [.01, .045 * k, .045 * k, .03 * k, .01], pick(7, 3, 1)), SIDE, *sorted((s * y + q * (T + .010) * k, s * y + q * (T + .026) * k)), pick(.003, 0, 0), seg=1))
        if X.near():
            out.append(eye("ARM TOWER", (R[0] * k, s * (y + (T + .040) * k), R[1] * k), s, .066 * k, .008 * k, "greypaint"))
            c = cross(o)
            ring = (c.offset(-.012 * k, X.m3.JoinType.Round, 2.0, 24) - c.offset(-.024 * k, X.m3.JoinType.Round, 2.0, 24)) ^ cross([(-3 * k, .92 * k), (-2.30 * k, .92 * k), (-2.315 * k, 1.36 * k), (-3 * k, 1.36 * k)])
            out += [K.sheet("ARM TOWER", "greypaint", q, SIDE, s * y - (T + .016) * k, s * y + (T + .016) * k, 0) for q in ring.simplify(.001).decompose()]
            out += X.pin("CYLINDER PIN", (G[0] * k, s * y, G[1] * k), (T + .046) * k, .024 * k, 0, 90, side=(s,))
    return Model(X.flat(out))


STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0}, "out": {"raise": 1.0, "tip": (-40.0,)}}
FIELDS = (Number("height", "Bucket's pin up to", 2.0, 4.0, .05),)
MODULES = (
    Arm("roomy_lift", "Two arms, pinned on towers behind the cab", None, weight=1, asks=("arm", "arm_wide", "face", "lifts", "top", "n", "klass", "run"), work=work, rig=rig, moves=MOVES, head="coupler", gives=("scoops",), stands=STANDS, fields=FIELDS),
    Shape("roomy_beam", "A lifting arm", beam, asks=("sizes", "side", "klass")), Shape("roomy_feet", "The arms' towers", feet, asks=("sizes", "wide")))
