"""The mast of drill rigs and piling rigs (task 0891g): its carrier on two pairs of arms, the joint it leans about, its sections with their guide rails, its head.

Measured on the 93 t rig, as ``rig_house.py``. The mast is drawn upright: its rear face at ``BACK``, its front face at ``FACE``. What slides on it: ``rig_drill.py``,
``rig_piling.py``. ``rope_way`` = a rope laid round its wheels, whatever way the mast leans.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox, revolve, solid
from ..machine_arm import hung
from ._kit import Line, Move, Node, Put, Ram, Rig, Shape, hose
from .rig_house import DRUMS, LIFT, LOW_IN, LOW_OUT, MAST, RAKE, TOP_IN, TOP_OUT, Bench, Spot, few, flat

BACK, FACE, HALF = .20, .95, .36                                      # the mast's rear and front face, half its width
FOOT = 1.20                                                           # its lower end above the ground
TOP_PIN = (.06, 7.50)                                                 # where the cylinders hold it
GUIDE, ROPE_X = (-.08, 4.25, .16), .08                                # the wheels that turn the ropes up its back, and where these then run
RIM = .34                                                             # the wheels in its head
UP = ("n", "ring", "wheelbase", "width", "deck", "tyre_r")

LEAN = (Move("reach", "Mast's carrier up", -5.0, 20.0, "°", 1.0, 0.0), Move("lean", "Mast leans back", -18.0, 18.0, "°", 1.0, 0.0), Move("lie", "Mast laid down", 0.0, 75.0, "°", 5.0, 0.0), Move("side", "Mast leans left", -18.0, 18.0, "°", 1.0, 0.0))


# --------------------------------------------------------------------------------------------- ropes
def rope_way(a, wheels, b, n=12) -> list:
    """A rope from ``a`` round ``wheels`` = [(x, y, z, r, turn)] to ``b``, each straight touching both its wheels; ``turn`` = +1 it turns left there (seen from
    the machine's right side: x forward, z up), -1 right. A wheel it would run round nearly whole is passed by."""
    W = [(a[0], a[1], a[2], 0.0, 1), *wheels, (b[0], b[1], b[2], 0.0, 1)]
    D = []
    for p, q in zip(W, W[1:]):
        dx, dz = q[0] - p[0], q[2] - p[2]
        far = max(math.hypot(dx, dz), 1e-6)
        k = max(-1.0, min(1.0, (q[4] * q[3] - p[4] * p[3]) / far))
        D.append(math.atan2(dz, dx) - math.asin(k))
    out = [tuple(a)]
    for (x, y, z, r, s), t0, t1 in zip(W[1:-1], D, D[1:]):
        turn = (t1 - t0) * s % (2 * math.pi)
        if turn > 5.2:
            turn = 0.0
        for t in np.linspace(0, turn, n if turn > .2 else 2 if turn > .02 else 1):
            c = t0 + s * t
            out.append((x + s * r * math.sin(c), y, z - s * r * math.cos(c)))
    return out + [tuple(b)]


def bent(P, n) -> list:
    """The same way through ``n`` points that stand close where it bends and far apart where it is straight."""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    u = np.linspace(0, 1, 9)[:-1, None]
    fine = [(((2 * b) + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3) / 2) for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:])]
    F = np.vstack([*fine, P[-1:]])
    d = np.diff(F, axis=0)
    long = np.linalg.norm(d, axis=1)
    d = d / long[:, None]
    turn = np.concatenate([[0], np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1)), [0]])
    w = (turn[1:] + turn[:-1]) / 2 / max(1e-9, turn.sum()) + .30 * long / long.sum()
    s = np.concatenate([[0], np.cumsum(w)])
    at = np.interp(np.linspace(0, s[-1], n), s, np.arange(len(F)))
    return np.stack([np.interp(at, np.arange(len(F)), F[:, k]) for k in range(3)], 1).tolist()


def long_hose(i, name, on, a, da, b, db, r, slack=1.05, n=45, tied=False) -> Line:
    """``machine_arm.hose`` for one of several metres: laid through more points, or its bends had corners. ``tied`` = it hangs along the
    mast however that lies, as it is strapped to it before the mast goes down."""
    q = hose(i, name, on, a, da, b, db, r, slack)
    old = q.path

    def path(at, c):
        A, B, zero = at(*a, on), at(*b, on), at("body", (0, 0, 0), on)
        return bent(hung(A, at(a[0], tuple(np.add(a[1], da)), on) - A, B, at(b[0], tuple(np.add(b[1], db)), on) - B, old.kept["long"], r, (0, 0, -1.0) if tied else at("body", (0, 0, -1), on) - zero, n), n)
    path.measure, path.kept = old.measure, old.kept
    q.path, q.shape = path, "rig_hose"
    return q


