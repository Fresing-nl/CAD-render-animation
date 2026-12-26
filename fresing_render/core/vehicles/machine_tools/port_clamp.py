"""The grab of a heavy truck for logs and long pipes (task 0891e): long forks below, two curved arms that close over the bundle from above.

On the mast's carriage a frame of two posts and two beams; the forks hang on the beams; each arm turns on a pin at a post's top, its cylinder stands in the post
and pushes the arm's rear end up to close it (``close``). The bundles are of real size: 6 m logs, 12 m pipes. x = 0 the carriage's front, z = 0 the ground while
the mast is down.
"""
from __future__ import annotations

from functools import lru_cache
from types import GeneratorType

from .. import port_kit as X
from ..kit import FRONT, SIDE, Model, Part, bar, part, rbox, revolve
from ..port_kit import BOTH, K, drawn, math, np, pick, rounded, slab, tube
from ..machine_parts.port_masts import lamp
from ._kit import Field, Move, Node, Number, Option, Put, Ram, Rig, Shape, Tool, plus

MAT = "greypaint"
PIN = (.50, 2.47)                       # an arm's pin
AY = .62                                # the posts, arms and cylinders to each side
FOOT, LUG = (.185, 1.30), (-.285, -.04) # the cylinder's foot; its other end on the arm, from the arm's pin
BACK = .425                             # the forks' shanks end here, the bundle begins
UNDER = .235                            # the forks' upper side over the ground
OPEN = 64.0                             # the arms' angle when they stand open
WAY = ((0, 0), (.30, .235), (.80, .345), (1.28, .245), (1.62, -.05), (1.80, -.44), (1.845, -.86))       # an arm's middle line from its pin
LONGS = {"heap_logs": 6.0, "heap_pipes": 12.2}
MASS = {"heap_logs": 10.0, "heap_pipes": 20.0}


def few(*ps) -> list:
    """``port_kit.few`` that also takes a row of pieces as it is made."""
    return X.few(*(list(p) if isinstance(p, GeneratorType) else p for p in ps))


def both(left):
    return left + [a.mirrored() for a in left]


def side(name, o, y0, y1, r=.003, holes=(), mat=MAT):
    return slab(name, mat, np.asarray(o, float), SIDE, y0, y1, pick(r, 0, 0), seg=1, holes=holes if K.close() else ())


# --------------------------------------------------------------------------------------------- the bundles: (x, z, radius) of every log or pipe
@lru_cache(maxsize=4)
def heap(load: str) -> tuple:
    if load == "heap_pipes":
        r = .2032
        return tuple((r + (k % 2) * r + 2 * r * i, r + k * r * math.sqrt(3), r) for k, n in enumerate((4, 3, 4, 3)) for i in range(n))
    if load != "heap_logs":
        return ()
    R = [.135 + .075 * ((i * 7 + 3) % 11) / 10 for i in range(23)]    # thick and thin ones; each rolls to the lowest place it finds
    out, wide = [], 1.86
    for i, r in enumerate(R):
        spots = [(x, r) for x in (r, wide - r)] + [(c[0] + s * math.sqrt(max(0.0, (c[2] + r) ** 2 - (r - c[1]) ** 2)), r) for c in out for s in BOTH if abs(r - c[1]) < c[2] + r]
        for a in range(len(out)):
            for b in range(a):
                (x0, z0, r0), (x1, z1, r1) = out[a], out[b]
                d = math.hypot(x1 - x0, z1 - z0)
                p, q = r0 + r, r1 + r
                if 1e-9 < d < p + q:
                    u = (p * p - q * q + d * d) / (2 * d)
                    h = math.sqrt(max(0.0, p * p - u * u))
                    for s in BOTH:
                        spots.append((x0 + u * (x1 - x0) / d - s * h * (z1 - z0) / d, z0 + u * (z1 - z0) / d + s * h * (x1 - x0) / d))
        for x_ in (r, wide - r):                                      # against the forks' shanks, or the arms' side
            spots += [(x_, c[1] + math.sqrt((c[2] + r) ** 2 - (x_ - c[0]) ** 2)) for c in out if abs(x_ - c[0]) < c[2] + r]
        ok = [p for p in spots if r - 1e-9 <= p[0] <= wide - r + 1e-9 and p[1] >= r - 1e-9 and all(math.hypot(p[0] - c[0], p[1] - c[1]) >= c[2] + r - 1e-6 for c in out)]
        x, z = min(ok, key=lambda p: (round(p[1] + .25 * abs(p[0] - wide / 2) * (i > 14), 4), p[0]))
        out.append((x, z, r))
    return tuple(out)


