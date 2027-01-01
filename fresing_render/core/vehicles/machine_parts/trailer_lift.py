"""A lift on a trailer (task 0891d): towed behind a van, it stands on four legs; a lower arm with link bars that goes up backwards, a boom that slides out, a jib and a basket.
Here: its rows of sizes, the trailer with drawbar and hitch, its wheels, what turns on it; arm and legs are ``fold_lift``. Forwards is the way it is towed, so as it drives its upper
part is turned half round: the basket rides behind. Where the numbers come from: ``tasks/0891/REF-spiders.md``."""
from __future__ import annotations

import numpy as np

from ..machine_frame import Body, Run, Shape
from . import fold_lift as F
from . import lift_services as S
from . import lift_turntable as T
from ._lift import BOTH, FRONT, SIDE, TOP, Lamp, K, badge, bent, bolt, circle, cross, drawn, light_wheel, prism, rbox, rect, revolve, rounded, signs, slab, solid, tube, turned, vents
from ._people import lower_controls
from .lift_bent import hull, pins

PX = 3.08                               # drawbar's jockey wheel to the axle, on the 15 m one: what is measured from its side view is scaled with this


def row(wb, wide, top, zr, ring, A, L, arm, boom, jib, basket, legs, name, reach, cover, q):
    """One size; as in ``spider``, ``arm`` = (h, w, how high its head is, lowest, highest, link bars), ``ring`` = its x behind the axle."""
    h, w, rise, lo, hi, bar = arm
    x = -wb - ring
    half, slot, z0, z1, a, b = cover
    A = (x + A[0], A[1])
    return T.look(wb=wb, wide=wide, top=top, zr=zr, ring=x, hood=[(x + a, z0), (x + b, z0), (x + b - .03, z1 - .10), (x + b - .16, z1), (x + a + .22, z1 - .05), (x + a, z1 - .22)], plan=[(x + b, half), (x + a, half)], slot=(-slot, slot), skirt=(z0, z0),
                  pivot=(A[0] - L - .11, A[1] + rise), stow=boom[5], most=78.0, low=boom[5] - 6.0, r0=boom[0], out=boom[1], n=boom[2], h=boom[3], w=boom[4], q=q, jib=jib[0], jib_rest=jib[1], jib_down=-84.0, jib_up=56.0, off=jib[2], gap=.17,
                  basket=basket, yaw=80.0, name=name, axles="track", out_most=reach, slew=180.0, legs=dict(legs, swings=False), under=[(-wb - 1.30 * wb / PX, -wb + .75 * wb / PX, wide / 2, legs["z"] + .42), (-wb, .40 * wb, .16, .66)],
                  arms=dict(A=A, L=L, out=0.0, lo=lo, hi=hi, h=h, w=w, piv=(-.11, rise), foot=(.19, .31), s=1.52 if L > 4 else 1.25, ram=(-.30, -(A[1] - zr - .135), 1.55 if L > 4 else 1.20, h / 2 + .055), bar=bar))


T.LOOKS.update({
    "trailer_15": row(3.08, 1.68, 2.08, .74, .73, (.26, 1.55), 4.34, (.19, .14, .93, -7.5, 74.0, (-.193, -.295)), (4.75, 2.75, 2, .245, .16, 0.0), (1.25, -76.0, -.20), (1.12, .68), dict(x=(-2.32, -4.67), y=.65, z=.36, yaw=(57.0, 57.0), long=1.635, out=0.0, parts=1, h=.15, w=.10, foot=.105, lift=.09, pad=.14), "15 T", 8.9, (.44, .155, .777, 1.24, -1.43, -.02), .85),
    "trailer_12": row(2.40, 1.45, 1.94, .68, .47, (.22, 1.295), 3.00, (.17, .13, .86, -7.0, 76.0, (-.18, -.27)), (3.45, 2.36, 2, .21, .15, -4.0), (0.0, 0.0, -.76), (1.12, .68), dict(x=(-1.86, -3.375), y=.553, z=.36, yaw=(55.0, 55.0), long=1.385, out=0.0, parts=1, h=.13, w=.09, foot=.105, lift=.09, pad=.13, ram=((.07, 0.0), (-.335, .055))), "12 T", 5.6, (.42, .150, .717, 1.10, -1.15, -.02), .78),
})