# --------------------------------------------------------------------------------------------- the rig all masts share
def mast_rig(v, base, lean, side, sections, look="box", load=None, aux=True, wind=lambda c: 0.0, lie=75.0, reach=20.0) -> Rig:
    """The carrier, the mast in ``sections`` = heights (93 t measure) and its ropes. ``load`` = (at -> where the
    main rope ends, seen from the mast; the x it comes down at); ``wind(pose)`` = metres its winch let out."""
    g = Spot(v)
    s, p = g.s, g.p
    P = p(MAST[0], 0, MAST[1])                                        # (its sideways lean goes back to the middle as it is laid down, as on the real ones)
    q = lambda c, at: c["reach"]                                      # noqa: E731
    nodes = [Node("arms_low", "Carrier's lower arms", base, p(LOW_IN[0], 0, LOW_IN[1]), "y", q), Node("arms_top", "Carrier's upper arms", base, p(TOP_IN[0], 0, TOP_IN[1]), "y", q),
             Node("carrier", "Mast's carrier", "arms_low", p(LOW_OUT[0], 0, LOW_OUT[1]), "y", lambda c, at: -c["reach"]), Node("mast_side", "Mast's joint", "carrier", P, "x", lambda c, at: c["side"] * min(1.0, max(0.0, (60.0 - c["lie"]) / 40.0))),
             Node("mast", "Mast", "mast_side", P, "y", lambda c, at: c["lean"] + c["lie"])]
    for i, (dx, dz, r, _y) in enumerate(DRUMS):
        nodes.append(Node(("winch", "winch_2")[i], ("Main winch", "Auxiliary winch")[i], base, p(dx, 0, dz), "y", (lambda c, at, r=r: (wind(c) / (r * s) * 57.3 + 180) % 360 - 180) if i == 0 else (lambda c, at: 0.0)))
    puts = [Put("carrier_arms", {"n": v.n, "ring": v.ring, "wheelbase": v.wheelbase, "part": k}, node, at, "arm") for k, (node, at) in enumerate((("arms_low", nodes[0].at), ("arms_top", nodes[1].at)))]
    puts += [Put("mast_carrier", {"n": v.n, "ring": v.ring, "wheelbase": v.wheelbase}, "carrier", nodes[2].at, "arm"), Put("mast_joint", {"r": round(.14 * s, 3)}, "mast_side", P, "arm")]
    puts += [Put("rig_drum", {"sizes": (round(r * s, 3), round((.31, .27)[i] * s, 3), round((.016, .011)[i] * s ** .5, 4))}, ("winch", "winch_2")[i], p(dx, 0, dz), "arm") for i, (dx, dz, r, _y) in enumerate(DRUMS)]
    for i, (a, b) in enumerate(zip(sections, sections[1:])):
        puts.append(Put("mast_" + look, {"long": round((b - a) * s, 3), "sizes": (round((FACE - BACK) * s, 3), round(HALF * s, 3), round(s, 3)), "part": 0 if i == 0 else 2 if i == len(sections) - 2 else 1}, "mast", p(BACK, 0, a), "arm"))
    puts.append(Put("mast_foot", {"r": round(s, 3)}, "mast", P, "arm"))
    rams = [Ram("reach", "Carrier's cylinder, " + t, (base, p(LIFT[0][0], e * .285, LIFT[0][1])), ("arms_low", p(LIFT[1][0] - .10, e * .285, LIFT[1][1] + .22)), .055 * s) for e, t in ((1, "left"), (-1, "right"))]
    rams += [Ram("lean", "Mast's cylinder, " + t, ("carrier", p(RAKE[0], e * .285, RAKE[1])), ("mast", p(TOP_PIN[0], e * .285, TOP_PIN[1])), .082 * s) for e, t in ((1, "left"), (-1, "right"))]
    for r, c in zip(rams, "lrlr"):
        r.id += "_" + c
    # ---- the ropes: off the drum, round the wheel behind the mast, up its back, over its head
    lines, zh, d = [], sections[-1] + .62, (.013 * s ** .5, .010 * s ** .5)
    gx, gz, gr = GUIDE
    out = load[1] if load else 1.9
    for i, y in enumerate((-.10, .10)[:2 if aux else 1]):
        dx, dz, r, _y = DRUMS[i]
        R = r * s + 5 * d[i] * 1.2
        A = p(dx, y, dz)

        def path(at, c, i=i, y=y, R=R, A=A):
            D = at(base, A, "mast")
            wheels = [(D[0], D[1], D[2], R, -1), (*p(gx, y, gz), gr * s, 1), (*p(ROPE_X + RIM, y, zh), RIM * s, -1)]
            if i == 0:
                E = load[0](at)
                pts = rope_way((D[0] - .01, D[1], D[2] + R), wheels + [(*p(out - RIM, 0, zh), RIM * s, -1)], (E[0], E[1], E[2]))
            else:
                pts = rope_way((D[0] - .01, D[1], D[2] + R), wheels, p(ROPE_X + RIM + .05, y, zh + RIM))[:-1]
                pts += [tuple(q) for q in jib_way(p, s, zh)]
            return pts[1:]
        lines.append(Line(("main_rope", "auxiliary_rope")[i], ("Main rope", "Auxiliary rope")[i], "mast", path, "rig_rope", {"r": round(d[i], 4)}, False))
    puts.append(Put("rig_mast_head", {"r": round(s, 3), "sizes": (round(out - BACK, 3), round(zh - sections[-1], 3), 1 if aux else 0)}, "mast", p(BACK, 0, sections[-1]), "arm"))
    for x, y, r in ((gx, -.10, gr), (gx, .10, gr)):
        puts.append(Put("rope_wheel", {"r": round(r * s / 1.0, 3), "wide": round(.07 * s, 3)}, "mast", p(x, y, gz), "arm"))
    for x, y in ((ROPE_X + RIM, -.10), (ROPE_X + RIM, .10), (out - RIM, 0.0)):
        puts.append(Put("rope_wheel", {"r": round(RIM * s, 3), "wide": round(.075 * s, 3)}, "mast", p(x, y, zh), "arm"))
    if aux:
        c, r, u = JIB
        R = np.array([[u[0], -u[1], 0], [u[1], u[0], 0], [0, 0, 1.0]])
        puts.append(Put("rope_wheel", {"r": round(r * s, 3), "wide": round(.055 * s, 3)}, "mast", p(c[0], c[1], zh + c[2]), "arm", rot=tuple(R.ravel().tolist())))
        e = jib_way(p, s, zh)[-1]
        puts.append(Put("rig_hook", {"r": round(.15 * s, 3)}, "mast", (e[0], e[1], e[2]), "arm"))
    # ---- hoses from the house to the mast, a loop that the leaning takes
    for k in range(4):
        a = p(-1.12 - .085 * k, -.60 - .05 * (k % 2), 2.70)
        b = p(.34 + .075 * k, -.440, 4.20)
        lines.append(long_hose(f"mast_hose_{k + 1}", "Hose to the mast", base, (base, a), (.05, -.60, 1.0), ("mast", b), (-.05, -.95, -1.0), round(.021 * s, 4), 1.05))
    top = zh + RIM + .06
    marks = [("mast", p(x, y, z)) for x in (BACK - .30, out + .05) for y in (-HALF - .05, HALF + .05) for z in (FOOT, top)] + [(base, p(HOUSE_X, y, 0)[:2] + (v.deck + 1.0 * s ** .5 + .02,)) for y in (-.5, .5)]
    feels = [("mast", p(BACK, y, z)) for y in (-HALF, HALF) for z in (*np.linspace(FOOT, sections[-1], 14),)] + [("mast", p(FACE, y, FOOT)) for y in (-HALF, HALF)]
    return Rig([*(Move(m.id, m.label, *{"lean": lean, "side": side, "lie": (0.0, lie), "reach": (-5.0, reach)}[m.id], "°", m.step, 0.0) for m in LEAN)], nodes, puts, rams, lines, None, marks, feels)