def size_of(load: str) -> tuple:
    c = heap(load)
    return max(x + r for x, z, r in c), LONGS[load], max(z + r for x, z, r in c)


def log(i: int, r: float, l2: float) -> list:
    """One tree trunk along y in its bark, never outside ``r``: thicker at its foot, a little crooked and out of round, grey-brown with paler scars, branches cut
    off short, both ends sawn: light wood with rings."""
    rnd = np.random.RandomState(100 + i)
    s = 1 if i % 3 else -1                                            # where its foot is
    n, m_ = pick(9, 3, 1), pick(14, 8, 4)
    t = np.linspace(-1, 1, n + 1)
    t[1:-1] += rnd.uniform(-.25, .25, n - 1) * 2 / n
    a = np.linspace(0, 2 * math.pi, m_, endpoint=False)
    f = 1 - .026 * (1 + s * t) + .012 * np.clip(-s * t * 6 - 5, 0, 1) - .012
    A = a[None] + .5 * t[:, None] * rnd.uniform(-1, 1)                # the grain turns a little on its way
    q = f[:, None] * (1 - .013 * (1 + np.sin(2 * A + i)) - .008 * (1 + np.sin(3 * A + 2 * i + 2 * t[:, None])) - rnd.uniform(0, .022, (n + 1, m_)))
    rr = r * q
    P = np.stack([.012 * np.sin(2.4 * t + i), t * l2, .006 * np.cos(3.1 * t + 2 * i)], 1)
    V = np.stack([P[:, :1] + rr * np.cos(a), np.repeat(P[:, 1:2], m_, 1), P[:, 2:] + rr * np.sin(a)], 2)
    k, j = [q.ravel() for q in np.meshgrid(np.arange(n), np.arange(m_), indexing="ij")]
    c = lambda u, w: u * m_ + w % m_                                  # noqa: E731
    T = np.stack([np.stack([c(k, j), c(k + 1, j), c(k + 1, j + 1)], 1), np.stack([c(k, j), c(k + 1, j + 1), c(k, j + 1)], 1)], 1).reshape(-1, 3)
    whole = part("LOG", "bark", V.reshape(-1, 3), T, 75)
    mid = whole.V[whole.T].mean(1)
    ang = np.arctan2(mid[:, 2], mid[:, 0])
    tone = np.sin(3 * ang + 3 * i + 1.5 * np.sin(2.2 * mid[:, 1] + i)) + np.sin(3.1 * mid[:, 1] + 2 * ang + 5 * i) + rnd.uniform(-1, 1, len(mid))
    kind = (tone > .3 * (i % 3) - .1) & (K.close() or i % 2 == 0)
    out = [Part("LOG", mat, whole.V, whole.T[kind == u], whole.N) for u, mat in enumerate(("bark", "earth")) if (kind == u).any()]
    if K.close():                                                     # furrows in the bark; where it came off, the wood shows
        def on(k, j, u, w):
            Q = (V[k, j] * (1 - u) + V[k + 1, j] * u) * (1 - w) + (V[k, (j + 1) % m_] * (1 - u) + V[k + 1, (j + 1) % m_] * u) * w
            c_ = P[k] * (1 - u) + P[k + 1] * u
            return Q + (Q - c_) / np.linalg.norm(Q - c_) * .0025
        dark, pale, grey = [], [], []
        for q_ in rnd.choice(n * m_, 26, replace=False):
            k, j = divmod(int(q_), m_)
            u0, u1, w0 = rnd.uniform(.0, .35), rnd.uniform(.6, 1.0), rnd.uniform(.15, .85)
            dark.append([on(k, j, u0, w0), on(k, j, rnd.uniform(.42, .55), min(w0 + rnd.uniform(.06, .12), 1)), on(k, j, u1, w0 + rnd.uniform(-.12, .12)), on(k, j, .5, w0 - .02)])
        for g, q_ in enumerate(rnd.choice(n * m_, 7, replace=False)):
            k, j = divmod(int(q_), m_)
            u0, long, w0, w1 = rnd.uniform(.05, .5), rnd.uniform(.12, .45), rnd.uniform(.10, .45), rnd.uniform(.18, .45)
            (pale if g < 4 else grey).append([on(k, j, u0 + long * a_, w0 + w1 * b_) for a_, b_ in ((0, .4), (.18, .05), (.7, .0), (1, .5), (.75, .95), (.3, 1.0))])
        for mat, L_ in (("grease", dark), ("wood", pale), ("gravel", grey)):
            for O in L_:
                O = np.array(O)
                T = np.array([(0, w, w + 1) for w in range(1, len(O) - 1)])
                T = T if np.cross(O[1] - O[0], O[2] - O[0]) @ (O[0] - [0, O[0][1], 0]) > 0 else T[:, ::-1]
                out.append(part("LOG BARK", mat, O, T))
    for e, u in ((-1, 0), (1, n)):                                    # the sawn ends: one flat face, its rings scaled round a heart that is not quite the middle
        O = V[u][:, [0, 2]]
        h = O.mean(0) + r * rnd.uniform(-.10, .10, 2)
        steps = [.30, .335, .64, .672, .935, 1.0] if K.close() else [1.0]
        for g, (b0, b1) in enumerate(zip([0, *steps], steps)):
            W = np.concatenate([h + (O - h) * b1, h + (O - h) * b0 if b0 else [h]])
            w = np.arange(m_)
            T = np.concatenate([np.stack([w, (w + 1) % m_, m_ + (w + 1) % m_], 1), np.stack([w, m_ + (w + 1) % m_, m_ + w], 1)]) if b0 else np.stack([w, (w + 1) % m_, 0 * w + m_], 1)
            W3 = np.stack([W[:, 0], 0 * W[:, 0] + t[u] * l2, W[:, 1]], 1)
            out.append(Part("LOG END", ("carton", "wood")[g % 2] if g < 5 else "bark", W3, T if e < 0 else T[:, ::-1], np.repeat([[0.0, e, 0.0]], len(W3), 0)))
    if K.close():                                                     # branches cut off
        for w in range(3):
            u, b, d = rnd.uniform(-.85, .85), rnd.uniform(0, 2 * math.pi), rnd.uniform(.020, .034)
            to = np.array([math.cos(b), 0, math.sin(b)])
            at = np.array([np.interp(u, t, P[:, 0]), u * l2, np.interp(u, t, P[:, 2])]) + to * r * .925
            out += [tube("KNOT", "bark", [at - to * .02, at + to * r * .062], d * 1.25, 6), tube("KNOT", "carton", [at, at + to * (r * .062 + .002)], d, 6)]
    return out