# --------------------------------------------------------------------------------------------- wheels
def rows(v):
    """The small wheel under the drawbar, and the axle."""
    return [(0.0, 0.0, True, False, False, False), (-v.wheelbase, round((v.width - v.rear_w) / 2, 4), False, False, False, False)]


@drawn("wheel", limits=(8000, 1500, 110))
def wheel(m, v):
    """The left road wheel: a van's tyre on a white steel rim; or, small, the jockey wheel under the drawbar."""
    r, w = v.tyre_r, v.tyre_w
    if m.light:
        light_wheel(m, r, w, r * (.62 if r < .22 else .56), "rubber", "galv" if r < .22 else "rim")
        return
    if r < .22:
        q = r * .62
        m.add(turned("TYRE", "rubber", [(q, -w * .42), (r * .94, -w * .5), (r, -w * .34), (r, w * .34), (r * .94, w * .5), (q, w * .42)], 48), turned("RIM", "galv", [(0, w * .30), (q * .4, w * .34), (q * .5, w * .10), (q + .004, w * .14), (q + .004, -w * .14), (q * .5, -w * .10), (q * .4, -w * .34), (0, -w * .30)], 32))
        return
    q = r * .56
    if m.close:
        g = [([(u, -1.0), (u + .10, -1.0), (u + .16, -.45), (u + .06, -.45)], 0) for u in (0.0, .5)]
        g += [([(u, 1.0), (u + .10, 1.0), (u + .16, .45), (u + .06, .45)], 0) for u in (.25, .75)]
        m.add(K.tyre(r, w, q, g, 26, .008, crown=.05, n=44))
    else:
        m.add(turned("TYRE", "rubber", [(q, -w * .42), (r * .80, -w * .5), (r * .95, -w * .45), (r, -w * .34), (r, w * .34), (r * .95, w * .45), (r * .80, w * .5), (q, w * .42)], 40 if m.near else 12))
    e, d = w * .43, w * .20
    m.add(turned("RIM", "rim", [(q + .006, e), (q - .006, e + .008), (q - .014, e - .004), (q - .026, d + .03), (q * .78, d + .012), (q * .60, d + .020), (q * .50, d + .044), (q * .30, d + .044), (q * .30, -.02), (q - .02, -.02), (q - .012, -w * .40), (q + .004, -w * .42)], 48 if m.close else 24 if m.near else 10))
    if m.near:
        m.add(turned("HUB CAP", "chrome", [(0, d + .066), (q * .25, d + .062), (q * .325, d + .054), (q * .325, d + .0435), (0, d + .0435)], 28))
        m.add(K.around([rbox("BOLT", "zinc", (.019, .016, .019), (q * .39, d + .050, 0), .002, 0)], 5))
        m.add(*F.fine(K.around([slab("RIM HOLE", "dark", circle(q * .69, 0, .017, 14), SIDE, d + .008, d + .0175, 0)], 10)))


