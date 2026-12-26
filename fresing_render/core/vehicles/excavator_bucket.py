"""A digging bucket and the quick coupler as real ones are welded (task 0908b): ``machine_tools`` hands its "digging" and "hitch" over to these.

A tool's place: 0 = the pin at the stick's end, the link's pin at ``bits(s)["ear"]``; x on along the stick, the bucket opens towards -z. Read off a maker's
side view of a 1.0 m3 bucket on a 22 t machine.
"""
from __future__ import annotations

import math

import numpy as np

from . import excavator_kit as X
from .excavator_kit import BOTH, K, drawn, few, pick, tube
from .kit import SIDE, TOP, Model, rbox, rounded

# the bucket's back from its upper beam round to where the edge begins, and the line its cheeks end at
BACK = [(.262, .020), (.250, .30), (.262, .62), (.318, .820), (.450, .926), (.625, .936), (.848, .850), (.985, .705), (1.083, .544), (1.160, .345), (1.228, .146), (1.330, -.105)]
RIM = [(1.290, -.120), (1.171, -.190), (1.026, -.103), (.804, -.029), (.539, .012), (.262, .020)]
LIP = np.array([.377, -.926])                                        # which way the edge and its teeth look


def back(s, step=.05) -> np.ndarray:
    P = K.through(np.array(BACK[:-1]), step)
    return np.concatenate([P, [BACK[-1]]]) * s


def inside(s, n=9) -> list:
    """What it holds is heaped along: a few points round its back."""
    P = back(s, .2)
    return [tuple(q) for q in P[np.linspace(0, len(P) - 1, n).astype(int)]]


def edge(wear) -> str:
    return "ironwear" if wear == "new" else "steel"


def tooth(s, wear) -> list:
    """A tooth on its adapter, along +x from the edge at 0; z = away from the bucket's inside."""
    m, long = edge(wear), {"worn": .72}.get(wear, 1.0)
    if not X.near():
        return [rbox("BUCKET TOOTH", m, (.26 * s, .08 * s, .06 * s), (.10 * s, 0, .015 * s), 0, 0)]
    a = rounded(np.array([(-.150, .022), (-.120, .052), (.010, .066), (.085, .058), (.115, .034), (.115, -.012), (.085, -.040), (.010, -.050), (-.110, -.040), (-.130, -.016), (.0, -.016), (.0, .022)]) * s, [.0, .02 * s, .03 * s, .02 * s, .01 * s, .01 * s, .02 * s, .02 * s, .02 * s, .01 * s, .004, .004], pick(3, 1, 1))
    out = [X.slab("TOOTH ADAPTER", "ironwear", a, SIDE, -.038 * s, .038 * s, .010 * s, seg=pick(2, 1, 1))]
    rings = []
    for x, h, w, z in ((.046, .096, .104, .009), (.075, .098, .106, .009), (.130, .080, .096, .010), (.200, .052, .084, .013), (.262 * long, .028, .074, .016), (.290 * long, .010, .068, .017)):
        r = min(h, w) * .28
        o = rounded(np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]) * s, r * s, pick(4, 1, 1))
        rings.append(np.stack([np.full(len(o), x * s), o[:, 0], o[:, 1] + z * s], 1))
    out.append(K.loft("BUCKET TOOTH", m, rings, angle=50))
    out += few(tube("TOOTH PIN", "zinc", [(.080 * s, -.059 * s, .010 * s), (.080 * s, .059 * s, .010 * s)], .0125 * s, 12))
    for q in BOTH:                                                    # the rubber lock round its pin, the adapter's weld along the edge plate
        out += few(X.turned("TOOTH LOCK", "rubber", [(.0125 * s, -.004 * s), (.021 * s, -.004 * s), (.019 * s, .003 * s), (.0125 * s, .003 * s)] if q > 0 else [(.0125 * s, -.003 * s), (.019 * s, -.003 * s), (.021 * s, .004 * s), (.0125 * s, .004 * s)], 12).moved(t=(.080 * s, q * .0545 * s, .010 * s)))
        out += X.fillet([(-.140 * s, q * .038 * s, .030 * s), (-.09 * s, q * .038 * s, .030 * s), (-.005 * s, q * .038 * s, .030 * s)], (0, q, 0), (0, 0, 1), .011 * s, "blackweld")
        out += X.fillet([(-.125 * s, q * .038 * s, -.018 * s), (-.08 * s, q * .038 * s, -.018 * s), (-.045 * s, q * .038 * s, -.018 * s)], (0, q, 0), (0, 0, -1), .009 * s, "blackweld")
    return out