HOUSE_X = -5.30
JIB = ((1.22, .56, .12), .20, (.848, .530))                           # the auxiliary rope's wheel on the mast's head: place (z from the big wheels), radius, which way it looks


def jib_way(p, s, zh):
    """The auxiliary rope from the head's wheels over the jib's wheel down to its hook."""
    (x, y, z), r, u = JIB
    c = np.array(p(x, y, zh + z))
    U, out = np.array([u[0], u[1], 0.0]), []
    for a in np.radians(np.linspace(95, 0, 8)):
        out.append(tuple(c + r * s * (math.cos(a) * U + np.array([0, 0, math.sin(a)]))))
    e = np.array(out[-1])
    return out + [tuple(e - [0, 0, 3.2 * s])]


# --------------------------------------------------------------------------------------------- the carrier
def eye(name, x, z, y0, y1, r, mat="body") -> object:
    return X.boss(name, (x, (y0 + y1) / 2, z), abs(y1 - y0) / 2, r, mat=mat, edge=.006)


@drawn
def arms(v):
    """The carrier's arms from their pin on the house (0) to the carrier's: ``part`` 0 = the lower, a welded fork, 1 = the upper, two bars."""
    g = Spot(v)
    s = g.s
    a, b = (LOW_IN, LOW_OUT) if v.part == 0 else (TOP_IN, TOP_OUT)
    L, t = math.hypot(b[0] - a[0], b[1] - a[1]) * s, math.atan2(b[1] - a[1], b[0] - a[0])
    out = []
    if v.part == 0:
        for e in BOTH:
            y = sorted((e * .232 * s, e * .322 * s))
            P = [(-.10 * s, -.02 * s), (.18 * s, -.13 * s), (L - .22 * s, -.12 * s), (L + .10 * s, -.02 * s), (L + .10 * s, .05 * s), (L - .20 * s, .10 * s), (.20 * s, .11 * s), (-.10 * s, .05 * s)]
            out.append(X.slab("CARRIER ARM", "body", rounded(P, [.06 * s, .1 * s, .1 * s, .06 * s, .06 * s, .1 * s, .1 * s, .06 * s], pick(5, 1, 1)), SIDE, *y, pick(.008, 0, 0), seg=1))
            if X.near():
                out += [eye("CARRIER ARM EYE", x, 0, y[0] - .006, y[1] + .006, .125 * s) for x in (0, L)]
                xe, ze = _turned(((LIFT[1][0] - .10 - a[0]) * s, (LIFT[1][1] + .22 - a[1]) * s), -t)       # the ear the cylinder pushes on
                for d in (.055, -.055):
                    out.append(X.slab("CYLINDER EAR", "body", rounded([(xe - .16 * s, .06 * s), (xe + .14 * s, .06 * s), (xe + .055 * s, ze + .055 * s), (xe - .055 * s, ze + .055 * s)], [0, 0, .05 * s, .05 * s], pick(5, 2, 1)), SIDE, *sorted((e * (.285 + d) * s - .010 * s, e * (.285 + d) * s + .010 * s)), 0))
                out += flat(X.pin("CYLINDER PIN", (xe, e * .285 * s, ze), .078 * s, .028 * s, 0, side=(e,)))
        out.append(X.slab("CARRIER ARM", "body", rounded([(L * .30, -.10 * s), (L * .62, -.10 * s), (L * .62, .08 * s), (L * .30, .08 * s)], .03 * s, pick(3, 1, 1)), SIDE, -.235 * s, .235 * s, 0))
        if X.near():
            out += flat(X.pin("CARRIER PIN", (L, 0, 0), .345 * s, .052 * s, 1, 80))
    else:
        for e in BOTH:
            y = e * .100 * s
            out.append(tube("CARRIER BAR", "body", [(.09 * s, y, 0), (L - .09 * s, y, 0)], .040 * s, pick(16, 8, 4)))
            if X.near():
                out += [eye("CARRIER BAR EYE", x, 0, y - .038 * s, y + .038 * s, .082 * s) for x in (0, L)]
        out += flat(X.pin("CARRIER PIN", (L, 0, 0), .196 * s, .038 * s, 0)) if X.near() else []
    c, d = math.cos(t), math.sin(t)
    m = Model([p.moved(np.array([[c, 0, -d], [0, 1, 0], [d, 0, c]]), (0, 0, 0)) for p in flat(out)])
    if v.part == 0:
        m.boxes = [((L * c, .6 * s, .22 * s), (L / 2, 0, L / 2 * d))]
    return m