# --------------------------------------------------------------------------------------------- the trailer
def jockey(m, r, w):
    """What holds the small wheel in front: its fork, its post beside the drawbar, the crank on top."""
    y, yp = w / 2 + .012, .098
    up = lambda *P: [(a, b, c + r) for a, b, c in P]                                                    # noqa: E731
    m.add(tube("JOCKEY FORK", "galv", bent(up((0, -y, -.004), (0, -y, r + .045), (0, y, r + .045), (0, y, -.004)), .025, 4), .010, 10), tube("JOCKEY FORK", "galv", up((0, -y - .012, 0), (0, y + .012, 0)), .008, 10))
    m.add(rbox("JOCKEY FOOT", "galv", (.05, yp + .03, .012), (0, yp / 2, 2 * r + .052), .003, 1), tube("JOCKEY POST", "galv", [(0, yp, 2 * r + .046), (0, yp, .64)], .024, 20 if m.close else 9), tube("JOCKEY TUBE", "galv", [(0, yp, 2 * r + .054), (0, yp, .61)], .030, 24 if m.close else 10))
    m.add(tube("JOCKEY CRANK", "zinc", bent([(0, yp, .63), (0, yp, .665), (.11, yp, .665), (.11, yp, .60)], .015, 4), .007, 9), tube("JOCKEY CRANK", "plastic", [(.11, yp, .62), (.11, yp, .56)], .012, 12))


def hitch_gear(m, x0, x1, front, ax):
    """Between the drawbar and the ball: the overrun tube in its boot, the lever and rod to the axle's brakes, the wire that pulls them on if the hitch lets go, the lead for the lamps with its plug
    parked. ``x0`` … ``x1`` = the bar with its hitch, ``front`` = the frame's front end, ``ax`` = the axle."""
    b = x1 - .30
    m.add(tube("OVERRUN TUBE", "castiron", [(b - .02, 0, .4675), (x1 + .05, 0, .4675)], .0215, 20 if m.close else 8))
    if m.light:
        return
    m.add(rbox("OVERRUN HEAD", "castiron", (.075, .145, .100), (b - .012, 0, .470), .008, 2), rbox("HITCH CLAMP", "castiron", (.13, .060, .052), (x1 - .02, 0, .4705), .008, 2))
    n, u0, u1 = 9 if m.close else 4, b + .024, x1 - .082
    P = [(u0, .0), (u0, .0375)]
    for k in range(n):
        u = u0 + .012 + (u1 - u0 - .024) * k / n
        P += [(u, .0375), (u + (u1 - u0) / n * .5, .0285)]
    P += [(u1 - .012, .0375), (u1, .0345), (u1, .0)]
    m.add(tube("OVERRUN BOOT", "rubber", [(u0, 0, .4675), (u1, 0, .4675)], .036, 12) if not m.close else revolve("OVERRUN BOOT", "rubber", [(b_, a_) for a_, b_ in P], 28, "x").moved(t=(0, 0, .4675)))
    if not m.close:
        return
    xl = b - .05                                                              # the lever under the head, its rod between the frame's plates back to the equaliser at the axle
    m.add(slab("OVERRUN LEVER", "zinc", rounded([(xl - .016, .345), (xl + .016, .345), (xl + .020, .432), (xl - .020, .432)], .006, 3), SIDE, -.005, .005, .001), tube("OVERRUN LEVER", "zinc", [(xl, -.040, .412), (xl, .040, .412)], .008, 12), *(rbox("OVERRUN LEVER", "castiron", (.035, .008, .045), (xl, e * .030, .412), .002, 1) for e in BOTH),
          tube("BRAKE ROD", "zinc", [(xl + .02, 0, .362), (ax + .10, 0, .362)], .005, 10), rbox("BRAKE ROD", "zinc", (.030, .020, .018), (xl, 0, .362), .002, 1), rbox("BRAKE EQUALISER", "zinc", (.012, .11, .030), (ax + .10, 0, .362), .002, 1),
          rbox("BRAKE ROD GUIDE", "body", (.012, .16, .035), (front - .06, 0, .362), .002, 1), *(tube("BRAKE CABLE", "hose", [(ax + .10, e * .045, .362), (ax - .02, e * .045, .362)], .005, 8) for e in BOTH))
    m.add(rbox("HANDBRAKE", "castiron", (.050, .030, .060), (b - .10, -.078, .490), .004, 1), tube("HANDBRAKE", "zinc", bent([(b - .10, -.078, .505), (b - .10, -.078, .56), (b - .24, -.078, .575)], .03, 8), .008, 10), tube("HANDBRAKE", "signal", [(b - .21, -.078, .5715), (b - .34, -.078, .583)], .013, 14))
    w = bent([(b - .10, -.094, .515), (b + .02, -.100, .47), (b + .16, -.075, .40), (x1 - .02, -.052, .43), (x1 + .03, -.040, .4705)], .06, 5)      # hangs in a bow, long enough for the hitch's stroke
    m.add(tube("BREAKAWAY WIRE", "gasred", w, .004, 8), rbox("BREAKAWAY RING", "zinc", (.022, .012, .022), (x1 + .03, -.035, .4705), .003, 1), rbox("BREAKAWAY RING", "zinc", (.020, .010, .020), (b - .10, -.094, .515), .002, 1))
    xs, y = b - .30, .065                                                      # the lead in clips along the bar, round a bow and into the socket it is parked in
    m.add(rbox("PARKING SOCKET", "black", (.055, .030, .055), (xs, y + .014, .478), .005, 2), revolve("PLUG", "black", [(0, 0), (.020, 0), (.022, .012), (.022, .036), (.013, .050), (.009, .066), (0, .066)], 18, "x").moved(t=(xs + .026, y + .024, .478)))
    m.add(K.hose([(x0 - .03, y + .007, .445), (x0 + .05, y + .007, .445), (b - .16, y + .007, .445), (b - .05, y + .024, .436), (b - .055, y + .030, .478), (b - .15, y + .025, .479), (xs + .088, y + .024, .478)], .0055))
    m.add(*(rbox("PIPE CLIP", "plastic", (.018, .016, .020), (u, y + .006, .445), .003, 1) for u in np.linspace(x0 + .10, xs - .06, 3)))


