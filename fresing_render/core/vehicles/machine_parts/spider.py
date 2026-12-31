"""A spider lift (task 0891d): a narrow machine on rubber tracks that stands on four legs swung out far, with a folding arm, a long boom, a jib and a basket. Here: its rows of
sizes, the tracks, the frame between them and what turns on it; arm and legs are ``fold_lift``. Where the numbers come from: ``tasks/0891/REF-spiders.md``."""
from __future__ import annotations

import math

import numpy as np

from ..machine_frame import Body, Run, Shape
from . import fold_lift as F
from . import lift_services as S
from . import lift_turntable as T
from ._lift import BOTH, SIDE, TOP, badge, bent, circle, drawn, rbox, rect, revolve, rounded, signs, slab, tube, vents
from ._people import lower_controls
from .lift_bent import hull, pins


def row(wb, wide, top, zr, A, L, arm, boom, jib, basket, legs, name, reach, cover, q):
    """One size. ``arm`` = (reach of its inner section, h, w, how high its head is), ``boom`` = (pin to head, out, sections, h, w), ``cover`` = (half its width, slot, z from, to)."""
    ring = -wb / 2
    out, h, w, rise = arm
    half, slot, z0, z1 = cover
    x0, x1 = ring - .52, ring + .34
    pin = (A[0] - L - .07, A[1] + rise)
    return T.look(wb=wb, wide=wide, top=top, zr=zr, ring=ring, hood=[(x0, z0), (x1, z0), (x1, z1 - .16), (x1 - .10, z1), (x0 + .16, z1), (x0, z1 - .10)], plan=[(x1, half), (x0, half)], slot=(-slot, slot), skirt=(z0, z0),
                  pivot=pin, stow=0.0, most=78.0, low=-12.0, r0=boom[0], out=boom[1], n=boom[2], h=boom[3], w=boom[4], q=q, least=(.09, .07), jib=jib[0], jib_rest=-80.0, jib_down=-86.0, jib_up=72.0, off=jib[1], gap=.14,
                  basket=basket, yaw=62.0, name=name, axles="track", out_most=reach, slew=0.0, legs=dict(legs, swings=True), under=[(-wb - .30, .30, wide / 2, legs["z"] + .14)],
                  arms=dict(A=A, L=L, out=out, lo=0.0, hi=80.0, h=h, w=w, piv=(-.07, rise), foot=(.26, .25), s=1.45, ram=(-.13, -(A[1] - zr - (.10 if h < .22 else .125)), .95 if L < 2.5 else 1.15, round(h / 2 + max(.05, .26 * h + .014), 4)), bar=()))


T.LOOKS.update({
    "spider_17": row(1.15, .79, 1.99, .64, (-.025, 1.08), 2.10, (1.40, .19, .15, .76), (3.08, 5.40, 4, .18, .15), (1.33, -.25), (1.30, .70), dict(x=(.15, -1.30), y=.315, z=.53, yaw=(58.0, 58.0), long=1.33, out=0.0, parts=1, h=.10, w=.085, foot=.09, lift=.25, pad=.13, ram=((.05, 0.0), (-.29, .055), .020)), "17", 7.5, (.36, .165, .682, 1.02), .70),
    "spider_23": row(1.55, .98, 1.97, .70, (-.125, 1.14), 2.75, (2.00, .21, .165, .66), (4.68, 8.80, 4, .21, .17), (1.40, -.10), (1.40, .70), dict(x=(.20, -1.75), y=.405, z=.58, yaw=(40.0, 40.0), long=1.28, out=1.315, parts=3, h=.13, w=.10, foot=.10, lift=.28, pad=.15), "23", 11.2, (.44, .175, .742, 1.10), .80),
    "spider_30": row(1.95, 1.58, 1.98, .74, (-.20, 1.18), 3.35, (2.55, .24, .20, .62), (5.56, 13.90, 5, .28, .22), (1.45, -.08), (1.20, .80), dict(x=(.225, -2.175), y=.636, z=.62, yaw=(50.0, 50.0), long=1.25, out=1.0, parts=3, h=.14, w=.11, foot=.10, lift=.28, pad=.15), "30", 15.7, (.62, .20, .782, 1.16), .85),
})