def _turned(p, t):
    c, d = math.cos(t), math.sin(t)
    return p[0] * c - p[1] * d, p[0] * d + p[1] * c


@drawn
def carrier(v):
    """What stands on the four arms and holds the mast's joint and the feet of its cylinders; 0 = the pin of the lower arms."""
    g = Spot(v)
    s = g.s
    q = lambda c: ((c[0] - LOW_OUT[0]) * s, (c[1] - LOW_OUT[1]) * s)  # noqa: E731
    E, T_, A, P = (0, 0), q(TOP_OUT), q(RAKE), q(MAST)
    out = []
    n = pick(8, 3, 1)
    o = [(E[0] + .13 * s, E[1] - .09 * s), (E[0] + .13 * s, E[1] + .10 * s), (P[0] - .17 * s, P[1] - .20 * s), (P[0] - .17 * s, P[1] + .17 * s), (P[0] - .44 * s, P[1] + .17 * s), (A[0] + .30 * s, A[1] + .13 * s), (A[0] + .02 * s, A[1] + .125 * s), (A[0] - .14 * s, A[1] - .02 * s), (A[0], A[1] - .14 * s), (T_[0] - .02 * s, T_[1] - .20 * s), (E[0] - .13 * s, E[1] - .05 * s)]
    rr = [.1 * s, .12 * s, .10 * s, .05 * s, .06 * s, .10 * s, .10 * s, .10 * s, .10 * s, .2 * s, .1 * s]
    for e in BOTH:
        out.append(X.slab("CARRIER", "body", rounded(o, rr, n), SIDE, *sorted((e * .150 * s, e * .182 * s)), pick(.006, 0, 0), seg=1))
        if X.near():
            out += [eye("CARRIER EAR", *c, *sorted((e * .142 * s, e * .186 * s)), r * s) for c, r in ((E, .115), (T_, .085), (A, .115))]
            out += flat(X.pin("CYLINDER FOOT PIN", (A[0], e * .285 * s, A[1]), .115 * s, .046 * s, e, 200, side=(e,)))
            out += few(X.seam((T_[0] - .02 * s, T_[1] + .12 * s), (P[0] - .20 * s, P[1] - .25 * s), e * .1825 * s, e, .006 * s))
    out.append(X.slab("CARRIER", "body", rounded([(A[0] + .33 * s, A[1] + .13 * s), (P[0] - .44 * s, P[1] + .125 * s), (P[0] - .42 * s, P[1] + .115 * s), (A[0] + .35 * s, A[1] + .12 * s)], 0), SIDE, -.151 * s, .151 * s, 0))
    x0, x1 = P[0] - .44 * s, P[0] - .150 * s                          # the housing of the pin that lets it lean sideways
    r = .145 * s
    out.append(revolve("CARRIER HOUSING", "body", [(0, 0), (r * .95, 0), (r, .008 * s), (r, x1 - x0 - .012 * s), (r * .94, x1 - x0), (0, x1 - x0)], pick(36, 16, 6), "z").moved(np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]]), (x0, 0, P[1])))
    if X.near():
        for e in BOTH:                                                # webs from it to both plates
            out.append(rbox("CARRIER", "body", (x1 - x0 - .06 * s, .06 * s, .04 * s), ((x0 + x1) / 2, e * .130 * s, P[1]), 0, 0))
        out += few(X.screw((x0, .085 * s * math.cos(a), P[1] + .085 * s * math.sin(a)), (-1, 0, 0), .020 * s, "castiron") for a in np.arange(6) * math.pi / 3)
        out.append(tube("CARRIER", "body", [(T_[0] + .02 * s, -.151 * s, T_[1] - .30 * s), (T_[0] + .02 * s, .151 * s, T_[1] - .30 * s)], .05 * s, pick(14, 8, 4)))
    m = Model(flat(out))
    m.boxes = [((.35 * s, .44 * s, 1.1 * s), (-.15 * s, 0, .5 * s))]
    return m