def saddle_post(m, P):
    """What the folded lower arm lies in on the road: a post on the drawbar between the arm's link bars, braced, a V on top lined with rubber; a pin through the arm's lug holds it down."""
    a = P.s.arms
    _d, x, zc, lo = F.saddle_at(P)
    c, si, h, w = np.cos(lo), np.sin(lo), a["h"] / 2, a["w"] / 2
    R, t = np.array([[c, 0, -si], [0, 1.0, 0], [si, 0, c]]), (x, 0, zc)                                    # leaning as the arm lies
    b, yo = -h - .015, w + .021                                              # the V about the arm's lower edges, y and z; a cheek stands on each of its arms
    zo = lambda y, up=0.0: b - .058 + (y - .020) * .85 + up                                              # noqa: E731
    m.add(solid("SADDLE", "body", prism(cross([(-.020, zo(.020)), (.020, zo(.020)), (yo, zo(yo)), (yo, zo(yo, .0125)), (.014, zo(.014, .0125)), (-.014, zo(.014, .0125)), (-yo, zo(yo, .0125)), (-yo, zo(yo))]), FRONT, -.050, .050), 20).moved(R, t),
          *(rbox("SADDLE", "body", (.100, .008, .058), (0, e * (yo - .004), b + .034), .002, 1).moved(R, t) for e in BOTH))
    if m.near:
        for e in BOTH:                                                       # rubber under and beside both edges
            y0, y1 = w - .038, yo - .008
            o = [(y0, zo(y0, .012)), (y1, zo(y1, .012)), (y1, b + .056), (w + .002, b + .056), (w + .002, b + .0145), (y0, b + .0145)]
            m.add(slab("SADDLE LINER", "rubber", [(e * y, z) for y, z in o][::int(e)], FRONT, -.048, .048, 0).moved(R, t))
    top = zc + (b - .050) * c
    m.add(rbox("SADDLE POST", "body", (.060, .040, top - .505), (x, 0, (top + .505) / 2), .005, 1), rbox("SADDLE POST", "body", (.150, .120, .010), (x, 0, .5155), .002, 1))
    g = [(x + .028, .515), (x + .072, .515), (x + .028, top - .12)]
    m.add(slab("SADDLE POST", "body", g, SIDE, -.005, .005, .001), slab("SADDLE POST", "body", [(2 * x - p, z) for p, z in g][::-1], SIDE, -.005, .005, .001))
    if m.close:
        m.add(*(bolt((x + q * .058, e * .045, .5205), (0, 0, 1), .012) for q in BOTH for e in BOTH))


