"""The arms of a bent boom lift (task 0891d): the riser – one parallelogram, or two that fold on each other – that takes the boom's foot up and keeps it upright,
then the boom with its sections, the jib and the basket (``lift_turntable.front_end``). Numbers: ``lift_turntable.LOOKS``, sources in ``tasks/0891/REF-boom-lifts.md``."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move, Node, Put, Ram, Rig
from ..machine_frame import Arm, Shape
from . import lift_services as S, lift_turntable as T
from ._lift import BOTH, K, SIDE, drawn, rbox, rounded, slab, tube

ASKS = ("look", "ring", "arm", "wheelbase", "width", "top", "steer", "clear", "tyre_r", "tyre_w", "run")


def hull(rows, n=16):
    """The outline round circles [(x, z, r), …], as a plate is cut that holds several pins."""
    import math
    P = sorted({(round(x + r * math.cos(a), 5), round(z + r * math.sin(a), 5)) for x, z, r in rows for a in (2 * math.pi * k / n for k in range(n))})

    def half(Q):
        out = []
        for p in Q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 1e-12:
                out.pop()
            out.append(p)
        return out[:-1]
    return [*half(P), *half(P[::-1])]


def places(P) -> dict:
    """Where the riser's pins are with every joint at zero: "base" and "far" (arm, bar), "low" / "high" of two stages, "tower" = its first pin, "pivot", "foot"."""
    s = P.s
    a = s.arms
    if a["kind"] == "one":
        xa, za, xb, zb = a["pins"]
        A, B = (P.x(xa), P.z(za)), (P.x(xb), P.z(zb))
        t, b = (A[0] - a["L"], A[1]), (B[0] - a["L"], B[1])
        piv = (t[0] + a["piv"][0], t[1] + a["piv"][1])
        return {"base": (A, B), "tower": (t, b), "pivot": piv, "foot": (piv[0] + a["foot"][0], piv[1] + a["foot"][1])}
    x0, x1 = P.x(a["x0"]), P.x(a["x1"])
    l0, l1, h0, h1 = (P.z(z) for z in (*a["low"], *a["high"]))
    piv = (P.x(s.pivot[0]), P.z(s.pivot[1]))
    return {"base": ((x0, l0), (x0, l1)), "knee": ((x1, l0), (x1, l1), (x1, h1), (x1, h0)), "tower": ((x0, h0), (x0, h1)), "pivot": piv, "foot": (piv[0] + a["foot"][0], piv[1] + a["foot"][1])}


def of(at, *pts) -> tuple:
    """Points seen from ``at``, rounded: what a shape is told."""
    return tuple(round(c, 4) for p in pts for c in (p[0] - at[0], p[1] - at[1]))