def d_heap(v):
    load, L = v.part, LONGS[v.part]
    logs = load == "heap_logs"
    ps = []
    for i, (x, z, r) in enumerate(heap(load)):
        u = ((i * 37) % 17) / 16 - .5
        off, l2 = (.16 * u, L / 2 - .05 + .10 * (((i * 11) % 7) / 6 - .5)) if logs else (.05 * u, L / 2)
        if not X.near():
            ps.append(revolve("LOG" if logs else "PIPE", "bark" if logs else "blackpaint", [(0, -l2), (r, -l2), (r, l2), (0, l2)], 4 if logs else 7, "y", 40).moved(t=(x, off, z)))
            continue
        if logs:
            ps += [a.moved(t=(x, off, z)) for a in log(i, r, l2)]
        else:
            n = pick(32, 14, 7)
            b0 = l2 - .15
            if K.close():
                ps.append(revolve("PIPE", "blackpaint", [(r - .0008, -b0), (r, -b0 + .001), (r, b0 - .001), (r - .0008, b0)], n, "y").moved(t=(x, off, z)))
            ps.append(revolve("PIPE", "steel", [(r - .0127, -l2), (r - .001, -l2), (r - .001, l2), (r - .0127, l2)], n, "y", closed=True).moved(t=(x, off, z)))
    m = Model(ps)
    w, _, h = size_of(load)
    m.boxes = [((w, L, h), (w / 2, 0, h / 2))]
    return m