@drawn
def digging(v):
    W, s, wear = v.sizes
    k = .02 * s, .47 * s
    P = back(s, pick(.022, .09, .25) / s * max(s, .5))
    t, h, y0 = .020 * s, W / 2, .200 * s
    rim = np.array(RIM) * s
    cheek = np.concatenate([P[:-1], rim])
    if X.near():                                                      # a plate that stands over the back and the beam all round, so that its welds have a corner to lie in
        cheek = max((X.cross(cheek).offset(.011 * s, X.m3.JoinType.Round, 2.0, 24) + X.cross(beam(s)).offset(.011 * s, X.m3.JoinType.Round, 2.0, 24)).to_polygons(), key=len)
        cheek = X.lean(cheek, .0007 * s) if X.K.close() else cheek
    if not X.near():
        out = [X.slab("BUCKET", "body", np.concatenate([P, X.shifted(P, -.03 * s)[::-1]]), SIDE, -h, h, 0), *(X.slab("BUCKET CHEEK", "body", cheek, SIDE, *sorted((q * (h - t), q * (h - .001))), 0) for q in BOTH)]
        out += [X.slab("BUCKET EAR", "body", np.array([(-.09, -.09), (.30, .02), (.31, .80), (.02, .56), (-.06, .47)]) * s, SIDE, *sorted((q * y0, q * (y0 + .045 * s))), 0) for q in BOTH]
    else:
        far = (P - np.array([1.328, -.100]) * s) @ (LIP / np.linalg.norm(LIP))      # it ends where the edge plate begins
        wrap = X.lean(np.concatenate([P[far < -.21 * s], [[np.interp(-.195 * s, far, P[:, j]) for j in (0, 1)]]]))
        out = [X.slab("BUCKET", "bodywear", np.concatenate([wrap, X.shifted(wrap, -t)[::-1]]), SIDE, -h + .014 * s, h - .014 * s, 0)]
        for q in BOTH:
            y1 = q * (h - .012 * s)                                   # the cheek's outer face
            out.append(X.slab("BUCKET CHEEK", "body", cheek, SIDE, *sorted((q * (h - .036 * s), y1)), .003))
            out += X.bead(P[(P[:, 1] > .37 * s) & (P[:, 0] < 1.30 * s)], q * (h - .036 * s), 1, -q, .0095 * s) + X.bead(X.shifted(P, -t)[P[:, 1] > .06 * s], q * (h - .036 * s), -1, -q, .011 * s)
            R = np.concatenate([rim, X.shifted(rim, -.075 * s)[::-1]])      # its rim is doubled
            out.append(X.slab("CHEEK RIM", edge(wear) if wear == "worn" else "bodywear", R, SIDE, *sorted((q * (h - .014 * s), q * (h + .006 * s))), .004))
            out += X.round_weld(X.shifted(rim, -.075 * s)[:-1], y1, q, .012 * s, closed=False) if q < 0 else X.round_weld(X.shifted(rim, -.075 * s)[:-1], y1, q, .012 * s, closed=False)
            heel = X.lean(P[(P[:, 0] > .30 * s) & (P[:, 1] > .60 * s) & (P[:, 0] < 1.0 * s)])      # the plates that take the wear at its heel, three with a gap between
            d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(heel, axis=0), axis=1))])
            for i in range(3):
                e = np.linspace((i + .02) / 3 * d[-1], (i + .98) / 3 * d[-1] - .012 * s, pick(9, 4, 2))
                L = np.stack([np.interp(e, d, heel[:, j]) for j in (0, 1)], 1)
                H = np.concatenate([X.shifted(L, -.006 * s), X.shifted(L, -.135 * s)[::-1]])
                H = rounded(H, [.012 * s if j in (0, len(L) - 1, len(L), 2 * len(L) - 1) else 0 for j in range(len(H))], 2) if X.K.close() else H
                out.append(X.slab("WEAR PLATE", "ironwear" if wear == "worn" else "bodywear", H, SIDE, *sorted((y1 - q * .001, q * (h + .004 * s))), .003 if X.K.close() else 0, seg=1))
                out += X.round_weld(H, y1, q, .010 * s)
            for c, turn_ in (((1.085, .235), -62), ((.985, .43), -56)) if X.K.close() else ():      # two bars of hard blocks where the ground grinds along it
                a_ = math.radians(turn_)
                R_ = np.array([[math.cos(a_), -math.sin(a_)], [math.sin(a_), math.cos(a_)]])
                L_, w_ = .165 * s, .026 * s
                T_ = lambda pts: np.asarray(pts, float) @ R_.T + np.array(c) * s                  # noqa: E731,B023
                base = T_(rounded([(-L_ / 2, -w_), (L_ / 2, -w_), (L_ / 2, w_), (-L_ / 2, w_)], .004, 2))
                out.append(X.slab("WEAR BAR", "ironwear", base, SIDE, *sorted((y1 - q * .001, y1 + q * .007 * s)), 0))
                for i in range(5):
                    u0 = -L_ / 2 + (i + .05) * L_ / 5
                    out.append(X.slab("WEAR BAR", "ironwear", T_([(u0, -w_ * .92), (u0 + .9 * L_ / 5, -w_ * .92), (u0 + .9 * L_ / 5, w_ * .92), (u0, w_ * .92)]), SIDE, *sorted((y1 + q * .006 * s, y1 + q * .018 * s)), .0025, seg=1, both=False))
                out += X.round_weld(base, y1, q, .008 * s)
        if s > .5:                                                    # what it is and holds, on a plate behind the rim
            out += X.put(X.plate_sign(["FRESING", f"{W * s * s * .87:.2f} M3".replace("0.", ".", 1) if W * s * s < 1 else f"{W * s * s * .87:.1f} M3"], .13 * s, .085 * s, rows=2), (.80 * s, h - .0117 * s, .165 * s), (0, 1, 0), (-1.0, 0, .30))
    out += ears(W, s, k, y0, wear) if X.near() else []
    # its edge: a thick plate across, bevelled, with the adapters and teeth on it
    R = np.array([[LIP[0], 0, -LIP[1]], [0, 1.0, 0], [LIP[1], 0, LIP[0]]])     # x along the lip's way, z away from the inside
    at = np.array([1.328, 0, -.100]) * s
    b = np.array([(-.200, -.018), (-.045, -.018), (.012, .012), (.012, .030), (-.200, .030)]) * s
    out.append(X.slab("BUCKET EDGE", "ironwear" if wear == "new" else edge(wear), b, SIDE, -h - .004 * s, h + .004 * s, .003).moved(R, at))
    out += [p.moved(R, at) for p in X.fillet([(-.200 * s, y, .001 * s) for y in np.linspace(-h + .05 * s, h - .05 * s, 24)], (-1, 0, 0), (0, 0, 1), .016 * s) + X.fillet([(-.198 * s, y, -.0185 * s) for y in np.linspace(-h + .05 * s, h - .05 * s, 24)], (-1, 0, -.12), (1, 0, -.12), .010 * s)]
    n = max(1, min(max(3, round(W / (.25 * s))), int((W - .10 * s) / (.125 * s)) + 1))
    one = [p.moved(R, at) for p in tooth(s, wear)]
    ys = np.linspace(-h + .055 * s, h - .055 * s, n) if n > 1 else [0.0]
    out += [p.moved(t=(0, y, 0)) for y in ys for p in one]
    if X.near():
        for a, c in zip(ys[:-1], ys[1:]):                             # between the teeth the edge is shrouded
            if c - a > .19 * s:
                g = np.array([(-.085, -.018), (.030, .006), (.044, .022), (.030, .046), (-.085, .056), (-.085, .036), (.006, .036), (.006, -.002), (-.085, -.002)]) * s
                out.append(X.slab("EDGE SHROUD", "ironwear", g, SIDE, a + .062 * s, c - .062 * s, .004 if X.K.close() else 0).moved(R, at))
        for q in BOTH:                                                # the side cutters, two bolts each
            c = rounded(np.array([(1.375, -.170), (1.215, -.275), (1.075, -.185), (1.120, -.030), (1.215, .080), (1.290, .040)]) * s, np.array([.02, .03, .03, .06, .03, .03]) * s, pick(5, 2, 1))
            out.append(X.slab("SIDE CUTTER", edge(wear), c, SIDE, *sorted((q * (h + .005 * s), q * (h + .035 * s))), .007 * s))
            for x, z in ((1.150, -.075), (1.235, -.010)):
                out += X.screw((x * s, q * (h + .035 * s), z * s), (0, q, 0), .030 * s, "castiron") if X.K.close() else []
        Q = P[(P[:, 0] > .33 * s) & (P[:, 1] > .10 * s)]              # strips along its back
        m = max(3, round(W / (.32 * s)))
        for y in np.linspace(-h + .12 * W, h - .12 * W, m):
            o = np.concatenate([X.shifted(X.lean(Q), .001 * s), X.shifted(X.lean(Q), .020 * s)[::-1]])
            o[[0, -1]] = o[[0, -1]] + np.diff(o[:2], axis=0) * [[0], [.45]] - np.diff(o[-3:-1], axis=0) * [[0], [0]]      # its ends cut on the slant
            out.append(X.slab("WEAR STRIP", "bodywear", o, SIDE, y - .045 * s, y + .045 * s, .003 if X.K.close() else 0, seg=1))
        L = X.lean(Q)
        nrm = X.shifted(L, 1.0) - L
        nrm = np.stack([nrm[:, 0], 0 * nrm[:, 0], nrm[:, 1]], 1)
        for y in np.linspace(-h + .12 * W, h - .12 * W, m):           # with a weld along both edges
            for q in BOTH:
                out += X.fillet(np.stack([L[:, 0], np.full(len(L), y + q * .045 * s), L[:, 1]], 1), (0, q, 0), nrm, .011 * s)
        e = rounded(np.array([(.70, .915), (.72, 1.00), (.80, 1.00), (.84, .855)]) * s, np.array([0, .035, .035, 0]) * s, pick(6, 3, 1))
        out += few(X.slab("LIFTING EYE", "body", e, SIDE, -.014 * s, .014 * s, .004, holes=[X.circle(.768 * s, .962 * s, .020 * s, 18)]))
        g = X.lean(P[(P[:, 0] > .700 * s) & (P[:, 0] < .850 * s) & (P[:, 1] > .6 * s)])
        for q in BOTH:
            out += X.bead(g, q * .014 * s, -1 if (X.shifted(g, 1.0) - g)[0][1] < 0 else 1, q, .010 * s) if len(g) > 1 else []
    m = Model(out)
    m.boxes = [((1.05 * s, W, .95 * s), (.78 * s, 0, .43 * s))]
    return m