def riser(P, base) -> tuple:
    """The riser's moving parts on the node ``base``: (nodes, puts, rams)."""
    s, a, q = P.s, P.s.arms, places(P)
    r = lambda c: tuple(round(e, 5) for e in c)                                                       # noqa: E731
    at = lambda p, y=0.0: r((p[0], y, p[1]))                                                                            # noqa: E731
    arm, bar = {"high": a["h"], "wide": a["w"]}, {"high": .055, "wide": a["bar_w"]}
    e = round(a["h"] / 2 + .036, 4)
    rr = .034 if a["kind"] == "two" else .028
    if a["kind"] == "one":
        A, B = q["base"]
        t, b = q["tower"]
        turn = lambda p, at: -p["riser"]                                                               # noqa: E731
        nodes = [Node("riser", "Lower arm", base, at(A), "y", turn), Node("riser_bar", "Lower arm's link", base, at(B), "y", turn), Node("lift_tower", "Head of the lower arm", "riser", at(t), "y", lambda p, at: p["riser"])]
        L = a["L"]
        d = .95
        puts = [Put("lift_riser", {"long": L, **arm, "back": round(L - d, 4), "up": -e, "r": rr, "sizes": (0.0, round(a["h"] / 2 + .042, 4), .12, ONE[5])}, "riser", at(t, a["y"]), "arm"), Put("lift_riser", {"long": L, **bar, "back": 0.0, "up": 0.0, "r": 0.0, "sizes": ()}, "riser_bar", at(b, a["bar"]), "arm")]
        rams = [Ram("riser", "Lifting cylinder of the lower arm", (base, r((A[0] - .16, a["y"], foot_z(P)))), ("riser", r((A[0] - d, a["y"], A[1] - e))), rr)]
    else:
        (A, B), (k0, k1, k2, k3), (t, b) = q["base"], q["knee"], q["tower"]
        up, down = (lambda p, at: p["riser"]), (lambda p, at: -p["riser"])
        nodes = [Node("riser", "Lower arm", base, at(A), "y", up), Node("riser_bar", "Lower arm's link", base, at(B), "y", up), Node("knee", "Knuckle between the arms", "riser", at(k0), "y", down),
                 Node("riser_2", "Middle arm", "knee", at(k3), "y", down), Node("riser_2_bar", "Middle arm's link", "knee", at(k2), "y", down), Node("lift_tower", "Head of the middle arm", "riser_2", at(t), "y", up)]
        L = round(k0[0] - A[0], 4)
        d1, d2 = a["d"]
        off = (round(S.side_of(s) - a["bar"], 4), 0.0, OFF)                   # its pipes: beside it, on its inner side
        puts = [Put("lift_riser", {"long": L, **arm, "back": round(L - d1, 4), "up": e, "r": rr, "sizes": ()}, "riser", at(A, a["y"]), "arm"), Put("lift_riser", {"long": L, **bar, "back": 0.0, "up": 0.0, "r": 0.0, "sizes": off}, "riser_bar", at(B, a["bar"]), "arm"),
                Put("lift_riser", {"long": L, **arm, "back": round(L - d2, 4), "up": -e, "r": rr, "sizes": ()}, "riser_2", at(t, a["y"]), "arm"), Put("lift_riser", {"long": L, **bar, "back": 0.0, "up": 0.0, "r": 0.0, "sizes": off}, "riser_2_bar", at(b, a["bar"]), "arm"),
                Put("lift_knee", {"sizes": of(k0, k1, k2, k3), "look": P.name}, "knee", at(k0), "arm")]
        rams = [Ram("riser", "Lifting cylinder of the lower arms", ("riser", r((k0[0] - d1, a["y"], k0[1] + e))), ("riser_2", r((k0[0] - d2, a["y"], k3[1] - e))), rr)]
    puts.append(Put("lift_tower", {"sizes": of(t, b, q["pivot"], q["foot"]), "look": P.name, "r": T.ram_r(s)}, "lift_tower", at(t), "arm"))
    return nodes, puts, rams


OFF = .20                                 # a bundle over a joint begins and ends so far from its pins


ONE = (.23, -.20, 0.0, -.2, 1.08, .24)          # a single riser's bundle over its lower pin: its fittings from that pin, how it leaves them, how long it is, where the arm's pipes begin


def over_weight(P, x) -> float:
    """How high the counterweight between the hoods is at ``x``; 0 = it is not there."""
    a, b, _z, z = P.s.weight
    return P.z(z) if P.x(a) - .05 < x < P.x(b) + .05 else 0.0


def way_up(P, zr) -> dict:
    """The oil's way up the riser, its places with every joint at zero: "root" on the turntable, "first" / "second" = the two ends of the pipes along each arm, "in" and "out" on the riser's head, "back"
    = as "out", on the right, for the cylinder in the boom."""
    s, a, q = P.s, P.s.arms, places(P)
    piv, foot, r = q["pivot"], q["foot"], lambda x, z: (round(x, 4), S.side_of(s), round(z, 4))                                              # noqa: E731
    if a["kind"] == "one":
        A, t, up = q["base"][0], q["tower"][0], a["h"] / 2 + .042
        return {"root": r(A[0] + ONE[0], A[1] + ONE[1]), "first": (r(A[0] - ONE[5], A[1] + up), r(t[0] + .12, A[1] + up)), "in": r(t[0] - .02, t[1] + .28), "out": r(piv[0] + .01, piv[1] - .12), "back": (round(piv[0] + .01, 4), -round(a["tb"] + .058, 4), round(piv[1] - .12, 4))}
    B, k1, k2, b = q["base"][1], q["knee"][1], q["knee"][2], q["tower"][1]
    return {"root": r(B[0] + .02, max(zr + .14, over_weight(P, B[0]) + .055)), "first": (r(B[0] + OFF, B[1]), r(k1[0] - OFF, B[1])), "second": (r(b[0] + OFF, b[1]), r(k2[0] - OFF, b[1])), "in": r(foot[0] + a["inlet"][0], foot[1] + a["inlet"][1]), "out": r(b[0] - .06, piv[1] + .005), "back": (round(piv[0] - .01, 4), -S.side_of(s), round(piv[1] - .17, 4))}