# --------------------------------------------------------------------------------------------- tracks
def lugs(L, r, deep, pitch, seg):
    """A rubber track's outline (x, z) with its bars, standing on z = 0, its wheels ``r`` at x = 0 and -``L``: ``r`` is over the bars."""
    R = r - deep
    long = 2 * L + 2 * math.pi * R
    n = max(8, round(long / pitch))
    p = long / n

    def at(s, out):
        s %= long
        if s < L:                                                            # along the top, backwards
            return -s, r + R + out
        s -= L
        if s < math.pi * R:
            a = math.pi / 2 + s / R
            return -L + (R + out) * math.cos(a), r + (R + out) * math.sin(a)
        s -= math.pi * R
        if s < L:
            return -L + s, r - R - out
        a = -math.pi / 2 + (s - L) / R
        return (R + out) * math.cos(a), r + (R + out) * math.sin(a)
    P = []
    for k in range(n):
        for u, o in ((0.0, 0), (.30, 0), (.38, deep), (.62, deep), (.70, 0)) if deep and seg else ((0.0, 0), (.5, 0)):
            P.append(at((k + u) * p, o))
    return np.array(P)


@drawn("body", limits=(16000, 4200, 420))
def tracks(m, v):
    """The two rubber tracks, their frames, rollers, sprocket and idler."""
    L, r, w = v.wheelbase, v.tyre_r, v.tyre_w
    y0, y1 = v.width / 2 - w, v.width / 2
    y = (y0 + y1) / 2
    m.boxes += [((L + 1.6 * r, w, 1.9 * r), (-L / 2, q * y, r)) for q in BOTH]
    if m.light:
        m.two(slab("TRACK", "rubber", F_loop(L, r, 4), SIDE, y0, y1, 0))
        return
    d, belt = .020, .018
    inner = F_loop(L, r, 14, r - d - belt)
    m.two(slab("TRACK", "rubber", lugs(L, r, d, .078, 1), SIDE, y0, y1, 0, holes=[inner]))
    q = r - d - belt - .003
    n = 22 if m.close else 14
    teeth = [(-L + q * (1 if i % 2 else .86) * math.cos(a), r + q * (1 if i % 2 else .86) * math.sin(a)) for i, a in enumerate(np.linspace(0, 2 * math.pi, n, endpoint=False))]
    m.two(slab("SPROCKET", "castiron", np.array(teeth), SIDE, y - .022, y + .022, .002), revolve("TRACK MOTOR", "chassis", [(0, -.05), (q * .62, -.05), (q * .62, w * .34), (q * .52, w * .40), (0, w * .40)], 30 if m.close else 16).moved(t=(-L, y, r)),
          revolve("IDLER", "castiron", [(0, -w * .24), (q * .4, -w * .24), (q * .5, -.03), (q, -.03), (q, .03), (q * .5, .03), (q * .4, w * .24), (0, w * .24)], 36 if m.close else 18).moved(t=(0, y, r)))
    o = rounded([(-L + q * .55, r - r * .26), (-q * .30, r - r * .26), (-q * .30, r + r * .22), (-L + q * .55, r + r * .34)], .04, 5)
    m.two(slab("TRACK FRAME", "chassis", o, SIDE, y - w * .27, y + w * .27, .008))
    rr = r * .25
    k = max(3, round(L / .34))
    m.two(*(revolve("TRACK ROLLER", "castiron", [(0, -w * .34), (rr, -w * .34), (rr, -w * .12), (rr * .7, -w * .10), (rr * .7, w * .10), (rr, w * .12), (rr, w * .34), (0, w * .34)], 20 if m.close else 12).moved(t=(x, y, d + belt + .0002 + rr)) for x in np.linspace(-L + q * .95, -q * .95, k)))
    m.two(tube("TRACK ROLLER", "castiron", [(-L * .48, y - w * .3, 2 * r - d - belt - .032), (-L * .48, y + w * .3, 2 * r - d - belt - .032)], .028, 14), rbox("TRACK ROLLER FOOT", "chassis", (.03, .05, r * .72), (-L * .48, y, r * 1.5), .002, 0))


def F_loop(L, r, n, R=None):
    R = R or r
    a = np.radians(np.linspace(90, -90, n))
    return np.array([(R * math.cos(t), r + R * math.sin(t)) for t in a] + [(-L - R * math.cos(t), r - R * math.sin(t)) for t in a])