# --------------------------------------------------------------------------------------------- the frame
def d_frame(v):
    half = v.sizes[0]
    if not X.near():
        m = Model([rbox("GRAB BEAM", MAT, (.26, 2 * half, .30), (.17, 0, z), 0, 0) for z in (.45, 1.00)] + [rbox("GRAB POST", MAT, (.30, .28, 2.35), (.16, s * AY, 1.40), 0, 0) for s in BOTH])
        m.boxes = [((.3, 2 * half, 1.3), (.17, 0, .85))]
        return m
    px, pz = PIN
    left = []
    n = pick(16, 6, 3)
    ring = [(px + .135 * math.cos(a), pz + .135 * math.sin(a)) for a in np.linspace(-.42 * math.pi, .62 * math.pi, n)]
    lowr = rounded([(.006, 2.40), (.006, .16), (.330, .16), (.360, .42), (.335, 1.70), (.40, 2.22)], [.08, .02, .05, .30, .5, .10], pick(6, 2, 1))
    o = [*lowr, *ring]
    for s in BOTH:                                                    # each post: two plates, the cylinder between them
        a = AY + s * .125
        left.append(side("GRAB POST", o, a - .014, a + .014, .004, [K.circle(.17, .74, .06, 20)] if K.close() else ()))
        left += X.boss("GRAB POST", (px, a + s * .022, pz), .010, .095, mat=MAT)
    left += [rbox("GRAB POST", MAT, (.018, .23, 1.95), (.020, AY, 1.14), 0, 0), rbox("GRAB POST", MAT, (.016, .222, .55), (.325, AY, .62), 0, 0), rbox("GRAB POST", MAT, (.30, .222, .018), (.17, AY, .20), 0, 0)]
    left += X.pin("ARM PIN", (px, AY, pz), .190, .052, keeper=1, turn=120)
    left += [rbox("CYLINDER SEAT", MAT, (.26, .222, .030), (.170, AY, FOOT[1] - .125), .003, 1)] + [side("CYLINDER EAR", rounded([(FOOT[0] - .09, FOOT[1] - .12), (FOOT[0] + .09, FOOT[1] - .12), (FOOT[0] + .055, FOOT[1] + .055), (FOOT[0] - .055, FOOT[1] + .055)], [0, 0, .05, .05], pick(6, 2, 1)), *sorted((AY + s * .076, AY + s * .094))) for s in BOTH]
    left += [tube("FOOT PIN", "castiron", [(FOOT[0], AY - .165, FOOT[1]), (FOOT[0], AY + .165, FOOT[1])], .036, pick(18, 8, 4)), tube("FOOT PIN", "zinc", [(FOOT[0], AY + .164, FOOT[1]), (FOOT[0], AY + .176, FOOT[1])], .050, pick(18, 8, 4))]
    # hooks over the carriage, bolts below
    left += [slab("GRAB FOOT", MAT, rounded([(AY - .42, z0), (AY - .14, z0), (AY - .14, z0 + h), (AY - .42, z0 + h)], .03, pick(4, 2, 1)), FRONT, .002, .036, pick(.004, 0, 0), seg=1) for z0, h in ((.44, .30), (1.50, .34))]
    left += few(X.screw((.036, AY - .28 + a * .09, z), (1, 0, 0), .030) for a in BOTH for z in (.52, .66, 1.60, 1.74))
    ps = both(left)
    # the two beams the forks hang on: boxes with a rail in front
    for z, h in ((.45, .30), (1.00, .26)):
        for x in (.075, .265):
            ps.append(rbox("GRAB BEAM", MAT, (.020, 2 * half, h - .03), (x, 0, z), 0, 0))
        ps += [rbox("GRAB BEAM", MAT, (.225, 2 * half, .020), (.170, 0, z + s * (h / 2 - .010)), .004, 1) for s in BOTH]
        ps += [slab("GRAB BEAM", MAT, rounded([(.04, z - h / 2 - .02), (.30, z - h / 2 - .02), (.30, z + h / 2 + .02), (.04, z + h / 2 + .02)], .03, pick(4, 1, 1)), SIDE, *sorted((s * half, s * (half + .022))), pick(.004, 0, 0), seg=1) for s in BOTH]
        ps += few(tube("WELD", MAT, [(.279, -half, z + s * (h / 2 - .018)), (.279, half, z + s * (h / 2 - .018))], .006, 5) for s in BOTH)
    ps += [rbox("FORK RAIL", "worn", (.045, 2 * half - .02, .060), (.255, 0, 1.155), .008, pick(2, 1, 0)), rbox("FORK RAIL", "worn", (.030, 2 * half - .02, .050), (.262, 0, .280), .006, pick(2, 1, 0))]
    # the plate in the middle, valves and hoses
    ps += [rbox("VALVE PLATE", MAT, (.014, .60, .52), (.055, 0, 1.46), .003, 1), rbox("VALVE BLOCK", "castiron", (.085, .28, .13), (.105, 0, 1.46), .006, 1)]
    ps += few(rbox("VALVE COIL", "plastic", (.046, .046, .07), (.105, y, 1.56), .009, 2) for y in (-.09, 0, .09))
    for s in BOTH:
        for k in (0, 1):
            ps += few(K.hose([(.15, s * (.05 + k * .05), 1.46), (.20, s * (.08 + k * .05), 1.45), (.21, s * (.25 + k * .03), 1.52 + k * .04), (.17, s * .42, 1.60 + k * .05), (.12, s * .495, 1.63 + k * .05)], .012))
    m = Model(ps)
    if K.close():
        for s in BOTH:
            lamp(m, "grab.L" if s > 0 else "grab.R", (.20, s * (AY + .22), 2.22), (1, 0, -.6), size=(.15, .11, .065))
            m.parts.append(rbox("LAMP BRACKET", "blackpaint", (.05, .13, .010), (.165, s * (AY + .195), 2.155), .002, 1))
    m.boxes = [((.3, 2 * half, 1.3), (.17, 0, .85))]
    return m