@drawn("body", limits=(26000, 6500, 520))
def chassis(m, v):
    """The trailer: hitch, drawbar, the frame that carries the ring, the axle with its mudguards, the beams its legs hang on, lamps and plates behind."""
    P = T.stood(v)
    s, g = P.s, P.s.legs
    wb, k = v.wheelbase, v.wheelbase / PX
    X = lambda a: -wb + a * k                                                                          # noqa: E731
    zf0, zf1 = .30, .47
    half = .20
    rx, zr = v.ring[0], v.ring[2]
    front, rear = X(.92), F.leg_pins(v)[2][4][0] + .02
    o = rounded([(rear, zf0 + .02), (rear + .10, zf0), (front - .1, zf0), (front + .02, .40), (X(2.54), .425), (X(2.54), .515), (front, .565), (rear + .06, .565), (rear, .52)], [.02, .03, .10, .10, .01, .01, .12, .04, .03], 5)
    holes = [rounded([(X(1.05), .435), (X(1.42), .452), (X(1.42), .500), (X(1.05), .528)], .012, 3), rounded([(X(1.50), .455), (X(1.86), .468), (X(1.86), .500), (X(1.50), .500)], .010, 3)] if m.near else ()
    for q in BOTH:                                                           # two side plates, as wide apart as the ring wants, running together in front
        m.add(slab("CHASSIS", "body", o, SIDE, q * .075 - .010, q * .075 + .010, .003, holes=holes))
    m.add(slab("CHASSIS TOP", "body", rounded([(front, -.085), (front, .085), (rx + .36, half + .06), (rear + .02, half), (rear + .02, -half), (rx + .36, -half - .06)][::-1], .05, 5), TOP, .555, .573, .003))
    m.add(rbox("CHASSIS BOTTOM", "body", (front - rear - .1, 2 * half, .012), ((front + rear) / 2 - .05, 0, zf0 + .002), .003, 1))
    m.two(slab("CHASSIS SIDE", "body", rounded([(rear + .02, zf0), (rx + .34, zf0), (rx + .34, .560), (rear + .02, .560)], .03, 4), SIDE, half - .012, half, .003))
    m.box(rear, front, half, zf0, .57)
    m.box(front, 0.95 * wb / PX, .07, .42, .52)
    x0, x1 = X(1.80), X(4.10)                                                # the bar slides into it, the hitch on its end
    m.add(rbox("DRAWBAR", "galv", (x1 - .30 - x0, .13, .085), ((x0 + x1 - .30) / 2, 0, .470), .010, 2))
    m.add(slab("HITCH", "castiron", rounded([(x1 - .16, .515), (x1 + .10, .515), (x1 + .16, .545), (x1 + .28, .545), (x1 + .315, .52), (x1 + .315, .46), (x1 + .19, .46), (x1 + .16, .485), (x1 - .16, .515)][:-1], .015, 4), SIDE, -.036, .036, .010),
          tube("HITCH HANDLE", "blackpaint", bent([(x1 + .12, 0, .53), (x1 + .06, 0, .60), (x1 - .10, 0, .605)], .03, 4), .012, 12 if m.close else 6))
    hitch_gear(m, x0, x1, front, -wb)
    saddle_post(m, P)
    R = .24
    m.add(revolve("RING SEAT", "body", [(0, .56), (R + .05, .56), (R + .015, zr - .078), (0, zr - .078)], 40 if m.close else 20 if m.near else 9, "z").moved(t=(rx, 0, 0)))
    T.ring_of(m, zr - .080, zr - .004, R, rx)
    r, w = v.rear_r, v.rear_w                                                 # the axle and its mudguards
    zw, y = r * .985, (v.width - w) / 2
    ax = -wb
    m.add(tube("AXLE", "blackpaint", [(ax, -y + w * .12, zw), (ax, y - w * .12, zw)], .035, 18 if m.close else 8))
    m.two(revolve("AXLE HUB", "blackpaint", [(0, -.10), (.105, -.10), (.105, .012), (0, .012)], 26 if m.close else 9).moved(t=(ax, y, zw)))
    top = min(zw + r + .075, zr - .010)                                     # under the turntable, that swings over it
    band = [(ax - r - .10, zw + .10), (ax - r * .62, top), (ax + r * .62, top), (ax + r + .10, zw + .10)]
    skin = [(ax + r + .10 - .012, zw + .10), (ax + r * .62 - .006, top - .010), (ax - r * .62 + .006, top - .010), (ax - r - .10 + .012, zw + .10)]
    m.two(slab("MUDGUARD", "blackpaint", rounded([*band, *skin], [.001, .09, .09, .001, .001, .085, .085, .001], 6), SIDE, y - w / 2 - .035, v.width / 2 - .001, .002))
    m.two(*(rbox("MUDGUARD FOOT", "body", (.05, y - w / 2 - .010 - half, .035), (ax + q * (r * .62 + .06), (y - w / 2 - .010 + half) / 2, top - .055), .004, 1) for q in BOTH),
          *(rbox("MUDGUARD FOOT", "body", (.05, .014, top - .57), (ax + q * (r * .62 + .06), half + .004, (top + .50) / 2), .003, 1) for q in BOTH))
    for _i, _n, q, e, (x, yy, z) in F.leg_pins(v)[::2]:                       # what the brackets are welded on
        ca = np.cos(np.radians(g["yaw"][0]))
        si = np.sin(np.radians(g["yaw"][0]))
        # The web is 14 mm thick, centred 52 mm below the pin. Weld the beam to its underside.
        top = z - .059
        for e in BOTH:                                                       # along each bracket's underside, from the frame out to it
            m.add(slab("LEG BEAM", "body", np.array([(-.58, -.045), (-.10, -.045), (-.10, .045), (-.58, .045)]) @ np.array([[q * ca, e * si], [-e * si, q * ca]]) + [x, e * yy], TOP, z - .115, top, .004))
    if m.light:
        return
    jockey(m, v.tyre_r, v.tyre_w)
    xe = rear - .10                                                            # behind: a bar with the lamps and the plate
    m.add(rbox("LAMP BAR", "galv", (.03, v.width * .66, .09), (xe - .015, 0, .43), .004, 1), *(rbox("LAMP BAR FOOT", "galv", (.12, .06, .03), (xe + .055, q * .12, .43), .003, 1) for q in BOTH))
    for q, side in ((1, "L"), (-1, "R")):
        yl = q * v.width * .255
        o = rect(-.095, -.036, .095, .036, .010, 4)
        m.add(slab("LAMP HOUSING", "black", K.grown(o, .007) + np.array([yl, .43]), FRONT, xe - .046, xe - .028, .003))
        for a, b, mat, kind in ((-.092, .0, "lens_red", "tail"), (.004, .092, "lens_amber", "turn")):
            c = (a + b) / 2 * q
            m.add(slab("LAMP LENS", mat, rect(yl + c - .042, .397, yl + c + .042, .463, .008, 3), FRONT, xe - .056, xe - .044, .003))
            m.lamps.append(Lamp(f"{'indicator' if kind == 'turn' else 'tail'}.{side}", "indicator" if kind == "turn" else "tail", (xe - .060, yl + c, .43), (-1, 0, 0), .06, .08, function=("left" if q > 0 else "right") if kind == "turn" else ""))
    m.add(rbox("PLATE", "white", (.004, .30, .07), (xe - .033, 0, .43), .002, 0))
    m.two(*(rbox("REFLECTOR", "lens_amber", (.06, .006, .03), (xx, half + .001, .50), .002, 0) for xx in (rx + .10,)))
    signs(m, [("hook", .05, (front - .40, .085, .43), (0, 1, 0))])