@drawn
def joint(v):
    """The cross piece between carrier and mast: it turns about x in the carrier, the mast leans about y on it. 0 = where both lines meet."""
    r = v.r
    out = [X.pressed("MAST JOINT", "castiron", [(-r * .92, -r * .85), (r * .85, -r * .85), (r * .85, r * .85), (-r * .92, r * .85)], .25 * r, SIDE, -r * .67, r * .67, .10 * r, pick(4, 1, 1), pick(3, 1, 1))]
    if X.near():
        out.append(tube("MAST JOINT PIN", "steel", [(-r * 1.5, 0, 0), (-r * .8, 0, 0)], r * .55, pick(24, 12, 5)))
        out += flat(X.pin("MAST JOINT PIN", (0, 0, 0), .98 * r, .52 * r, 1, 90))
    return out


# --------------------------------------------------------------------------------------------- the mast
def rails(b, D, H, L, s) -> None:
    """The two rails its sledges run on, along its front corners: a web, and a bright flange that stands out to both sides."""
    for e in BOTH:
        if X.near():
            b.add(X.slab("GUIDE RAIL", "body", [(D - .01, e * (H - .075 * s)), (D + .050 * s, e * (H - .075 * s)), (D + .050 * s, e * (H - .025 * s)), (D - .01, e * (H - .025 * s))][::e], TOP, .02, L - .02, 0))
        b.add(X.slab("GUIDE RAIL", "worn", [(D + .050 * s, e * (H - .125 * s)), (D + .078 * s, e * (H - .125 * s)), (D + .078 * s, e * (H + .045 * s)), (D + .050 * s, e * (H + .045 * s))][::e], TOP, .004, L - .004, pick(.003, 0, 0), seg=1) if X.near() else X.slab("GUIDE RAIL", "worn", [(D - .01, e * (H - .125 * s)), (D + .078 * s, e * (H - .125 * s)), (D + .078 * s, e * (H + .045 * s)), (D - .01, e * (H + .045 * s))][::e], TOP, 0, L, 0))


def beside(b, D, H, L, s, part, off=.0) -> None:
    """What runs along a mast's sides: rungs with their rails on the left, pipes in clamps on the right."""
    if not X.near():
        return
    x, y = .22 * s, H + off
    for d in BOTH:
        b.add(tube("LADDER", "blackpaint", [(x + d * .15 * s, y + .105 * s, .06), (x + d * .15 * s, y + .105 * s, L - .06)], .014 * s ** .5, pick(8, 4, 3)))
    k = max(2, round(L / (.30 if K.close() else .60)))
    for z in np.linspace(.15, L - .15, k):
        b.add(tube("LADDER", "blackpaint", [(x - .15 * s, y + .105 * s, z), (x + .15 * s, y + .105 * s, z)], .010, pick(5, 3, 3), caps=False))
    for z in np.linspace(.35, L - .35, max(2, round(L / 2.4))):
        for d in BOTH:
            b.add(rbox("LADDER", "blackpaint", (.022, .115 * s, .030), (x + d * .15 * s, y + .055 * s, z), 0, 0))
    lo, hi = (.0, L) if part else (3.06 * s, L)
    for i in range(4):
        xp = .14 * s + .075 * s * i
        if hi - lo > .3:
            b.add(tube("MAST PIPE", "zinc" if i % 2 else "blackpaint", [(xp, -y - .034 * s, lo), (xp, -y - .034 * s, hi - (.0 if part < 2 else 1.2 * s))], .017 * s, pick(8, 4, 3)))
    for z in np.arange(lo + .45, hi - (.2 if part < 2 else 1.4 * s), 1.55):
        b.add(*X.clamp((.253 * s, -y, z), (0, -1, 0), (0, 0, 1), 4, .075 * s, .020 * s))


def flange(b, D, H, z, s, mat="body") -> None:
    """The bolted joint between two sections."""
    if not X.near():
        return
    e = .045 * s
    o = [(-e, -H - e), (D + .012 * s, -H - e), (D + .012 * s, H + e), (-e, H + e)]
    b.add(X.slab("MAST FLANGE", mat, rounded(o, .03 * s, pick(3, 1, 1)), TOP, z - .016 * s, z + .016 * s, pick(.003, 0, 0), seg=1))
    for y in np.linspace(-H - e * .42, H + e * .42, 7) if K.close() else ():
        b.add(*X.screw((-e * .46, y, z + .016 * s), (0, 0, 1), .020 * s, "castiron", washer=False), *X.screw((-e * .46, y, z - .016 * s), (0, 0, -1), .020 * s, "castiron", washer=False))
    for x in np.linspace(.10 * s, D - .10 * s, 5) if K.close() else ():
        for q in BOTH:
            b.add(*X.screw((x, q * (H + e * .46), z + .016 * s), (0, 0, 1), .020 * s, "castiron", washer=False))