def d_fork(v):
    """A long fork, its middle at y = 0: forged, its blade thin at the tip and a little up."""
    L, w = v.sizes
    x0, x1, t = BACK - .085, BACK, .095
    z = UNDER
    o = [(x0, z - t), (x0 + .03, z - t), (x1 + L * .5, z - t), (x1 + L, z - .012), (x1 + L, z + .020), (x1 + L * .80, z + .002), (x1, z), (x1, 1.24), (x0, 1.24)]
    rr = [.06, 0, .9, .010, .010, .5, .05, .02, .02]
    p = slab("FORK", MAT, rounded(o, rr, pick(8, 3, 1)), SIDE, -w / 2, w / 2, pick(.008, 0, 0), seg=pick(2, 1, 1))
    if K.close():                                                     # narrower towards the tip
        V = p.V.copy()
        f = np.clip((V[:, 0] - (x1 + L * .72)) / (L * .28), 0, 1)
        g = 1 - .45 * f ** 2
        N = np.stack([p.N[:, 0] + p.N[:, 1] * V[:, 1] * .90 * f / (L * .28) / g, p.N[:, 1] / g, p.N[:, 2]], 1)          # the light turns with the edge
        V[:, 1] *= g
        p.V, p.N = V, N / np.linalg.norm(N, axis=1)[:, None]
    if not X.near():
        return [p]
    ps = [p, rbox("FORK WEAR", "worn", (L * .86, w * .72, .0016), (x1 + L * .47, 0, z + .0012), 0, 0)]
    ps += [side("FORK HOOK", rounded([(x0 - .004, 1.06), (x0 + .004, 1.06), (x0 + .004, 1.24), (.215, 1.24), (.215, 1.140), (.232, 1.140), (.232, 1.195), (x0 - .004, 1.195)], 0, 1), -w / 2 + .01, w / 2 - .01, .004), side("FORK HOOK", [(.246, .235), (x0 + .004, .235), (x0 + .004, .330), (x0 - .010, .330), (x0 - .010, .256), (.246, .256)], -w / 2 + .01, w / 2 - .01, .003)]
    ps += few(X.screw((x1, s * w * .28, 1.18), (1, 0, 0), .020) for s in BOTH) + few(tube("FORK STOP", "zinc", [(.30, 0, 1.24), (.30, 0, 1.295)], .018, 12))
    return ps