def lines_up(P, base, zr) -> list:
    """The bundles over the riser's joints."""
    W, two = way_up(P, zr), P.s.arms["kind"] == "two"
    tie = lambda i, name, on, a, da, b, db, slack=1.06 if two else ONE[4]: S.tied(i, name, on, a, da, b, db, .008, slack)                                # noqa: E731
    f0, f1 = W["first"]
    if not two:
        return [tie("riser_hose", "Hoses to the lower arm", base, (base, W["root"]), (ONE[2], 0, 1), ("riser", f0), (1, 0, ONE[3])), tie("tower_hose", "Hoses to the riser's head", "riser", ("riser", f1), (-1, 0, .15), ("lift_tower", W["in"]), (-.3, 0, -1), 1.0)]
    s0, s1 = W["second"]
    return [tie("riser_hose", "Hoses to the lower arm", base, (base, W["root"]), (-.4, 0, 1), ("riser_bar", f0), (-1, 0, 0)), tie("knee_hose", "Hoses over the knuckle", "riser_bar", ("riser_bar", f1), (1, 0, 0), ("riser_2_bar", s1), (1, 0, 0)),
            tie("tower_hose", "Hoses to the riser's head", "riser_2_bar", ("riser_2_bar", s0), (-1, 0, 0), ("lift_tower", W["in"]), (-1, 0, .1), 1.12)]


def foot_z(P):
    return round(P.z(P.s.skirt[0]) + .16, 4)


def rig(v, base) -> Rig:
    P = T.stood(v)
    s = P.s
    q = places(P)
    nodes, puts, rams = riser(P, base)
    pin = (round(q["pivot"][0], 5), 0.0, round(q["pivot"][1], 5))
    n2, p2, last, tip = T.sections(s, P.name, pin, "lift_tower", lambda p, at: p["raise"], lambda p: p["extend"])
    along, down = T.lift_pin(s)
    rams.append(Ram("raise", "Lifting cylinder of the boom", ("lift_tower", (q["foot"][0], 0.0, q["foot"][1])), ("boom", (pin[0] + along, 0.0, pin[2] - down)), T.ram_r(s)))
    rams.append(T.push(s, pin))
    p3, lines = S.tracks(s, pin)
    a, W, G = s.arms, way_up(P, v.ring[2]), S.layout(s)["root"]
    lines += [*lines_up(P, base, v.ring[2]), S.tied("boom_hose", "Hoses to the boom", "lift_tower", ("lift_tower", W["out"]), (-.2, 0, 1), ("boom", (pin[0] + G[0], G[1], pin[2] + s.u)), (-1, 0, 0), .008, 1.08), *T.push_hose(s, "lift_tower", pin, W["back"])]
    lo = a.get("lo", 0.0)
    moves = [Move("riser", "Lower arm at" if a["kind"] == "one" else "Lower arms at", lo, a["hi"], "°", .5, lo), Move("raise", "Boom at", P.low, s.most, "°", .5, P.stow), Move("extend", "Boom out", 0.0, s.out, "m", .05)]
    out = Rig(moves, [*nodes, *n2], [*puts, *p2, *p3, *T.steering(v)], rams, lines, None, [*(("boom", (pin[0] - s.back, 0.0, pin[2] + s.u + e * s.h / 2)) for e in (1, -1)), *([("riser_2", (q["knee"][3][0], a["y"], q["knee"][3][1] + a["h"] / 2 + .01)), ("knee", (q["knee"][0][0] + .11, a["y"], q["knee"][0][1]))] if a["kind"] == "two" else [])])
    return out.add(T.front_end(s, P.name, last, tip, lambda p: p["raise"], T.level_at(s, tip), P.low, s.most))


def poses(v, pose):
    P = T.stood(v)
    if T.in_itself(kept(v), pose, T.boxes(P)):
        return [("The basket would stand in the machine's own hoods: raise the boom or slide it out", ("to_raise", "to_extend", "to_jib", "to_turn"))]
    if T.on_its_chassis(kept(v), v, pose):
        return [("The boom's end would stand in the chassis or a wheel: raise the boom before it turns", ("to_raise", "to_slew", "to_riser"))]
    return []


_KEPT: dict = {}