@drawn
def rope(v):
    """A steel rope; from far away only six of its points."""
    P = v.points
    return Model([tube("ROPE", "steel", P if v.near else [P[int(i)] for i in np.linspace(0, len(P) - 1, min(len(P), 6)).round()], v.r, pick(8, 5, 3))])


@drawn
def long(v):
    """A hose of several metres: as many of its points as its distance deserves, a steel end at both ends close by."""
    P = np.asarray(v.points, float)
    m = pick(len(P), 24, 6)
    out = [tube("HOSE", "hose", P[np.linspace(0, len(P) - 1, min(len(P), m)).round().astype(int)], v.r, pick(10, 6, 3))]
    for a, c in ((P[0], P[1]), (P[-1], P[-2])) if K.close() else ():
        out.append(tube("HOSE END", "zinc", [a, a + (c - a) / np.linalg.norm(c - a) * v.r * 5], v.r * 1.3, 8))
    return Model(out)


@drawn
def box_mast(v):
    """A section of a welded box mast, its lower rear edge at 0, ``long`` up; ``sizes`` = (deep, half wide, scale); ``part`` 0 = the foot, 2 = the top."""
    (D, H, s), L = v.sizes, v.long
    b, t = Bench(v), .016 * s
    r = .045 * s
    o = rounded([(0, -H), (D, -H), (D, H), (0, H)], [r, .012 * s, .012 * s, r], pick(5, 2, 1))
    if X.near():
        M = prism(cross(o) - cross(K.grown(np.asarray(o), -t)) if K.close() else cross(o), TOP, 0, L)
        step = 1.15 * s
        k = max(2, int((L - 1.0 * s) / step))
        z0 = (L - (k - 1) * step) / 2
        for i in range(k):                                            # openings in its sides: lighter, and one gets at the pipes
            z = z0 + i * step
            M = M - prism(cross(rounded([(D * .36, z - .30 * s), (D * .80, z - .30 * s), (D * .80, z + .30 * s), (D * .36, z + .30 * s)], min(.15 * s, .119), pick(6, 1, 1))), SIDE, -H - 1, H + 1)
        b.add(solid("MAST BOX", "body", M, 32))
        for i in range(k) if K.close() else ():                       # each with its rim welded in
            z = z0 + i * step
            for e in BOTH:
                q = rounded([(D * .36, z - .30 * s), (D * .80, z - .30 * s), (D * .80, z + .30 * s), (D * .36, z + .30 * s)], min(.15 * s, .119), 6)
                b.add(solid("MAST BOX RIM", "body", prism(cross(K.grown(np.asarray(q), .014 * s)) - cross(K.grown(np.asarray(q), -.002)), SIDE, *sorted((e * (H - .02), e * (H + .008 * s)))), 40))
        for z in (.016 * s + .002, L - .016 * s - .002):
            flange(b, D, H, z, s)
        for i in range(k - 1) if K.close() else ():                   # stiffening ribs across the back
            b.add(rbox("MAST RIB", "body", (.022 * s, 1.5 * H, .035 * s), (-.010 * s, 0, z0 + (i + .5) * step), 0, 0))
    else:
        b.add(X.slab("MAST BOX", "body", o, TOP, 0, L, 0))
    rails(b, D, H, L, s)
    beside(b, D, H, L, s, v.part)
    b.boxes = [((D, 2 * H, L), (D / 2, 0, L / 2))]
    return b.done()


@drawn
def lattice_mast(v):
    """A section of a lattice mast: four chords with their lacing; the same places as ``box_mast``."""
    (D, H, s), L = v.sizes, v.long
    b = Bench(v)
    r = .052 * s
    C = {(a, c): (r if a < 0 else D - r, c * (H - r)) for a in BOTH for c in BOTH}
    for x, y in C.values():
        b.add(tube("CHORD", "body", [(x, y, .004), (x, y, L - .004)], r, pick(16, 7, 3)))
    k = max(2, round(L / (.98 * s)))
    Z = np.linspace(.05 * s, L - .05 * s, k + 1)
    faces = (((1, 1), (-1, 1)), ((-1, 1), (-1, -1)), ((-1, -1), (1, -1)), ((1, -1), (1, 1)))
    if X.near():
        for f, (p, q) in enumerate(faces):
            for i in range(k):
                a, c = (p, q) if (i + f) % 2 else (q, p)
                b.add(tube("LACING", "body", [(*C[a], Z[i]), (*C[c], Z[i + 1])], r * .52, pick(8, 4, 3), caps=False))
                if K.close():
                    b.add(tube("LACING", "body", [(*C[p], Z[i]), (*C[q], Z[i])], r * .45, 6, caps=False))
        for z in (.016 * s + .002, L - .016 * s - .002):              # each chord with its own bolted plates
            for x, y in C.values():
                b.add(rbox("MAST FLANGE", "body", (.15 * s, .15 * s, .030 * s), (x + (.0 if x < D / 2 else -.022 * s), y, z), 0, 0))
                b.add(*few(X.screw((x + (.0 if x < D / 2 else -.022 * s) + i * .055 * s, y + j * .055 * s, z + (.015 if z < 1 else -.015) * s), (0, 0, 1 if z < 1 else -1), .020 * s, "castiron", washer=False) for i in BOTH for j in BOTH))
    else:
        b.add(*(X.slab("LACING", "body", [(r, e * (H - r) - .01), (D - r, e * (H - r) - .01), (D - r, e * (H - r) + .01), (r, e * (H - r) + .01)], TOP, .1, L - .1, 0, holes=()) for e in BOTH))
    rails(b, D, H, L, s)
    beside(b, D, H, L, s, v.part, .0)
    if X.near():                                                      # flat bars that carry ladder and pipes
        for z in np.linspace(.35, L - .35, max(2, round(L / 2.4))):
            b.add(rbox("MAST BAR", "body", (D - .06 * s, .020 * s, .045 * s), (D / 2, H - .010 * s, z), 0, 0), rbox("MAST BAR", "body", (D - .06 * s, .020 * s, .045 * s), (D / 2, -H + .010 * s, z), 0, 0))
        lo = .45 if v.part else 3.06 * s + .45
        for z in np.arange(lo, L - (.2 if v.part < 2 else 1.4 * s), 1.55):
            b.add(rbox("MAST BAR", "body", (D - .06 * s, .020 * s, .045 * s), (D / 2, -H + .010 * s, z), 0, 0))
    b.boxes = [((.12 * s, 2 * H, L), (x, 0, L / 2)) for x in (r, D - r)]
    return b.done()