# --------------------------------------------------------------------------------------------- an arm; 0 = its pin
def curve(n: int) -> tuple:
    """The arm's middle line, its normals and half heights."""
    P = np.array(WAY)
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    C = []
    for i in range(1, len(Q) - 2):
        a, c, d, e = Q[i - 1:i + 3]
        for u in np.linspace(0, 1, n, endpoint=False):
            C.append(.5 * (2 * c + (d - a) * u + (2 * a - 5 * c + 4 * d - e) * u * u + (3 * c - a - 3 * d + e) * u ** 3))
    C = np.array([*C, P[-1]])
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    h = np.interp(s / s[-1], [0, .15, .45, .80, .97, 1], [.115, .150, .135, .095, .035, .018])
    return C, np.stack([-T[:, 1], T[:, 0]], 1), h


def d_arm(v):
    C, N, h = curve(pick(6, 3, 1))
    if not X.near():
        O = np.concatenate([C + N * h[:, None], (C - N * h[:, None])[::-1]])
        m = Model([slab("GRAB ARM", MAT, O, SIDE, -.09, .09, 0)])
        m.boxes = [((1.7, .18, .2), (.9, 0, .2))]
        return m
    k = np.arange(len(C)) >= 1
    n = pick(9, 4, 2)
    rear = [(LUG[0] + .075 * math.cos(a), LUG[1] + .075 * math.sin(a)) for a in np.linspace(.62 * math.pi, 1.42 * math.pi, n)]
    up, dn = (C + N * h[:, None])[k], (C - N * h[:, None])[k]
    o = [*[tuple(p) for p in dn], *[tuple(p) for p in up[::-1]], (-.05, .155), *rear, (-.02, -.125)]
    hole = [K.circle(.80, .325, .052, 18), K.circle(.42, .275, .045, 18)] if K.close() else ()
    ps = [side("GRAB ARM", o, *sorted((s * .066, s * .088)), .004, hole) for s in BOTH]
    # the plates above and below that close it
    for q, a, b in ((up, 1, None), (dn, 1, None)):
        s_ = 1 if q is up else -1
        P = q[a:b] - s_ * N[k][a:b] * .012
        U = np.stack([N[k][a:b][:, 0], 0 * P[:, 0], N[k][a:b][:, 1]], 1)
        ps.append(bar("GRAB ARM", MAT, np.stack([P[:, 0], 0 * P[:, 0], P[:, 1]], 1), [(-.008, -.066), (.008, -.066), (.008, .066), (-.008, .066)], U, angle=35))
    ps += few(tube("WELD", MAT, [(p[0] - n_[0] * .006, s * .064, p[1] - n_[1] * .006) for p, n_ in zip(up[2:-1], N[k][2:-1])], .006, 5) for s in BOTH)
    # its hub, the cylinder's pin, the point with its worn shoe
    ps += [X.turned("ARM HUB", MAT, [(.053, -.098), (.105, -.098), (.105, .098), (.053, .098)], pick(32, 12, 6))]
    ps += [tube("ARM LUG PIN", "castiron", [(LUG[0], -.100, LUG[1]), (LUG[0], .100, LUG[1])], .036, pick(18, 8, 4)), *(X.turned("ARM LUG", MAT, [(.036, a), (.060, a), (.060, a + .010), (.036, a + .010)], pick(24, 10, 6)).moved(t=(LUG[0], 0, LUG[1])) for a in (-.098, .088))]
    a = max(3, int(len(C) * .16))
    T, M_ = C[-a:], N[-a:]
    lo = T - M_ * (h[-a:, None] + .003)
    ps.append(bar("ARM SHOE", "worn", np.stack([lo[:, 0], 0 * lo[:, 0], lo[:, 1]], 1), [(-.006, -.085), (.006, -.085), (.006, .085), (-.006, .085)], np.stack([M_[:, 0], 0 * M_[:, 0], M_[:, 1]], 1), angle=35))
    # teeth-like bars inside so that a log does not roll
    if K.close():
        j = np.linspace(len(C) * .45, len(C) * .82, 5).astype(int)
        ps += [tube("GRIP BAR", "worn", [(C[i][0] - N[i][0] * (h[i] + .006), -.080, C[i][1] - N[i][1] * (h[i] + .006)), (C[i][0] - N[i][0] * (h[i] + .006), .080, C[i][1] - N[i][1] * (h[i] + .006))], .012, 6) for i in j]
    m = Model(ps)
    m.boxes = [((1.7, .18, .2), (.9, 0, .2))]
    return m