def kept(v):
    k = v.key()
    if k not in _KEPT:
        while len(_KEPT) > 40:
            _KEPT.pop(next(iter(_KEPT)))
        _KEPT[k] = rig(v, "body")
    return _KEPT[k]


# --------------------------------------------------------------------------------------------- its shapes
@drawn("arm")
def arm(m, v):
    """One bar of the riser from its rear pin at 0 to the one at ``long``, ``wide`` thick; a cylinder's ears at ``back`` along it, ``up`` over its middle."""
    L, h, w = v.long, v.high, v.wide
    if m.light:
        m.add(rbox("RISER BOOM", "body", (L + h, w, h), (L / 2, 0, 0), 0, 0))
        m.box(0, L, w / 2, -h / 2, h / 2)
        return
    e = h * .50
    o, soft = [(-e, -h / 2), (L + e, -h / 2), (L + e, h / 2), (-e, h / 2)], h * .46
    if w < .08 and len(v.sizes):                                           # a narrow one's hoses run over its front pin, and folded that is the machine's highest: lower there
        o, soft = [(-e, -h / 2), (L + e, -h / 2), (L + e, h * .32), (L - .03, h * .32), (L - .16, h / 2), (-e, h / 2)], [h * .46, h * .30, h * .30, .05, .05, h * .46]
    m.add(slab("RISER BOOM", "body", rounded(o, soft, 8 if m.close else 4), SIDE, -w / 2, w / 2, min(.012, w * .2)))
    m.box(0, L, w / 2, -h / 2, h / 2)
    if v.r:
        g = 1 if v.up > 0 else -1
        from ._tele import ears
        ears(m, v.back, v.up, v.r * 1.12 + .010, .012, .040, .016, g * (h / 2 - .008), "body", wide=.085, name="RISER EAR", up=g)
    if len(v.sizes) and m.near:                                                # the pipes along it, from bundle to bundle
        y, z, d, c = v.sizes if len(v.sizes) == 4 else (*v.sizes, v.sizes[2])
        if z:                                                                # on top of the arm
            S.pair(m, [(d, 0, z), (L - c, 0, z)], pitch=.018)
            S.union(m, (d - .011, 0, z), (1, 0, 0), pitch=.018)
            S.union(m, (L - c + .011, 0, z), (1, 0, 0), pitch=.018)
            for x in np.linspace(d + .06, L - c - .06, max(3, round((L - c - d) / .55) + 1)):
                S.saddle(m, x, 0, z, .046, (0, 0, h / 2 - z), .026)
        else:
            S.under_bar(m, d, L - d, (1 if y > 0 else -1) * w / 2, y, 0.0)


def pins(m, rows, y0, y1, name="RISER PIN"):
    for x, z, r in rows:
        m.add(tube(name, "castiron", [(x, y0 - .014, z), (x, y1 + .014, z)], r, 16 if m.close else 8))
        if m.close:
            for y, g in ((y0, -1), (y1, 1)):
                m.add(K.pin((x, y + g * .010, z), (x, y + g * .012, z), r, cap=1.45))


@drawn("arm")
def knee(m, v):
    """The knuckle between the two parallelograms: two plates that hold four pins, a web across their front; 0 = the lowest pin."""
    a, S = T.LOOKS[v.look].arms, v.sizes
    P = [(0.0, 0.0), *zip(S[::2], S[1::2])]
    o = hull([(x, z, .085) for x, z in P] + [(P[0][0] + .055, P[0][1] + .02, .06), (P[-1][0] + .055, P[-1][1] - .02, .06)], 20 if m.near else 8)
    y0, y1 = a["p0"], a["p1"]
    top = P[-1][1]
    hole = [T.circle(.03, (P[1][1] + P[2][1]) / 2, .055, 20)] if m.near else []
    for y in (y0, y1):
        m.add(slab("KNUCKLE LINK", "body", o, SIDE, y - .008, y + .008, .003, holes=hole))
    m.add(rbox("KNUCKLE LINK WEB", "body", (.014, y1 - y0, top - .02), (.104, (y0 + y1) / 2, top / 2), .003, 1))
    pins(m, [(*P[0], .024), (*P[1], .016), (*P[2], .016), (*P[3], .024)], y0, y1)
    m.box(-.08, .11, (y1 - y0) / 2, -.08, top + .08, (y0 + y1) / 2)