# --------------------------------------------------------------------------------------------- the frame under the ring
@drawn("body", limits=(12000, 3000, 320))
def chassis(m, v):
    """The frame between the tracks: a narrow welded box, a beam across it at each end that the legs swing on, the cross tubes to the tracks, the ring."""
    P = T.stood(v)
    s = P.s
    L, r, w = v.wheelbase, v.tyre_r, v.tyre_w
    g = s.legs
    half = v.width / 2 - w - .035
    zd = g["z"] - .137                                                       # the brackets' discs stand on this
    x = [F.leg_pins(v)[k][4][0] for k in (0, 2)]
    y = P.y(g["y"])
    z0, zr = r * .80, v.ring[2]
    o = rounded([(x[1] - .07, zd - .045), (x[1] + .10, z0), (x[0] - .10, z0), (x[0] + .07, zd - .045), (x[0] + .07, zd - .002), (x[1] - .07, zd - .002)], [.01, .05, .05, .01, .01, .01], 5)
    m.add(slab("CHASSIS", "chassis", o, SIDE, -half, half, .006))
    m.box(x[1] - .07, x[0] + .07, half, z0, zd)
    e = .085
    for xx in x:                                                             # wide enough for the discs, round at its ends
        q = rounded([(xx - e, -y - e), (xx + e, -y - e), (xx + e, y + e), (xx - e, y + e)], e * .96, 9 if m.close else 4)
        d = max(0.0, abs(xx + L / 2) - e - L / 2)                             # how far beyond the track's wheel it begins: thin where it goes over the track
        t = min(.044, zd - (r + math.sqrt(max(r * r - d * d, 0.0))) - .007)
        m.add(slab("LEG BEAM", "chassis", q, TOP, zd - t, zd, .004), rbox("LEG BEAM", "chassis", (2 * e - .02, 2 * (half + .020), .044), (xx, 0, zd - .024), .004, 1))
    rx = v.ring[0]
    R = min(.27, v.width * .30)
    zs = max(zd - .03, 2 * r + .008) if R + .035 > half + .02 else zd - .03       # clear over the tracks
    m.add(revolve("RING SEAT", "chassis", [(0, zd - .03), (min(R + .035, half + .02), zd - .03), (min(R + .035, half + .02), zs), (R + .035, zs), (R + .010, zr - .075), (0, zr - .075)], 40 if m.close else 20 if m.near else 9, "z").moved(t=(rx, 0, 0)))
    T.ring_of(m, zr - .080, zr - .004, R, rx)
    if m.light:
        return
    for xx in (-L * .30, -L * .72):                                          # the tracks slide out on these a little
        m.add(rbox("TRACK BEAM", "blackpaint", (.09, v.width - w * 1.05, .07), (xx, 0, r * 1.02), .006, 1))
    zp = max(zd + .012, 2 * r + .022)                                         # a step: up from the frame's top, out over the track
    m.two(tube("STEP", "zinc", bent([(x[1] + .20, half - .02, zd - .008), (x[1] + .20, half - .02, zp), (x[1] + .20, half + .06, zp), (x[1] + .42, half + .06, zp), (x[1] + .42, half - .02, zp), (x[1] + .42, half - .02, zd - .008)], .012, 2), .010, 8))
    for q, xx in ((1, x[0]), (-1, x[1])):
        c = xx + q * (e + .02)
        m.two(slab("TIE DOWN EYE", "signal", rounded([(xx + q * (e - .02), .10 - .03), (c + q * .02, .10 - .03), (c + q * .02, .10 + .03), (xx + q * (e - .02), .10 + .03)][::q], .018, 4), TOP, zd - .030, zd - .018, .002, holes=[circle(c, .10, .013, 14)]))
    signs(m, [("hook", .05, (-L / 2 - .1, half, (z0 + zd) / 2 + .02), (0, 1, 0))])