def beam(s) -> np.ndarray:
    """The box beam at the upper rim, running out onto the back."""
    return rounded(np.array([(.150, -.050), (.300, .002), (.300, .36), (.252, .36), (.205, .22), (.150, .10)]) * s, np.array([.03, 0, 0, 0, .25, .06]) * s, pick(8, 2, 1))


def ears(W, s, k, y0, wear) -> list:
    """Two thick plates from the pins down along the back, a box beam between them, a ring round every hole."""
    out, t = [], .042 * s
    o = np.array([(-.100, -.020), (-.040, -.098), (.060, -.092), (.240, .000), (.560, .008), (.600, .10), (.262, .16), (.250, .30), (.262, .62), (.318, .820), (.460, .930), (.560, .938), (.470, 1.0), (.330, .872), (.215, .690), (.085, .548), (-.035, .560), (-.064, .480), (-.050, .400), (-.060, .20)]) * s
    r = np.array([.07, .07, .06, .10, .02, .0, .05, .02, .02, .05, .0, .0, .03, .2, .2, .08, .05, .05, .10, .3]) * s
    del o, r                                                          # (drawn along the back's own line below, so that they stand on it)
    B = back(s, .10)
    B = B[B[:, 0] < .605 * s]
    front = np.array([(.262, .010), (.10, -.075), (.040, -.100), (-.050, -.092), (-.098, -.030), (-.090, .050), (-.058, .22), (-.055, .40), (-.062, .485), (-.030, .555), (.045, .563), (.120, .585), (.200, .690), (.262, .800), (.340, .895), (.440, .957), (.560, .972), (.605, .945)]) * s
    f = rounded(front, np.array([0, .10, .08, .06, .07, .10, .4, .10, .05, .06, .08, .10, .3, .3, .3, .02, 0, 0]) * s, pick(6, 3, 1))
    plate = np.concatenate([f, X.shifted(B, -pick(.004, .009, .02) * s)[::-1][:: pick(1, 3, 1)]])
    for q in BOTH:
        out.append(X.slab("BUCKET EAR", "body", plate, SIDE, *sorted((q * y0, q * (y0 + t))), .005 * s))
        out += X.bead(B[B[:, 1] > .352 * s], q * (y0 + t), 1, q, .015 * s) + X.bead(B[B[:, 1] > .352 * s], q * y0, 1, -q, .013 * s)
        g = beam(s)
        g = g[(g[:, 0] < .262 * s) & (g[:, 1] > -.03 * s) & (g[:, 1] < .358 * s)]
        g = g[np.argsort(-g[:, 1])]
        out += X.bead(g, q * (y0 + t), -1, q, .014 * s)
        out += few(X.nipple((-.099 * s, q * (y0 + t / 2), .02 * s), (-1, 0, 0)), X.nipple((-.066 * s, q * (y0 + t / 2), .455 * s), (-1, 0, 0)))
        for c, rr in (((0, 0), .092), (k, .080)):
            c = np.asarray(c)
            prof = [(0, y0 + t - .001), (rr * s, y0 + t - .001), (rr * s, y0 + t + .008 * s), ((rr - .007) * s, y0 + t + .015 * s), (0, y0 + t + .015 * s)]
            out += X.ring_weld((c[0], 0, c[1]), rr * s, q * (y0 + t), q, .009 * s)
            out.append(X.turned("BUCKET BOSS", "body", prof if q > 0 else [(a, -b) for a, b in prof[::-1]], pick(30, 12, 6)).moved(t=(c[0], 0, c[1])))
    out += X.pin("BUCKET PIN", (0, 0, 0), y0 + t + .034 * s, .045 * s, 1, 150) + X.pin("BUCKET PIN", (k[0], 0, k[1]), y0 + t + .034 * s, .040 * s, 1, 150)
    # the beam: a box from cheek to cheek at the upper rim
    h = W / 2
    out.append(X.slab("BUCKET BEAM", "body", beam(s), SIDE, -h + .030 * s, h - .030 * s, 0))
    g = X.K._ccw(beam(s))
    g = g[(g[:, 0] < .297 * s) | (g[:, 1] < 0)]
    for q in BOTH:                                                    # its weld against the cheeks, and a rib that carries it on both sides of the ears
        j = np.argsort(np.arctan2(g[:, 1] - .15 * s, g[:, 0] - .245 * s) % (2 * np.pi))
        out += X.bead(g[j], q * (h - .036 * s), -1, -q, .014 * s)
    return out