@drawn("arm")
def tower(m, v):
    """The head of the riser that stays upright: two plates on the arms' pins (0 = the first), beside them two that hold the boom's pin and the foot of its cylinder."""
    s = T.LOOKS[v.look]
    a = s.arms
    b, piv, foot = (v.sizes[k:k + 2] for k in (0, 2, 4))
    y0, y1, tb = a["p0"], a["p1"], a["tb"]
    n = 20 if m.near else 8
    k = .80 if s.axles == "narrow" else 1.0
    o = hull([(0, 0, .080 * k), (*b, .070 * k), (-.075 * k, 0, .045), (b[0] - .075 * k, b[1], .045)], n)
    for y in (y0, y1):
        m.add(slab("RISER HEAD LINK", "body", o, SIDE, y - .008, y + .008, .003))
    top = max(piv[1] + .085 * k, .02)
    o2 = hull([(*piv, .085 * k), (*foot, .060 * k), (-.075 * k, min(0.0, piv[1]), .045), (foot[0] - .12 * k, foot[1] + .03, .045)], n)
    for g in BOTH:
        m.add(slab("RISER HEAD EAR", "body", o2, SIDE, g * tb - .008, g * tb + .008, .003))
    x = -.120 * k
    lo, hi = (min(b[1], foot[1] * .5 + b[1] * .5) - .03, .03) if a["kind"] == "one" else (min(b[1], piv[1]) - .05, max(b[1], piv[1]) + .01)      # (low: over it goes the boom's bundle, under it the riser's)
    m.add(rbox("RISER HEAD WEB", "body", (.014, y1 - tb, hi - lo), (x, (y1 + tb) / 2, (hi + lo) / 2), .003, 1))
    m.add(rbox("RISER HEAD WEB", "body", (.014, 2 * tb, max(.07, abs(foot[1] - piv[1]) * .22)), (foot[0] - .13 * k, 0, foot[1] + .02), .003, 1))
    if a["kind"] == "one":                                                    # its boom's pin stands well over the arm
        m.add(tube("RISER HEAD CROSS", "body", [(0, tb, 0), (0, y0, 0)], .030, 14 if m.near else 6))
    pins(m, [(0, 0, .024 * k), (*b, .016)], y0, y1)
    pins(m, [(*piv, max(.055, .15 * (s.h / .40) ** .5 * .62) * .40), (*foot, .022)], -tb, tb, "RISER HEAD PIN")
    m.box(-.1, .1, (y1 + tb) / 2, min(foot[1], b[1]), top, (y1 - tb) / 2)
    if m.near:                                                               # its fittings: the riser's hoses end, the boom's begin; two pipes between them
        one = a["kind"] == "one"
        i, u = ((-.02, .28), (piv[0] + .01, piv[1] - .12)) if one else ((foot[0] + a["inlet"][0], foot[1] + a["inlet"][1]), (b[0] - .06, piv[1] + .005))
        ys = S.side_of(s)
        S.port(m, (i[0], ys, i[1]), (0, 0, 1) if one else (1, 0, 0), tb + .008, pitch=.018)
        S.port(m, (u[0], ys, u[1]), (0, 0, 1), tb + .008, pitch=.018)
        if one:
            S.pair(m, [(i[0], ys, i[1] + .012), (u[0], ys, u[1] - .012)], pitch=.018)
        else:                                                                # close along the plate, behind the bundle that swings over them
            yi = tb + .008 + .0060
            for e in BOTH:
                m.add(S.run([(i[0] + .012, ys + e * .009, i[1]), (i[0] + .045 + e * .007, ys + e * .009, i[1]), (i[0] + .045 + e * .007, yi, i[1]), (i[0] + .045 + e * .007, yi, i[1] + .05), (u[0] + e * .007, yi, u[1] - .105), (u[0] + e * .007, yi, u[1] - .055), (u[0], ys + e * .009, u[1] - .035), (u[0], ys + e * .009, u[1] - .012)], .0052, bend=.012))
            u = (piv[0] - .01, piv[1] - .17)
        yb, zb = -(tb + .058) if one else -ys, u[1] - .060                   # on its right those to the cylinder in the boom; their pipes come through both plates
        S.port(m, (u[0], yb, u[1]), (0, 0, 1), -(tb + .008), .007, pitch=2.25 * .007)
        for e in BOTH:
            m.add(S.run([(u[0], yb + e * .008, u[1] - .012), (u[0], yb + e * .008, zb + e * .009), (u[0], tb + .010, zb + e * .009)], .006, bend=.02))