@drawn
def foot(v):
    """What is welded to the mast's back low down: the ears of its joint (0), those of its cylinders, the wheels' brackets of both ropes."""
    s = v.r
    x, out = BACK * s, []
    zc = (TOP_PIN[1] - MAST[1]) * s
    n = pick(8, 3, 1)
    for e in BOTH:
        o = [(x + .004, -.40 * s), (x + .004, .38 * s), (x - .03 * s, .38 * s), (.150 * s, .185 * s), (-.065 * s, .108 * s), (-.125 * s, 0), (-.075 * s, -.10 * s), (x - .05 * s, -.40 * s)]
        out.append(X.slab("MAST EAR", "body", rounded(o, [0, 0, .02 * s, .06 * s, .10 * s, .10 * s, .12 * s, .03 * s], n), SIDE, *sorted((e * .100 * s, e * .130 * s)), pick(.005, 0, 0), seg=1))
        for y0, y1 in (((.170, .200), (.370, .400)) if X.near() else ((.20, .40),)):
            xe = TOP_PIN[0] * s
            o = [(x + .02, zc - .34 * s), (x + .02, zc + .26 * s), (xe + .02 * s, zc + .10 * s), (xe - .085 * s, zc + .03 * s), (xe - .085 * s, zc - .04 * s), (xe + .02 * s, zc - .12 * s)]
            out.append(X.slab("CYLINDER EAR", "body", rounded(o, [0, 0, .06 * s, .08 * s, .08 * s, .06 * s], n), SIDE, *sorted((e * y0 * s, e * y1 * s)), pick(.004, 0, 0), seg=1))
        if X.near():
            out += flat(X.pin("CYLINDER EAR PIN", (TOP_PIN[0] * s, e * .286 * s, zc), .128 * s, .046 * s, e, 0, side=(e,)))
    if X.near():
        out.append(rbox("MAST PLATE", "body", (.024 * s, .85 * s, .72 * s), (x - .004, 0, zc - .04 * s), 0, 0))
        out.append(rbox("MAST PLATE", "body", (.024 * s, .48 * s, .92 * s), (x - .004, 0, .01 * s), 0, 0))
        gx, gz, gr = GUIDE[0] * s, (GUIDE[1] - MAST[1]) * s, GUIDE[2] * s
        for y in (-.155, 0, .155):
            o = [(x - .004, gz - .30 * s), (x - .004, gz + .16 * s), (gx + .02 * s, gz + .075 * s), (gx - .06 * s, gz + .03 * s), (gx - .06 * s, gz - .05 * s), (gx + .03 * s, gz - .08 * s)]
            out.append(X.slab("WHEEL BRACKET", "body", rounded(o, [0, 0, .05 * s, .05 * s, .05 * s, .05 * s], n), SIDE, (y - .010) * s, (y + .010) * s, 0))
        out += flat(X.pin("WHEEL PIN", (gx, 0, gz), .185 * s, .030 * s, 1, 120))
        del gr
    return out


