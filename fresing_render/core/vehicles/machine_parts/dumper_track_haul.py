"""The great dumper on tracks (task 0891f, round 2): a cab beside the engine over the front of the tracks, behind them a bed that tips to the back.

Read off the drawing of a 10-tonner (tasks/0891/REF-dumpers.md): metres from the track's front wheel, over the ground; ``k`` = this one's size against it.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, cross, m3, prism, rbox, solid
from . import dumper_forms as D
from ._kit import Arm, Bench, Body, Move, Node, Put, Ram, Rig, Shape
from .bodies import SIZES

HINGE, FOOT, EYE, APART = (-3.7715, 1.2355), (-2.880, .960), (-1.472, 1.190), .44      # what the bed tips about; the lifting cylinders' pins, half their distance
WIDE, INNER = 1.390, .690                                             # half the chassis over the tracks, between them
# the chassis from the side over the tracks: its nose, the arch round the track's front, the shelf over it
NOSE = ((1.461, 1.224), (1.461, .984), (1.403, .930), (.660, .660), (.648, .873), (.583, 1.012), (.500, 1.075), (.400, 1.102), (-1.037, 1.102), (-1.037, 1.224))


def at(k, pts):
    return np.asarray(pts, float) * k


def soft(P, r, n=6):
    return rounded(P, r, pick(n, 2, 1)) if X.near() else np.asarray(P, float)


def lamps(b, k, x, y, z, s, side):
    """A pair of round lamps in a dark face and the turn lamp at its outer end."""
    b.add(X.slab("LAMP FACE", "blackpaint", soft([(y - .20 * k, z - .062 * k), (y + .20 * k, z - .062 * k), (y + .20 * k, z + .062 * k), (y - .20 * k, z + .062 * k)], .03 * k, 5), FRONT, x - .02, x + .006, pick(.005, 0, 0), seg=1))
    if X.near():
        for i, (nm, lamp) in enumerate((("dipped", "dipped"), ("main", "main"))):
            D.round_lamp(b, "HEAD LAMP", f"{nm}.{side}", lamp, (x + .008, y + s * (.03 - .11 * i) * k, z), (1, 0, 0), .043 * k)
        b.lamp("TURN LAMP", f"indicator_front.{side}", "indicator", (.012, .05 * k, .080 * k), (x + .008, y + s * .145 * k, z), (1, 0, 0), .004, "lens_amber", function="left" if s > 0 else "right")


@drawn
def haul(v):
    b, near = Bench(v), X.near()
    k = dict(v.n)["k"]
    S = lambda n, m, P, y0, y1, r=.006, seg=1, **more: X.slab(n, m, K._ccw(at(k, P)), SIDE, *sorted((y0 * k, y1 * k)), pick(r, 0, 0), seg=seg, **more)      # noqa: E731
    # ---- the chassis: the nose across the whole width, its shelf over the tracks, the frame between them
    P = at(k, NOSE)
    M = prism(cross(K._ccw(soft(P, np.array([.02, .04, .05, .02, .05, .12, .10, .02, 0, 0]) * k))), SIDE, -WIDE * k, WIDE * k)
    M = M - prism(cross(at(k, [(-INNER + .02, -1), (INNER - .02, -1), (INNER - .02, .760), (-INNER + .02, .760)])), FRONT, 0, 3 * k)      # its middle is higher
    M = M - prism(cross(at(k, [(-INNER, 1.0), (INNER, 1.0), (INNER, 1.13), (-INNER, 1.13)])), FRONT, -3 * k, .40 * k)
    if near:                                                          # a step let into its left side, a slot in its face
        M = M - D.cut(D.window(at(k, [(.780, .950), (1.130, .950), (1.130, 1.115), (.780, 1.115)]), .035 * k), SIDE, 1.27 * k, 3 * k)
        M = M - D.cut(D.window(at(k, [(-.52, .985), (.52, .985), (.52, 1.050), (-.52, 1.050)]), .02 * k), FRONT, 1.44 * k, 3 * k)
        b.add(rbox("STEP TREAD", "blackpaint", (.33 * k, .115 * k, .012), (.955 * k, 1.332 * k, .958 * k), 0, 0), rbox("CHASSIS SLOT", "dark", (.004, 1.02 * k, .06 * k), (1.442 * k, 0, 1.018 * k), 0, 0))
        b.add(X.slab("TOW EYE", "castiron", K.circle(1.040 * k, .745 * k, .052 * k, pick(24, 10, 5)), SIDE, .60 * k, .63 * k, pick(.006, 0, 0), seg=1, holes=[K.circle(1.040 * k, .745 * k, .026 * k, 16)] if K.close() else ()), S("TOW EYE", "castiron", [(1.00, .755), (1.08, .755), (1.10, .86), (.98, .86)], .60, .63, 0))
    b.add(solid("CHASSIS", "greypaint", M, 30))
    F = prism(cross(K._ccw(soft(at(k, [(.62, .660), (.62, 1.110), (-3.62, 1.117), (-3.75, 1.060), (-3.75, .800), (-3.40, .660)]), .03 * k, 3))), SIDE, (-INNER + .05) * k, (INNER - .05) * k)
    for s in BOTH if near else ():                                    # the slots the lifting cylinders lie in
        F = F - m3.Manifold.cube((1.82 * k, .27 * k, .60 * k), True).translate((-2.15 * k, s * APART * k, 1.12 * k))
    b.add(solid("CHASSIS", "greypaint", F, 30))
    # ---- the hinge at its end, the feet of the lifting cylinders let into the frame's top
    for s in BOTH:
        y = s * .50
        b.add(S("HINGE POST", "greypaint", soft([(-3.27, 1.10), (-3.70, 1.302), (-3.80, 1.302), (-3.842, 1.235), (-3.800, 1.100), (-3.60, .90)], .04, 5), y - .045, y + .045))
        if near:
            b.add(*X.flat(X.pin("BED PIN", (HINGE[0] * k, y * k, HINGE[1] * k), .16 * k, .040 * k, s, 60, side=(s,))))
            for q in BOTH:
                b.add(S("CYLINDER FOOT", "greypaint", soft([(FOOT[0] - .09, .90), (FOOT[0] + .09, .90), (FOOT[0] + .05, .96 + .05), (FOOT[0] - .05, .96 + .05)], .03, 4), s * APART + q * .12 - .014, s * APART + q * .12 + .014, 0))
            b.add(*(tube("CYLINDER PIN", "castiron", [(FOOT[0] * k, (s * APART - .14) * k, FOOT[1] * k), (FOOT[0] * k, (s * APART + .14) * k, FOOT[1] * k)], .032 * k, pick(16, 7, 4)),))
        # what joins it to the tracks' frames
        for x in (-.95, -2.60):
            b.add(rbox("TRACK ARM", "greypaint", (.34 * k, .42 * k, .22 * k), (x * k, s * .84 * k, .735 * k), pick(.012, 0, 0), 1))
        if near:                                                      # the rear lamps low on the frame's end
            b.add(rbox("REAR LAMP BOX", "blackpaint", (.05 * k, .40 * k, .11 * k), (-3.765 * k, s * .40 * k, .93 * k), .008 if K.close() else 0, 1))
            for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{nm}.{'L' if s > 0 else 'R'}", fn, (.014, .10 * k, .075 * k), (-3.795 * k, s * (.28 + .12 * i) * k, .93 * k), (-1, 0, 0), .005, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
    # ---- the engine's hood: beside the cab from its front to the bed, and across behind the cab
    zb, zt = 1.236, 2.395
    ya, yb = -1.400, -.262
    side = at(k, [(-1.012, zb), (1.400, zb), (1.415, 1.880), (1.220, 2.330), (1.120, zt), (-1.012, zt)])
    skin = D.curved(side, np.array([.02, .05, .30, .10, .10, .06]) * k, SIDE, ya * k, yb * k, .050 * k)
    back = D.curved(at(k, [(-1.012, zb), (-.318, zb), (-.318, zt), (-1.012, zt)]), np.array([.02, .02, .05, .06]) * k, SIDE, (yb - .20) * k, (WIDE - .005) * k, .045 * k)
    if near:
        gy = ((ya + yb) / 2 - .47, (ya + yb) / 2 + .47)
        G = D.cut(D.window([(gy[0] * k, 1.60 * k), (gy[1] * k, 1.60 * k), (gy[1] * k, 1.930 * k), (gy[0] * k, 1.930 * k)], .05 * k), FRONT, 1.30 * k, 3 * k)
        slots = []
        for s, y, x0, x1 in ((-1, ya, -.90, -.36), (-1, ya, -.10, .52), (1, WIDE - .005, -.955, -.70)):
            for i in range(6):
                z = 1.60 + .085 * i
                slots.append(D.cut(D.window(at(k, [(x0, z), (x1, z), (x1, z + .045), (x0, z + .045)]), .012 * k), SIDE, (y - s * .05) * k, (y + s * .5) * k))
        C = m3.Manifold.batch_boolean(slots, m3.OpType.Add)
        inner = D.curved(side + (np.array([(.012, .012), (-.012, .012), (-.012, 0), (-.012, -.008), (-.006, -.012), (.012, -.012)])), np.array([.02, .04, .29, .09, .09, .05]) * k, SIDE, ya * k + .012, yb * k - .012, .04 * k)
        inner2 = D.curved(at(k, [(-1.0, zb + .012), (-.33, zb + .012), (-.33, zt - .012), (-1.0, zt - .012)]), .04 * k, SIDE, 0, (WIDE - .017) * k, .035 * k)
        b.add(D.piece("HOOD", "body", skin - G - C, 32, 2, tol=.00002), D.piece("HOOD", "body", back - C, 32, 2, tol=.00002), D.piece("HOOD INSIDE", "dark", (inner ^ (G + C)) + (inner2 ^ C), 32, 2, tol=.00002))
        for i in range(pick(7, 4, 1)):                                # the grille's bars, lying
            z = 1.60 + .33 * (i + .5) / pick(7, 4, 1)
            b.add(rbox("GRILLE", "blackpaint", (.022, (gy[1] - gy[0]) * k - .004, .016 * k), (1.395 * k, sum(gy) / 2 * k, z * k), 0, 0))
        # the door behind the cab with its dark edge, hinges, latch
        o = at(k, [(-.352, 1.262), (-.352, 1.835), (-.590, 1.835), (-.690, 1.720), (-.690, 1.262)])
        b.add(X.slab("HOOD DOOR", "blackpaint", K._ccw(soft(o, .02 * k, 3)), SIDE, (WIDE - .012) * k, (WIDE + .004) * k, 0), X.slab("HOOD DOOR", "body", K._ccw(soft(at(k, [(-.374, 1.262), (-.374, 1.800), (-.580, 1.800), (-.668, 1.705), (-.668, 1.262)]), .02 * k, 3)), SIDE, (WIDE - .010) * k, (WIDE + .010) * k, pick(.003, 0, 0), seg=1),
              rbox("LATCH", "blackpaint", (.10 * k, .012, .11 * k), (-.60 * k, (WIDE + .012) * k, 1.52 * k), .004, 1))
        b.add(*(rbox("HINGE", "blackpaint", (.06 * k, .016, .05 * k), (-.345 * k, (WIDE + .006) * k, z * k), 0, 0) for z in (1.35, 1.72)))
        b.add(X.slab("HOOD FINS", "blackpaint", at(k, [(ya + .10, 1.32), (WIDE - .10, 1.32), (WIDE - .10, 2.30), (ya + .10, 2.30)]), FRONT, -1.022 * k, -1.008 * k, 0))
        b.add(*few(*(rbox("HOOD FINS", "blackpaint", (.012, (WIDE - ya - .22) * k, .014 * k), (-1.024 * k, (WIDE + ya) / 2 * k, z * k), 0, 0) for z in np.linspace(1.36, 2.26, 21))))
        # the rail one climbs behind the cab by; the exhaust that bends to the side
        b.add(*X.pipe(at(k, [(-.310, 1.30, 2.30), (-.310, 1.30, 2.560), (-.520, 1.30, 2.560), (-.700, 1.30, 2.41), (-.700, 1.30, 2.34)]), .018, .08, "body", "HAND RAIL", False, 6), tube("EXHAUST", "steel", [np.array(p) * k for p in ((-.789, -.410, 2.36), (-.789, -.410, 2.50), (-.789, -.425, 2.575), (-.789, -.475, 2.630), (-.789, -.560, 2.645), (-.789, -.920, 2.665))], .055 * k, pick(24, 10, 5)))
        b.add(*few(tube("EXHAUST", "dark", [np.array((-.789, -.915, 2.6648)) * k, np.array((-.789, -.9215, 2.6652)) * k], .049 * k, 22)))
        # the mirrors on the right, on an arm from the hood
        b.add(*X.pipe(at(k, [(1.05, -1.33, 2.33), (1.12, -1.52, 2.36), (1.12, -1.60, 2.40), (1.12, -1.60, 2.76)]), .014, .05, "blackpaint", "MIRROR ARM", False, 5))
        for z, h, w in ((2.60, .38, .21), (2.27, .15, .25)):
            b.add(rbox("MIRROR", "blackpaint", (.07 * k, w * k, h * k), (1.15 * k, -1.60 * k, z * k), .025 * k, pick(3, 1, 1)), rbox("MIRROR GLASS", "mirror", (.006, (w - .04) * k, (h - .04) * k), (1.113 * k, -1.60 * k, z * k), 0, 0))
        b.add(tube("MIRROR ARM", "blackpaint", at(k, [(1.12, -1.60, 2.42), (1.12, -1.60, 2.28)]), .014, 6))
        for i in range(3) if K.close() else ():
            b.add(X.revolve("BUFFER", "rubber", [(0, 0), (.022, 0), (.018, .02), (0, .02)], 14, "z", 40).moved(t=np.array((.95, ya + .25 + .32 * i, zt - .002)) * k))
        if K.close():
            for s, y in ((-1, ya),):
                b.add(*X.badge(f"FR {v.lifts:g}", .62 * k, 1.18 * k, 1.60 * k, 1.90 * k, y * k, s, .20 * k))
        b.add(rbox("HOOD LINE", "blackpaint", (.006, .004, (zt - zb - .12) * k), (-.02 * k, ya * k - .0005, (zt + zb) / 2 * k), 0, 0), rbox("HOOD LINE", "blackpaint", (.006, .004, (zt - zb - .3) * k), (.58 * k, ya * k - .0005, (zt + zb - .1) / 2 * k), 0, 0))
    else:
        b.add(D.piece("HOOD", "body", skin), D.piece("HOOD", "body", back), rbox("MIRROR", "blackpaint", (.07 * k, .21 * k, .38 * k), (1.15 * k, -1.60 * k, 2.60 * k), 0, 0))
    # ---- what the cab stands on, a dark joint all round; the lamps under both faces
    b.add(rbox("CAB SEAT", "blackpaint", (1.66 * k, 1.58 * k, .07 * k), (.60 * k, .61 * k, 1.250 * k), 0, 0))
    lamps(b, k, 1.461 * k, -1.08 * k, 1.115 * k, -1, "R"), lamps(b, k, 1.461 * k, 1.08 * k, 1.115 * k, 1, "L")
    b.boxes = [((1.0 * k, 2 * WIDE * k, .42 * k), (.95 * k, 0, 1.0 * k)), ((4.3 * k, 1.26 * k, .42 * k), (-1.55 * k, 0, .90 * k)), ((2.4 * k, 1.13 * k, 1.1 * k), (.18 * k, -.83 * k, 1.80 * k)), ((.70 * k, 1.7 * k, 1.1 * k), (-.67 * k, .55 * k, 1.80 * k))]
    return b.done()


# ------------------------------------------------------------------------------------------------- its bed
SIDES = ((-1.133, 1.282), (-1.133, 1.994), (-4.481, 1.994), (-4.481, 1.575), (-4.317, 1.529), (-3.516, 1.297))
GUARD = ((-.645, 2.864), (-.702, 3.005), (-1.133, 2.826), (-1.525, 1.994), (-1.136, 1.994), (-.999, 2.692))
ACROSS = ((1.000, 1.282), (1.390, 1.720), (1.390, 1.994))


@drawn
def bed(v):
    """Seen from its hinge: a long box whose sides slope in to the floor, its tail rising, a guard in front that leans over the engine."""
    b, k, near = Bench(v), v.r, X.near()
    h = -np.array([HINGE[0], 0, HINGE[1]]) * k
    out = []
    S = lambda n, m, P, y0, y1, r=.006, seg=1: X.slab(n, m, K._ccw(at(k, P)), SIDE, *sorted((y0 * k, y1 * k)), pick(r, 0, 0), seg=seg)      # noqa: E731
    t = .022
    side = lambda P: prism(cross(K._ccw(at(k, P))), SIDE, -3 * k, 3 * k)      # noqa: E731
    sec = lambda d: prism(cross(K._ccw(at(k, [(-ACROSS[2][0] + d, 4), (-ACROSS[1][0] + d, ACROSS[1][1] + d * .4), (-ACROSS[0][0] + d * .4, ACROSS[0][1] + d), (ACROSS[0][0] - d * .4, ACROSS[0][1] + d), (ACROSS[1][0] - d, ACROSS[1][1] + d * .4), (ACROSS[2][0] - d, 4)]))), FRONT, -9 * k, 3 * k)      # noqa: E731
    skin = sec(0) ^ side(SIDES)
    inside = lambda d: sec(t + d) ^ side([(-1.133 - t - d, 1.282 + t + d), (-1.133 - t - d, 3), (-9, 3), (-9, 1.575 + t + d + (9 - 4.481) * .25), (-4.481, 1.575 + t + d), (-4.317, 1.529 + t + d), (-3.516, 1.297 + t + d)])      # noqa: E731
    out.append(solid("BED", "body", skin - inside(0), 24))
    if near:
        out.append(solid("BED LINING", "worn", (inside(-.006) - inside(.004)) ^ side([(-1.12, 1.2), (-1.12, 1.90), (-4.46, 1.90), (-4.46, 1.2)]), 24))
    # ---- the rim as a box along the sides, uprights under it that go in with the slope, a sill along the floor
    for s in BOTH:
        out.append(S("BED RIM", "body", [(-1.133, 1.834), (-1.133, 1.996), (-4.481, 1.996), (-4.481, 1.834)], s * 1.385, s * 1.450))
        ribs = ((-1.133, -1.180), (-1.363, -1.506), (-2.298, -2.450), (-3.241, -3.393), (-4.330, -4.481)) if near else ()
        for i, (a, c) in enumerate(ribs):
            low = 1.284 if a > -3.4 else 1.284 + (-(a + c) / 2 - 3.516) * .290 + .02
            R = [(s * 1.385, 1.840), (s * 1.443, 1.840), (s * 1.443, 1.700), (s * 1.055, max(low, 1.270)), (s * .985, max(low, 1.270)), (s * 1.0, low + .02), (s * 1.385, 1.720)]
            q = prism(cross(K._ccw(at(k, R))), FRONT, *sorted((a * k, c * k)))
            if a < -4:
                q = q ^ side([(-1, 1.9), (-9, 1.9), (-9, 1.575), (-4.481, 1.575), (-4.317, 1.529), (-3.5, 1.29)])
            out.append(solid("BED RIB", "body", q, 24))
        if near:
            out.append(S("BED SILL", "body", [(-1.135, 1.276), (-1.135, 1.335), (-3.50, 1.335), (-3.50, 1.276)], s * .985, s * 1.045, 0))
        if K.close():
            for q in X.badge(f"FR {v.count}", -3.10 * k, -2.20 * k, 1.845 * k, 1.985 * k, s * 1.4503 * k, s, .105 * k):
                q.mat = "blackpaint"
                out.append(q)
            out += [rbox("TARPAULIN HOOK", "blackpaint", (.03 * k, .02 * k, .08 * k), (x * k, s * 1.445 * k, 1.80 * k), 0, 0) for x in (-1.27, -1.90, -2.84, -3.86)]
        # ---- the guard's cheeks
        out.append(S("BED GUARD", "body", GUARD, s * 1.330, s * 1.375, .005))
    out.append(S("BED GUARD", "body", [(-1.133, 1.96), (-.999, 2.692), (-.645, 2.864), (-.702, 3.005), (-.735, 2.99), (-.690, 2.878), (-1.030, 2.712), (-1.160, 1.96)], -1.335, 1.335, 0))
    if near:
        out.append(S("BED GUARD", "body", [(-.645, 2.864), (-.702, 3.005), (-.790, 2.968), (-.735, 2.828)], -1.372, 1.372, .005))
        for s in BOTH:                                                # two ribs up its front
            y = s * .52
            out.append(S("GUARD RIB", "body", [(-1.128, 1.30), (-1.128, 1.985), (-.995, 2.694), (-.665, 2.855), (-.655, 2.830), (-.955, 2.665), (-1.036, 2.395), (-1.108, 1.98), (-1.098, 1.30)], y - .08, y + .08, 0))
    # ---- under the floor: two long beams with the hinge's ears, boxes across, the ears of the cylinders
    for s in BOTH if near else ():
        y = s * .60
        out.append(S("BED BEAM", "body", [(-1.20, 1.285), (-1.20, 1.215), (-3.42, 1.215), (-3.70, 1.165), (-3.830, 1.180), (-3.862, 1.250), (-3.80, 1.340), (-3.560, 1.315), (-3.516, 1.30)], y - .035, y + .035))
        o = K._ccw(m3.CrossSection.hull_points(np.concatenate([K.circle(EYE[0] * k, EYE[1] * k, .062 * k, pick(20, 9, 5)), at(k, [(EYE[0] - .20, 1.286), (EYE[0] + .20, 1.286)])])).to_polygons()[0])
        for q in BOTH:
            out.append(X.slab("CYLINDER EAR", "body", o, SIDE, (s * APART + q * .115 - .014) * k, (s * APART + q * .115 + .014) * k, 0))
        out += X.flat(X.pin("CYLINDER PIN", (EYE[0] * k, s * APART * k, EYE[1] * k), .135 * k, .032 * k, s, -90, side=(s,)))
    for x in (-1.90, -2.75, -3.42) if near else ():
        out.append(rbox("BED BOX", "body", (.09 * k, 1.98 * k, .055 * k), (x * k, 0, 1.262 * k), 0, 0))
    if near:
        out.append(S("BED BOX", "body", [(-4.30, 1.532), (-4.44, 1.572), (-4.43, 1.500), (-4.31, 1.468)], -1.0, 1.0, 0))
    b.out += [p.moved(t=h) for p in out]
    b.boxes = [((3.3 * k, 2.7 * k, .55 * k), (-2.80 * k + h[0], 0, 1.72 * k + h[2])), ((.10 * k, 2.6 * k, .85 * k), (-1.05 * k + h[0], 0, 2.4 * k + h[2])), ((2.4 * k, 1.9 * k, .15 * k), (-2.35 * k + h[0], 0, 1.35 * k + h[2]))]
    return b.done()


TIP = Move("tip", "Bed tipped", 0.0, 62.0, "°", 1.0)


def rig(v, base) -> Rig:
    k = dict(v.n)["k"]
    hinge = (HINGE[0] * k, 0.0, HINGE[1] * k)
    p = lambda q, s: (q[0] * k, s * APART * k, q[1] * k)               # noqa: E731
    rams = [Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, p(FOOT, s)), ("bed", p(EYE, s)), .062 * k) for s, t in ((1, "left"), (-1, "right"))]
    ends = [("bed", (a * k, s * 1.40 * k, c * k)) for s in BOTH for a, c in ((-.702, 3.005), (-1.525, 1.994), (-4.481, 1.994), (-4.481, 1.575))]
    return Rig([TIP], [Node("bed", "Bed", base, hinge, "y", lambda q, _at: q["tip"])], [Put("track_haul_bed", {"r": round(k, 4), "count": int(float(v.klass)) if str(v.klass).isdigit() else 0}, "bed", hinge, "arm")], rams, [], None, ends)


MODULES = (Body("track_haul", "Hood beside the cab, frame behind it", haul, weight=5, asks=(*SIZES, "n", "lifts", "top", "room")),
           Arm("track_bed_back", "Bed tips to the back", None, asks=("arm", "klass", "n"), rig=rig, moves=(TIP,), head=""), Shape("track_haul_bed", "Bed with a guard", bed, asks=("r", "count")))