def base(m, v, P):
    """What holds the riser on the turntable: two plates with its first pins, or – on the narrow one – a mast at the front that also has its cylinder's foot."""
    s, a, q = P.s, P.s.arms, places(P)
    z0 = v.ring[2] + .02
    A, B = q["base"]
    y0, y1 = a["p0"], a["p1"]
    n = 20 if m.near else 8
    if a["kind"] == "one":
        F = (A[0] - .16, foot_z(P))
        o = hull([(*A, .075), (*B, .065), (B[0] + .25, z0 + .05, .04), (F[0] - .02, z0 + .05, .04), (*F, .055), (A[0] + .07, A[1] - .02, .05)], n)
        for y in (y0, y1):
            m.add(slab("RISER MAST EAR", "body", o, SIDE, y - .009, y + .009, .003))
        m.add(rbox("RISER MAST WEB", "body", (.014, y1 - y0, (A[1] - z0) * .8), (A[0] + .125, (y0 + y1) / 2, z0 + (A[1] - z0) * .45), .003, 1))
        pins(m, [(*A, .020), (*B, .014), (*F, .016)], y0, y1)
        m.box(F[0] - .05, A[0] + .12, (y1 - y0) / 2, z0, A[1] + .07, (y0 + y1) / 2)
        if m.near:
            root = way_up(P, v.ring[2])["root"]                                 # on the front of the mast's web
            xw = A[0] + .130
            m.add(rbox("UNION BRACKET", "zinc", (root[0] + .020 - xw, .060, .008), ((root[0] + .020 + xw) / 2, root[1], root[2]), .002, 1))
            S.union(m, root, (0, 0, 1), .008, pitch=.018)
            S.pair(m, [(root[0], root[1], root[2] - .012), (root[0], root[1], z0 + .10), (root[0] - .06, root[1], z0 + .008)], bend=.03, pitch=.018)
        return
    o = hull([(*A, .075), (*B, .065), (A[0] - .16, z0 + .03, .03), (A[0] + .22, z0 + .03, .03)], n)
    for y in (y0, y1):
        m.add(slab("RISER EAR", "body", o, SIDE, y - .009, y + .009, .003))
    m.add(rbox("RISER EAR WEB", "body", (.014, y1 - y0, .10), (A[0] - .13, (y0 + y1) / 2, z0 + .06), .003, 1))
    pins(m, [(*A, .024), (*B, .016)], y0, y1)
    if m.near:
        root = way_up(P, v.ring[2])["root"]
        zv, xv = max(P.z(s.skirt[0]), v.ring[2] + .04) + .06, P.x(s.ring) - .13
        zo = max(zv - .03, over_weight(P, root[0]) + .014)                       # over the counterweight
        S.port(m, root, (0, 0, 1), y0 - .009, pitch=.018)
        yv = P.y(s.slot[0]) + .16                                             # from the valve block between the hoods
        S.pair(m, [(xv, yv, zv), (xv + .08, yv, zv), (xv + .16, root[1], zo), (root[0], root[1], zo), (root[0], root[1], root[2] - .012)] if root[0] > xv + .2 else [(xv - .34, yv, zv), (root[0] + .12, yv + .02, zo), (root[0], root[1], zo), (root[0], root[1], root[2] - .012)], bend=.05, pitch=.018)


MOVES = (Move("riser", "Lower arms at", -14.0, 76.0, "°", .5), Move("raise", "Boom at", -43.0, 76.0, "°", .5), Move("extend", "Boom out", 0.0, 24.0, "m", .05), T.JIB, T.TURN)
MODULES = (
    Arm("lift_bent", "Bent boom", None, asks=ASKS, rig=rig, moves=MOVES, head="deck", gives=("lifts_people",), high=lambda v: v.top, poses=poses,
        stands={"half": {"riser": .6, "raise": .35, "extend": .4, "jib": .45}, "up": {"riser": 1.0, "raise": 1.0, "extend": 1.0, "jib": 1.0}, "out": {"riser": 1.0, "raise": .15, "extend": 1.0, "jib": .42}}),
    Shape("lift_riser", "Riser arm", arm, asks=("long", "high", "wide", "back", "up", "r", "sizes")), Shape("lift_knee", "Riser's knuckle", knee, asks=("sizes", "look")), Shape("lift_tower", "Riser's head", tower, asks=("sizes", "look", "r")))