@drawn
def hitch(v, s, k, a):
    """The coupler on a digger's two pins; the tool's own hang ``a`` further on in its jaws."""
    y, t = .200 * s, .036 * s
    o = rounded([(-.085 * s, -.050 * s), (-.030 * s, -.090 * s), (.06 * s, -.095 * s), (a - .11 * s, -.115 * s), (a + .02 * s, -.125 * s), (a + .050 * s, -.080 * s), (a - .050 * s, -.066 * s), (a - .066 * s, 0), (a - .050 * s, .066 * s), (a + .06 * s, .08 * s),
                 (a + .06 * s, .20 * s), (a - .02 * s, .30 * s), (a - .050 * s, k[1] - .055 * s), (a - .050 * s, k[1] + .055 * s), (a + .05 * s, k[1] + .066 * s), (a + .03 * s, k[1] + .115 * s), (k[0] + .02 * s, k[1] + .090 * s), (k[0] - .075 * s, k[1] + .045 * s), (k[0] - .080 * s, k[1] - .040 * s), (-.075 * s, .10 * s)],
                np.array([.05, .05, .05, .05, .02, .02, .03, .05, .03, .02, .03, .05, .03, .03, .02, .03, .06, .05, .06, .10]) * s, pick(6, 3, 1))
    O, big = X.cross(o), 2 * s
    eyes = max((O ^ X.cross([(-big, -big), (a - .105 * s, -big), (a - .105 * s, big), (-big, big)])).to_polygons(), key=len)      # beside the stick's and the link's bosses
    jaws = max((O ^ X.cross([(.108 * s, -big), (big, -big), (big, big), (.108 * s, big)])).to_polygons(), key=len)              # between the tool's ears
    out = [X.slab("HITCH SIDE", "blackpaint", p, SIDE, *sorted((q * b, q * (b + e))), .004 * s) for q in BOTH for p, b, e in ((eyes, y - .001, .030 * s), (jaws, y - t - .002 * s, t))]
    if not X.near():
        return Model(out + [rbox("HITCH BODY", "blackpaint", (.12 * s, 2 * y - .02 * s, .13 * s), (a - .145 * s, 0, .22 * s), 0, 0)])
    for q in BOTH:
        for c, r in (((0, 0), .082), (k, .072)):
            w = y + .030 * s
            prof = [(0, w - .002), (r * s, w - .002), (r * s, w + .012 * s), ((r - .006) * s, w + .018 * s), (0, w + .018 * s)]
            out.append(X.turned("HITCH BOSS", "blackpaint", prof if q > 0 else [(i, -j) for i, j in prof[::-1]], pick(40, 18, 6)).moved(t=(c[0], 0, c[1])))
    out += X.pin("TOOL PIN", (0, 0, 0), y + .062 * s, .045 * s, 1, 150) + X.pin("TOOL PIN", (k[0], 0, k[1]), y + .062 * s, .040 * s, 1, 150)
    # the cast block between the sides, the cylinder that pushes the wedge under the tool's second pin
    b = rounded(np.array([(a - .215 * s, .130 * s), (a - .085 * s, .120 * s), (a - .070 * s, .250 * s), (a - .200 * s, .300 * s)]), .025 * s, pick(6, 3, 1))
    out.append(X.slab("HITCH BODY", "blackpaint", b, SIDE, -y + t - .003, y - t + .003, .006))
    if a > .30 * s:
        out.append(X.slab("HITCH FLOOR", "blackpaint", rounded(np.array([(.135 * s, -.098 * s), (a - .10 * s, -.110 * s), (a - .10 * s, -.085 * s), (.135 * s, -.073 * s)]), .004, 2), SIDE, -y + t - .002, y - t + .002, .003))
    z0, zt = .285 * s, k[1] - .100 * s
    out.append(X.turned("LOCK CYLINDER", "blackpaint", [(0, 0), (.048 * s, 0), (.048 * s, .035 * s), (.040 * s, .040 * s), (.040 * s, zt - z0), (0, zt - z0)], pick(24, 12, 5)).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (a - .135 * s, 0, z0)))
    w = rounded(np.array([(a - .165 * s, zt), (a + .030 * s, zt + .020 * s), (a + .022 * s, zt + .059 * s), (a - .165 * s, zt + .062 * s)]), .008 * s, 3)
    out.append(X.slab("LOCK WEDGE", "steel", w, SIDE, -.078 * s, .078 * s, .004))
    for q in BOTH:
        out += few(tube("HOSE", "hose", K.through([(a - .175 * s, q * .06 * s, z0 + .05 * s), (a - .235 * s, q * .10 * s, .33 * s), (a - .24 * s, q * .13 * s, .42 * s), (a - .20 * s, q * .15 * s, .50 * s)], .02), .009 * s + .002, 8))
    # a red catch that shows whether it is locked
    out += few(rbox("LOCK SIGN", "gasred", (.05 * s, .012 * s, .014 * s), (a - .10 * s, .09 * s, zt + .052 * s), .002, 1))
    return Model(out)


__all__ = ("BACK", "digging", "hitch", "inside", "TOP")