@drawn
def head(v):
    """The mast's head: cheeks with the ropes' wheels between them, a rail round the platform beside, the jib of the auxiliary rope. 0 = the mast's rear edge at its top;
    ``sizes`` = (how far the main rope hangs before that, height of the wheels, jib)."""
    s = v.r
    out_, zw, jib = v.sizes
    out_, zw = out_ * s, zw * s
    R = RIM * s
    a, c = (ROPE_X - BACK) * s + R, out_ - R                          # both wheels' middles
    D, H = (FACE - BACK) * s, HALF * s
    b = Bench(v)
    n = pick(8, 3, 1)
    o = [(-.02 * s, .006), (D + .02 * s, .006), (D + .06 * s, .16 * s), (c + .20 * s, zw - .20 * s), (c + .20 * s, zw + .10 * s), (c - .02 * s, zw + .19 * s), (a, zw + .19 * s), (a - .18 * s, zw + .05 * s), (a - .16 * s, .25 * s)]
    for y in (-.168, .168):
        b.add(X.slab("MAST HEAD", "body", rounded(o, [0, 0, .10 * s, .16 * s, .10 * s, .16 * s, .16 * s, .12 * s, .2 * s], n), SIDE, (y - .013) * s, (y + .013) * s, pick(.004, 0, 0), seg=1))
    b.add(X.slab("MAST HEAD", "body", rounded([(-.03 * s, -H), (D + .03 * s, -H), (D + .03 * s, H), (-.03 * s, H)], .02 * s, pick(3, 1, 1)), TOP, .004, .034 * s, 0))
    if X.near():
        for x in (a, c):
            b.add(*flat(X.pin("WHEEL PIN", (x, 0, zw), .200 * s, .050 * s, 1, 90)))
        b.add(tube("MAST HEAD", "body", [((a + c) / 2, -.17 * s, zw - .12 * s), ((a + c) / 2, .17 * s, zw - .12 * s)], .035 * s, pick(12, 6, 4)), rbox("MAST HEAD", "body", (.030 * s, .33 * s, .24 * s), (D * .5, 0, .15 * s), 0, 0))
        b.add(*(tube("ROPE GUARD", "blackpaint", [(x + d * (R + .035 * s) * math.cos(q), -.17 * s, zw + (R + .035 * s) * math.sin(q)), (x + d * (R + .035 * s) * math.cos(q), .17 * s, zw + (R + .035 * s) * math.sin(q))], .010 * s, 5) for x, d in ((c, 1),) for q in (.55,) if (R + .035 * s) * math.sin(q) < .1 * s))
    if jib:
        (x, y, z), r, u = JIB
        x, y, z = (x - BACK) * s, y * s, zw + z * s
        U, N = np.array([u[0], u[1], 0]), np.array([-u[1], u[0], 0])
        c0 = np.array([x, y, z])
        for e in BOTH:                                                # two flat arms from the cheek out to the wheel
            root = np.array([a + .30 * s, .15 * s, z - .10 * s]) + N * e * .045 * s
            root = root + U * 0
            q = c0 + N * e * .045 * s + U * .05 * s
            b.add(tube("HEAD JIB", "body", [tuple(root - [0, 0, .10 * s]), tuple(q)], .030 * s, pick(10, 5, 4)))
        if X.near():
            b.add(tube("WHEEL PIN", "castiron", [tuple(c0 - N * .085 * s), tuple(c0 + N * .085 * s)], .026 * s, pick(12, 6, 4)))
            b.add(*few(X.turned("LIMIT SWITCH", "signal", [(0, 0), (.03 * s, 0), (.03 * s, .06 * s), (0, .06 * s)], 12).moved(t=(a - .10 * s, .185 * s, zw - .05 * s))))
    b.boxes = [((c - a + .5 * s, .36 * s, .7 * s), ((a + c) / 2, 0, zw - .1 * s))]
    return b.done()


@drawn
def hook(v):
    """The auxiliary hook under its weight ball; 0 = the rope's end."""
    r = v.r
    n = pick(28, 14, 6)
    a = np.linspace(0, math.pi, pick(12, 7, 4))
    ball = [(max(r * math.sin(t), 0), -.75 * r - r * .9 * math.cos(t)) for t in a[::-1]]
    out = [revolve("HOOK WEIGHT", "signal", [(0, ball[0][1]), *ball[1:-1], (0, ball[-1][1])], n, "z"), tube("ROPE SOCKET", "steel", [(0, 0, -.02), (0, 0, .75 * r)], .22 * r, pick(10, 6, 4))]
    t = np.radians(np.linspace(90, -150, pick(18, 13, 5)))
    out.append(tube("HOOK SHANK", "forged", [(0, 0, -1.5 * r), (0, 0, -2.05 * r)], .20 * r, pick(12, 6, 4)))
    out.append(tube("HOOK", "forged", [(.42 * r * math.cos(q), 0, -2.42 * r + .42 * r * math.sin(q)) for q in t], .15 * r, pick(12, 6, 4)))
    if X.near():
        out.append(tube("HOOK LATCH", "zinc", [(.05 * r, 0, -2.05 * r), (-.36 * r, 0, -2.52 * r)], .035 * r, 5))
    return out


GEO = ("n", "ring", "wheelbase")
MODULES = (
    Shape("carrier_arms", "Carrier's arms", arms, asks=(*GEO, "part")), Shape("mast_carrier", "Mast's carrier", carrier, asks=GEO), Shape("mast_joint", "Mast's joint", joint, asks=("r",)),
    Shape("rig_hose", "Long hose", long, asks=("points", "r")), Shape("rig_rope", "Rope", rope, asks=("points", "r")), Shape("mast_box", "Box mast", box_mast, asks=("long", "sizes", "part")), Shape("mast_lattice", "Lattice mast", lattice_mast, asks=("long", "sizes", "part")), Shape("mast_foot", "Mast's ears", foot, asks=("r",)),
    Shape("rig_mast_head", "Mast's head", head, asks=("r", "sizes")), Shape("rig_hook", "Auxiliary hook", hook, asks=("r",)))