EASE = {"heap_logs": .027, "heap_pipes": .010}                      # a log is thinner than its place where the arms lie; measured on the shapes


@lru_cache(maxsize=4)
def touch(load: str) -> float:
    """How far the arms close (degrees from open) until they lie on the bundle."""
    C, N, h = curve(12)
    P = np.concatenate([C - N * (h[:, None] + .018), C])
    c = np.array(heap(load)) + [BACK + .004 - PIN[0], UNDER - PIN[1], -EASE.get(load, 0.0)]
    for k in range(0, 1000):
        a = math.radians(OPEN - k * .1)
        x, z = P[:, 0] * math.cos(a) - P[:, 1] * math.sin(a), P[:, 0] * math.sin(a) + P[:, 1] * math.cos(a)
        if (np.hypot(x[:, None] - c[None, :, 0], z[:, None] - c[None, :, 1]) - c[None, :, 2]).min() < .002:
            return round(k * .1, 1)
    return 90.0


# --------------------------------------------------------------------------------------------- its moving parts
def places(v) -> tuple:
    return ((-1.15, -.40, .40, 1.15) if v.forks == "4" else (-1.05, 1.05))


def long_of(v) -> float:
    return v.long or 2.10


def rig(v, base, at):
    q = lambda part, sizes, on, p: Put("port_clamp_piece", {"part": part, "sizes": tuple(sizes)}, on, tuple(p), "tool")      # noqa: E731
    ys = places(v)
    pin = plus(at, PIN[0], 0, PIN[1])
    N = [Node("grab", "Arms from above", base, pin, "y", lambda p, _a: OPEN - p["close"])]
    Q = [q("frame", (1.30,), base, at), *(q("fork", (long_of(v), .20 if v.forks == "4" else .24), base, plus(at, 0, y, 0)) for y in ys), *(q("arm", (), "grab", plus(pin, 0, s * AY, 0)) for s in BOTH)]
    rams = [Ram(f"grab_{t}", f"Arm's cylinder, {t}", (base, plus(at, FOOT[0], s * AY, FOOT[1])), ("grab", plus(pin, LUG[0], s * AY, LUG[1])), .066) for s, t in ((1, "left"), (-1, "right"))]
    hi = 84.0
    if v.load != "none":
        hi = touch(v.load)
        Q.append(q(v.load, (), base, plus(at, BACK + .004, 0, UNDER)))
    g = Rig([Move("close", "Arms closed", 0.0, hi, "°", 1.0, hi if v.load != "none" else 60.0)], N, Q, rams)
    return g


def box(v):
    ys = max(abs(y) for y in places(v)) + .16
    if v.load == "none":
        return (0.0, -max(ys, 1.33), .12), (BACK + long_of(v), max(ys, 1.33), PIN[1] + .60)
    w, long, h = size_of(v.load)
    return (0.0, -long / 2 - .1, .12), (BACK + max(long_of(v), w), long / 2 + .1, max(PIN[1] + .60, UNDER + h))


@drawn
def piece(v):
    return (d_heap if v.part in LONGS else {"frame": d_frame, "fork": d_fork, "arm": d_arm}[v.part])(v)


MODULES = (Shape("port_clamp_piece", "Grab for logs and pipes", piece, asks=("part", "sizes")),
           Tool("port_clamp", "Grab for logs and long pipes", None, carried="level", weight=5, asks=("lifts", "face"), heads=("carriage",), box=box, rig=rig, takes=(16.0, 50.0), mass=lambda v: 0.0, least=lambda v: MASS.get(v.load, 0.0),
                moves=(Move("close", "Arms closed", 0.0, 84.0, "°", 1.0),),
                fields=(Number("long", "Forks' length", 1.8, 2.6, .05), Field("forks", "Forks", (Option("2", "Two", 2), Option("4", "Four, for long pipes", 2))),
                        Field("load", "Carries", (Option("none", "Nothing", 2), Option("heap_logs", "Logs, 6 m", 2), Option("heap_pipes", "Pipes, 12 m", 2))))))