# --------------------------------------------------------------------------------------------- what turns
@drawn("body", limits=(42000, 9000, 620))
def house(m, v):
    """The turntable: its plate, the two ears that hold the lower arm, the foot of its cylinder, a painted cover on each side: batteries on the left, engine and oil on the right."""
    P = T.stood(v)
    s, a, zr = P.s, P.s.arms, v.ring[2]
    side = [(P.x(x), P.z(z)) for x, z in s.hood]
    half, slot = P.y(s.plan[0][1]), s.slot[1]
    x0, x1, z0, z1 = side[0][0], side[1][0], side[0][1], side[3][1]
    A = (P.x(a["A"][0]), P.z(a["A"][1]))
    F_ = F.ram_foot(P)
    tb = F.tb_of(s)
    plate = rounded([(x0 + .02, -half + .03), (x1 - .02, -half + .03), (A[0] + .13, -tb - .05), (A[0] + .13, tb + .05), (x1 - .02, half - .03), (x0 + .02, half - .03)], [.10, .08, .04, .04, .08, .10], 7)
    m.add(slab("TURNTABLE", "chassis", plate, TOP, zr, zr + .045, .005))
    n = 24 if m.close else 14 if m.near else 7
    o = hull([(*A, .070), (F_[0] - .05, zr + .07, .035), (A[0] + .10, zr + .06, .03), (F_[0], F_[1], .05)], n)
    for q in BOTH:
        m.add(slab("RISER FOOT EAR", "body", o, SIDE, q * tb - .010, q * tb + .010, .003))
        m.add(tube("RISER FOOT BOSS", "body", [(A[0], q * (tb + .006), A[1]), (A[0], q * (tb + .020), A[1])], .046, 20 if m.close else 9))
    m.add(rbox("RISER FOOT WEB", "body", (.014, 2 * tb, (A[1] - zr) * .55), (A[0] + .085, 0, zr + .04 + (A[1] - zr) * .29), .003, 1))
    pins(m, [(*A, .022), (*F_, .018)], -tb, tb, "RISER FOOT PIN")
    skins = F.covers(m, side, half, slot)
    if m.light:
        return
    b = min(z1 - z0, .4)
    for q in BOTH:                                                           # air slots, a latch, the name, a warning
        at = lambda x, z: (x, q * T.side_at(skins[q], (x, z), half + .02, q), z)                                    # noqa: E731,B023
        z = z0 + b * .46
        xv = x0 + .26 if q < 0 else x0 + .22
        m.add(vents(*F.leaning(skins[q], xv, z, half + .02, q, b * .42), (1, 0, 0), .22, b * .42, 6 if m.close else 4))
        m.add(slab("HOOD LATCH", "blackpaint", rect(x1 - .26, z0 + .035, x1 - .18, z0 + .065, .010, 4), SIDE, *sorted((q * (abs(at(x1 - .22, z0 + .05)[1]) - .02), q * (abs(at(x1 - .22, z0 + .05)[1]) + .005))), .002))
        signs(m, [("warn", .055, at(x1 - .14, z), (0, q, 0))])
    p = T.side_at(skins[1], (x1 - .30, z0 + b * .5), half + .02, 1)
    lower_controls(m, (x1 - .32, p + .001, z0 + b * .52), (0, 1, 0), .20, .15)
    zl = z0 + b * .52 - .120                                                  # under it which leg stands
    F.leg_lamps(m, (x1 - .32, T.side_at(skins[1], (x1 - .32, zl), half + .02, 1) + .001, zl), (0, 1, 0))
    badge(m, (x1 - .33, -T.side_at(skins[-1], (x1 - .33, z0 + b * .5), half + .02, -1), z0 + b * .5), (0, -1, 0), .07)
    x = v.ring[0] - .34                                                      # between the covers, under the arm: the valve block with its hoses
    zt = zr + .045
    m.add(rbox("VALVE BLOCK", "zinc", (.20, 2 * slot - .10, .08), (x, 0, zt + .04), .005, 1), *(revolve("VALVE COIL", "blackpaint", [(0, 0), (.018, 0), (.018, .045), (0, .045)], 14, "z").moved(t=(x - .07 + .045 * k, 0, zt + .08)) for k in range(4 if m.close else 2)))
    root = F.way_up(P)["root"]                                               # its lines to the arm: under the arm's foot, up on the outside of its left plate
    S.port(m, root, (0, 0, 1), tb + .010)
    yi = tb - .035
    S.pair(m, [(x + .112, yi - .02, zt + .04), (x + .16, yi - .02, zt + .04), (F_[0] - .10, yi, zt + .012), (A[0] + .16, yi, zt + .012), (A[0] + .16, root[1], zt + .02), (root[0], root[1], zt + .06), (root[0], root[1], root[2] - .012)], bend=.03, mat="hose")
    if m.close:                                                              # and down through the ring to tracks and legs
        m.add(revolve("SWIVEL", "castiron", [(0, 0), (.045, 0), (.045, .05), (.030, .06), (0, .06)], 24, "z").moved(t=(v.ring[0], -.03, zt)), *(S.run([(x + .10, -.055 + .024 * k, zt + .055), (v.ring[0] - .12, -.055 + .024 * k, zt + .055), (v.ring[0] - .045, -.042 + .012 * k, zt + .034)], .007) for k in range(3)))


MODULES = (
    Body("spider_house", "Turntable with its covers", house, asks=F.ASKS, base="spider_chassis", budget=(42000, 9000, 620)),
    Shape("spider_chassis", "Frame between the tracks", chassis, asks=(*F.ASKS, "tyre_r", "tyre_w"), budget=(12000, 3000, 320)),
    Run("spider_tracks", "Rubber tracks", tracks, asks=("wheelbase", "width", "tyre_r", "tyre_w"), tracks=True, steers=("skid",), budget=(16000, 4200, 420)))