# --------------------------------------------------------------------------------------------- what turns
@drawn("body", limits=(42000, 9000, 620))
def house(m, v):
    """The turntable: the ears that hold the lower arm and its link bars, a pale cover over batteries and pump on each side, the small engine at its other end."""
    P = T.stood(v)
    s, a, zr = P.s, P.s.arms, v.ring[2]
    side = [(P.x(x), P.z(z)) for x, z in s.hood]
    half, slot = P.y(s.plan[0][1]), s.slot[1]
    x0, x1, z0, z1 = side[0][0], side[1][0], side[0][1], max(q[1] for q in side)
    A = (P.x(a["A"][0]), P.z(a["A"][1]))
    B = (A[0] + a["bar"][0], A[1] + a["bar"][1])
    F_ = F.ram_foot(P)
    tb = F.tb_of(s)
    xe = A[0] + .44
    m.add(slab("TURNTABLE", "body", rounded([(x0 + .04, -half + .04), (x1, -half + .04), (xe, -.24), (xe, .24), (x1, half - .04), (x0 + .04, half - .04)], [.14, .10, .05, .05, .10, .14], 7), TOP, zr, zr + .040, .005))
    n = 24 if m.close else 14 if m.near else 7
    o = hull([(*A, .072), (*B, .05), (B[0] - .10, zr + .07, .035), (A[0] + .06, zr + .07, .035)], n)
    hole = [circle((A[0] + B[0]) / 2 + .01, zr + (B[1] - zr) * .52, .055, 24)] if m.near else []
    for q in BOTH:
        m.add(slab("RISER FOOT EAR", "body", o, SIDE, q * tb - .010, q * tb + .010, .003, holes=hole))
        m.add(tube("RISER FOOT BOSS", "body", [(A[0], q * (tb + .006), A[1]), (A[0], q * (tb + .020), A[1])], .048, 20 if m.close else 9))
    m.add(rbox("RISER FOOT WEB", "body", (.014, 2 * tb, (A[1] - zr) * .60), (A[0] + .060, 0, zr + .04 + (A[1] - zr) * .30), .003, 1))
    pins(m, [(*A, .022), (*B, .014)], -tb, tb, "RISER FOOT PIN")
    f = hull([(*F_, .045), (F_[0] - .09, zr + .05, .02), (F_[0] + .09, zr + .05, .02)], n)
    rr = F.lower_r(s) * 1.12 + .016
    for q in BOTH:
        m.add(slab("CYLINDER EAR", "body", f, SIDE, q * rr - .007, q * rr + .007, .002))
    pins(m, [(*F_, .018)], -rr, rr, "CYLINDER PIN")
    skins = F.covers(m, side, half, slot, ends=.14)
    gx = xe - .16                                                             # a small engine that charges it, at the other end
    zt = zr + .04
    m.add(rbox("ENGINE TRAY", "blackpaint", (.30, .44, .02), (gx, 0, zt + .010), .004, 1), rbox("ENGINE BLOCK", "castiron", (.20, .20, .17), (gx, -.08, zt + .105), .012, 2), rbox("ENGINE TANK", "gasred", (.22, .22, .09), (gx, -.08, zt + .245), .025, 3))
    if m.light:
        return
    m.add(turned("ENGINE FAN COVER", "blackpaint", [(0, .062), (.070, .062), (.085, .05), (.085, 0), (0, 0)], 32 if m.close else 14).mirrored().moved(t=(gx, -.18, zt + .115)),
          tube("ENGINE", "castiron", [(gx, .02, zt + .11), (gx, .17, zt + .11)], .065, 24 if m.close else 12), rbox("ENGINE MUFFLER", "zinc", (.09, .14, .08), (gx + .06, .09, zt + .23), .012, 2), rbox("ENGINE MUFFLER", "castiron", (.03, .04, .09), (gx + .04, .09, zt + .165), .004, 1),
          revolve("TANK CAP", "blackpaint", [(0, 0), (.026, 0), (.024, .016), (0, .016)], 20, "z").moved(t=(gx - .03, -.08, zt + .288)))
    root = F.way_up(P)["root"]                                               # the arm's lines: from the valve block under its foot, up on the outside of its left plate
    S.port(m, root, (0, 0, 1), tb + .010)
    yi, xr = slot - .075, A[0] + .125
    S.pair(m, [(x0 + .60, yi, zt + .025), (x0 + .66, yi, zt + .025), (F_[0] - .12, yi, zt + .012), (xr, yi, zt + .012), (xr, root[1], zt + .012), (root[0], root[1], zt + .05), (root[0], root[1], root[2] - .012)], bend=.03, mat="hose")
    b = z1 - z0
    for q in BOTH:
        at = lambda x, z: (x, q * T.side_at(skins[q], (x, z), half + .02, q), z)                                    # noqa: E731,B023
        m.add(vents(*F.leaning(skins[q], x1 - .31, z0 + b * .46, half + .02, q, b * .32), (1, 0, 0), .26, b * .32, 6 if m.close else 4))
        yl = abs(at(x0 + .60, z0 + .05)[1])
        m.add(slab("HOOD LATCH", "blackpaint", rect(x0 + .55, z0 + .03, x0 + .65, z0 + .07, .010, 4), SIDE, *sorted((q * (yl - .02), q * (yl + .005))), .002))
        signs(m, [("warn", .050, at(x0 + .36, z0 + b * .62), (0, q, 0)), *([(f"FR {s.name}", .070, at(x0 + .635, z0 + b * .36), (0, q, 0), (0, 0, 1), "ink")] if q < 0 else [])])
    x = x0 + .36
    lower_controls(m, (x, T.side_at(skins[1], (x, z0 + b * .30), half + .02, 1) + .001, z0 + b * .30), (0, 1, 0), .20, .13)
    F.leg_lamps(m, (x + .185, T.side_at(skins[1], (x + .185, z0 + b * .30), half + .02, 1) + .001, z0 + b * .30), (0, 1, 0))
    badge(m, (x, -T.side_at(skins[-1], (x, z0 + b * .30), half + .02, -1), z0 + b * .30), (0, -1, 0), .07)
    if m.close:
        m.add(rbox("VALVE BLOCK", "zinc", (.18, 2 * slot - .10, .08), (x0 + .50, 0, zt + .04), .005, 1), revolve("SWIVEL", "castiron", [(0, 0), (.045, 0), (.045, .05), (.030, .06), (0, .06)], 24, "z").moved(t=(v.ring[0] - .02, -.03, zt)),
              *(S.run([(x0 + .60, -.055 + .024 * k, zt + .055), (x0 + .66, -.055 + .024 * k, zt + .055), (v.ring[0] - .065, -.042 + .012 * k, zt + .034)], .007) for k in range(3)))


MODULES = (
    Body("trailer_house", "Turntable with its covers", house, asks=F.ASKS, base="trailer_chassis", budget=(42000, 9000, 620)),
    Shape("trailer_chassis", "Trailer", chassis, asks=(*F.ASKS, "tyre_r", "tyre_w", "rear_r", "rear_w"), budget=(26000, 6500, 520)),
    Run("trailer_wheels", "Trailer's axle", None, asks=("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w"), wheels=rows, wheel="trailer_wheel", steers=("skid",), beam=False),
    Shape("trailer_wheel", "Wheel", wheel, asks=("tyre_r", "tyre_w")))
