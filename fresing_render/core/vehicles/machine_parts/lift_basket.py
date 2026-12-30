"""The basket of a boom lift, a spider or a trailer lift (task 0891d, round 2): its cage with a way in that opens – a gate that swings inward between the broken rail's posts, or on a small one a bar
that slides up on two rods inside the posts –, eyes for the harness on saddles bolted to the floor's frame, the foot switch on its gasket, the console with its two different grips, the box for the papers.

0 = the middle of the rear edge at the floor's underside, x forward, y left, z up. Rail, toe board and floor bars are ``_people``'s; its numbers (1.10 m, a middle rail, 0.15 m) hold here too."""
from __future__ import annotations

import math

import numpy as np

from ._lift import BOTH, FLAT, K, SIDE, bent, bolt, few, laid, rbox, revolve, rounded, signs, slab, tube, unit
from ._people import HIGH, R_MID, R_TOP, grating, rail, railing, toe

EDGE = .022                              # the posts' and the frame's middle from the basket's edge
INSIDE = .045                            # a guided bar and its rods: so far inside the posts
EYE_Y, EYE_X = .13, .085                 # an anchor's middle from the frame's side beam, from the rear edge
DECK = .067                              # the floor's top over its frame's underside


def opening(D) -> tuple:
    """Where the way in is, along the basket's left side: its two posts."""
    half = min(.30, D * .39)
    return D / 2 - half, D / 2 + half


def cage(m, W, D, x0, z0, entry="gate"):
    """Floor, frame, rails, toe board, the way in on the left, the two anchors."""
    y, a, b = W / 2 - EDGE, x0 + EDGE, x0 + D - EDGE
    corners = [(a, -y), (b, -y), (b, y), (a, y)]
    m.add(*(rbox("BASKET FRAME", "body", (D, .045, .045), (x0 + D / 2, q * y, z0 + .0225), .004, 1) for q in BOTH), *(rbox("BASKET FRAME", "body", (.045, W - .089, .045), (x, 0, z0 + .0225), .004, 1) for x in (a, x0 + D / 2, b)))
    if m.light:
        grating(m, x0 + .02, x0 + D - .02, -y, y, z0 + DECK)
        railing(m, corners, z0 + .04, closed=True, mid=HIGH * .5, bend=0)
        return
    cut, ye = .062, y - EYE_Y                                                 # the floor's bars are cut out round the anchors
    grating(m, x0 + EYE_X + .035, x0 + D - .02, -y, y, z0 + DECK)
    for p, q in ((-y, -ye - cut), (-ye + cut, ye - cut), (ye + cut, y)):
        if q - p > .03:
            n = max(2, round((q - p) / (.045 if m.close else .09)))
            m.add(*(rbox("GRATING", "galv", (EYE_X + .017, .004, .025), (x0 + .02 + (EYE_X + .015) / 2, u, z0 + DECK - .0125), 0, 0) for u in np.linspace(p + .02, q - (.004 if q < y else .02), n)))
    top, mid = z0 + .04 + HIGH, z0 + .04 + HIGH * .5
    s0, s1 = (x0 + c for c in opening(D))
    ring = [corners[3], corners[0], corners[1], corners[2]]
    if entry == "gate":                                                      # both rails end at the entry's posts
        rail(m, [(*p, top) for p in ((s0, y), *ring, (s1, y))], R_TOP, "body", "body", .055)
    else:                                                                    # low machines: one stoops under the top rail
        c = ((a + b) / 2, y)
        rail(m, [(*p, top) for p in (c, *ring, c)], R_TOP, "body", "body", .07)
    rail(m, [(*p, mid) for p in ((s0, y), *ring, (s1, y))], R_MID, "body", "body", .055)
    inner = [(a, y * .33), (a, -y * .33), (b, y * .33), (b, -y * .33)] if W > 1.4 else [(b, 0)]
    for p in [(x + (.02 if x == a else -.02), q - math.copysign(.02, q)) for x, q in corners] + inner + [(s0, y), (s1, y)]:
        m.add(tube("RAILING", "body", [(*p, z0 + .04), (*p, top)], R_TOP * .92, 12 if m.close else 7))
    t, c = .024, np.array([(a + b) / 2, 0.0])                                 # the toe board stands just inside the posts
    toe(m, [c + (np.array(p) - c) * [1 - t / (D / 2), 1 - t / (W / 2)] for p in ((s0, y), *ring, (s1, y))], z0 + .058)
    (gate if entry == "gate" else guided)(m, s0, s1, y, z0, top, mid)
    for q in BOTH:
        anchor(m, x0, q * ye, z0)


def gate(m, s0, s1, y, z0, top, mid):
    """A small door between the two posts, flush with the rails and hung on the rear one by two barrel hinges; it opens inward only: a stop on the other post. A sprung catch, a grip in the colour one looks for."""
    a, b, r = s0 + .040, s1 - .036, .0145
    z1, z2 = z0 + .20, top - .012
    o = bent([((a + b) / 2, y, z1), (a, y, z1), (a, y, z2), (b, y, z2), (b, y, z1), ((a + b) / 2, y, z1)], .045, 7)
    m.add(tube("BASKET GATE", "body", o, r, 16 if m.close else 7), tube("BASKET GATE", "body", [(a, y, mid), (b, y, mid)], r * .9, 16 if m.close else 6))
    m.add(rbox("GATE TOE BOARD", "body", (b - a + .010, .004, .110), ((a + b) / 2, y - .012, z0 + .127), .001, 1), *(rbox("GATE TOE BOARD", "body", (.030, .006, .075), (x, y - .013, z0 + .197), .001, 0) for x in (a + .02, b - .02)))
    for z in (z0 + .33, top - .20):                                          # hinges: a barrel round a pin that stands on two tabs of the post
        x = (s0 + a) / 2 + .001
        m.add(tube("GATE HINGE", "zinc", [(x, y - .012, z - .030), (x, y - .012, z + .030)], .011, 14 if m.close else 7), rbox("GATE HINGE", "zinc", (a - x + .004, .006, .040), ((a + x) / 2, y - .012, z), .001, 0),
              *(rbox("GATE HINGE", "zinc", (x - s0 + .012, .016, .006), ((x + s0) / 2, y - .010, z + e * .034), .001, 0) for e in BOTH))
    zc = top - .16
    m.add(rbox("GATE CATCH", "zinc", (.030, .022, .050), (b + .004, y - .022, zc), .003, 1), tube("GATE CATCH", "zinc", [(b + .010, y - .020, zc), (s1 - .012, y - .020, zc)], .006, 10 if m.close else 6),
          rbox("GATE KEEPER", "zinc", (.012, .040, .044), (s1 - .015, y - .022, zc), .002, 1), rbox("GATE STOP", "body", (.030, .006, .040), (s1 - .026, y + .017, z0 + .55), .001, 1))
    g = bent([(b - .012, y - .012, zc + .055), (b - .012, y - .055, zc + .055), (b - .012, y - .055, zc - .055), (b - .012, y - .012, zc - .055)], .018, 4)
    m.add(tube("GATE HANDLE", "signal", g, .008, 10 if m.close else 6))


def guided(m, s0, s1, y, z0, top, mid):
    """A bar across the way in that one lifts to get in: its two bushes slide on upright rods that stand on tabs inside the posts; it rests on rubber, a stop above."""
    yi, zb = y - INSIDE, mid
    for x in (s0, s1):
        m.add(tube("GATE ROD", "zinc", [(x, yi, zb - .055), (x, yi, top - .055)], .007, 10 if m.close else 6))
        m.add(*(rbox("GATE ROD TAB", "body", (.022, INSIDE - .004, .006), (x, y - INSIDE / 2 - .004, z), .001, 0) for z in (zb - .050, top - .060)))
        m.add(revolve("GATE BUFFER", "rubber", [(0, 0), (.015, 0), (.015, .022), (0, .022)], 14 if m.close else 7, "z").moved(t=(x, yi, zb - .044)))
        m.add(tube("GATE BUSH", "signal", [(x, yi, zb - .021), (x, yi, zb + .026)], .0165, 14 if m.close else 8))
    m.add(tube("BASKET GATE", "signal", [(s0, yi, zb), (s1, yi, zb)], .0130, 12 if m.close else 7))


def anchor(m, x0, y, z0):
    """Where a harness hooks on: a steel saddle bolted down on the floor frame's rear beam, its upright with the eye just inside the toe board; the hook's sign on it and over it."""
    z = z0 + .045
    m.add(rbox("ANCHOR SADDLE", "zinc", (EYE_X + .020, .055, .008), (x0 + .004 + (EYE_X + .020) / 2, y, z + .004), .002, 1))
    x = x0 + EYE_X
    m.add(rbox("ANCHOR SADDLE", "signal", (.012, .050, .040), (x, y, z + .026), .002, 1))
    if m.close:
        P = [(x, y + .021 * math.cos(a), z + .058 + .021 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
        m.add(tube("HARNESS EYE", "signal", P, .0055, 8, closed=True), *(bolt((x0 + EDGE, y + e * .017, z + .008), (0, 0, 1), .010) for e in BOTH))
        signs(m, [("hook", .045, (x0 + .0495, y, z0 + .160), (1, 0, 0))])


def foot_switch(m, x, y, z0):
    """The switch one stands on while the arms move, open to the front where he stands: on a rubber gasket, bolted through the floor; its tread swings under a hood."""
    if m.light:
        return
    z, w = z0 + DECK, .13
    m.add(rbox("SWITCH GASKET", "rubber", (.180, w + .016, .006), (x + .080, y, z + .003), .002, 1))
    side = rounded([(x, z + .006), (x + .150, z + .006), (x + .150, z + .024), (x + .096, z + .092), (x, z + .070)], [.002, .002, .004, .016, .012], 3)
    if not m.close:
        m.add(slab("FOOT SWITCH", "blackpaint", side, SIDE, y - w / 2, y + w / 2, .003))
        return
    m.add(*(slab("FOOT SWITCH", "blackpaint", side, SIDE, y + e * (w / 2 - .002) - .002, y + e * (w / 2 - .002) + .002, .001) for e in BOTH), rbox("FOOT SWITCH", "blackpaint", (.152, w, .005), (x + .075, y, z + .0085), .001, 0))
    roof = [(x, z + .012), (x, z + .070), (x + .096, z + .092), (x + .118, z + .064), (x + .115, z + .061), (x + .094, z + .087), (x + .004, z + .066), (x + .004, z + .012)]
    m.add(slab("FOOT SWITCH", "blackpaint", roof, SIDE, y - w / 2 + .001, y + w / 2 - .001, 0))
    m.add(slab("SWITCH TREAD", "rubber", [(x + .030, z + .020), (x + .158, z + .034), (x + .157, z + .043), (x + .029, z + .029)], SIDE, y - w / 2 + .012, y + w / 2 - .012, .002), tube("SWITCH PIN", "zinc", [(x + .034, y - w / 2, z + .024), (x + .034, y + w / 2, z + .024)], .004, 8))
    m.add(*(bolt((x + dx, y + e * (w / 2 - .014), z + .011), (0, 0, 1), .007) for dx in (.016, .134) for e in BOTH))


def papers(m, x0, y, rail_z):
    """The box for the machine's papers on the rear rails: a lid on a hinge, a mark on it."""
    if m.light:
        return
    z0, z1, x = rail_z - .565, rail_z - .265, x0 + .045
    m.add(rbox("BOX BRACKET", "blackpaint", (.016, .20, .05), (x0 + .040, y, z0 + .028), .002, 0))
    m.add(rbox("MANUAL BOX", "blackpaint", (.055, .24, z1 - z0), (x + .029, y, (z0 + z1) / 2), .008, 2))
    if not m.close:
        return
    m.add(rbox("MANUAL BOX LID", "blackpaint", (.062, .250, .052), (x + .029, y, z1 - .018), .007, 2), tube("MANUAL BOX HINGE", "zinc", [(x - .002, y - .10, z1 + .006), (x - .002, y + .10, z1 + .006)], .004, 8))
    n, z = x + .0572, (z0 + z1) / 2 - .020                                      # a sheet of paper with its corner folded, white on dark
    leaf = lambda pts, mat, h: laid(slab("MANUAL BOX MARK", mat, pts, FLAT, 0, h, 0), K.against((n, y, z), (1, 0, 0)))                                     # noqa: E731
    m.add(leaf([(-.030, -.045), (.030, -.045), (.030, .025), (.012, .045), (-.030, .045)], "plate_white", .0006), *(leaf([(-.020, v), (.020 if v < .02 else .002, v), (.020 if v < .02 else .002, v + .005), (-.020, v + .005)], "ink", .0010) for v in (-.030, -.014, .002, .022)))


# --------------------------------------------------------------------------------------------- the console
def console(m, at, w, sticks=2, guard=True, d=.22, h=.17):
    """The box he drives it from, ``at`` = the middle of its underside, on the rail behind him who looks backwards: its slanting face with a tall grip to drive and a short one for the boom, each in
    its own boot, a red button in a yellow collar, switches, two warning lamps under a lip. ``sticks`` 3 = an old one: a row of plain levers."""
    n0 = len(m.parts)
    at = np.asarray(at, float)
    R = np.array([[-1.0, 0, 0], [0, -1.0, 0], [0, 0, 1.0]])
    if m.light:
        m.add(rbox("CONTROL BOX", "plastic", (d, w, h * .85), at + [0, 0, h * .43], 0, 0))
        return
    m.add(slab("CONTROL BOX", "plastic", rounded([(-d / 2, 0), (d / 2, 0), (d / 2, h), (d / 2 - .05, h), (-d / 2, h * .62)], .018, 4), SIDE, -w / 2, w / 2, .006))
    s0, s1 = np.array([-d / 2, h * .62]), np.array([d / 2 - .05, h])
    along = unit(*(s1 - s0))
    up = np.array([-along[1], along[0]])
    F = (np.stack([[0, -1.0, 0], [along[0], 0, along[1]], [up[0], 0, up[1]]], 1), np.array([(s0[0] + s1[0]) / 2, 0, (s0[1] + s1[1]) / 2]))
    long = float(np.linalg.norm(s1 - s0))
    q = lambda u, v, z=0.0: F[0] @ np.array([u, v, z]) + F[1]                                                          # noqa: E731
    put = lambda p, u, v, z=.0012: p.moved(F[0], q(u, v, z))                                                             # noqa: E731
    m.add(put(slab("CONTROL FACE", "ink", rounded([(-w / 2 + .012, -long / 2 + .010), (w / 2 - .012, -long / 2 + .010), (w / 2 - .012, long / 2 - .010), (-w / 2 + .012, long / 2 - .010)], .010, 3), FLAT, -.002, 0, 0), 0, 0))
    n = 20 if m.close else 10
    boot = lambda r: revolve("LEVER BOOT", "rubber", [(0, 0), (r, 0), (r * .96, .006), (r * .66, .013), (r * .70, .019), (r * .44, .028), (r * .44, .036), (0, .036)], n, "z")          # noqa: E731
    if sticks == 3:
        for u in (-.32 * w, 0.0, .32 * w):
            m.add(put(boot(.022), u, .018), put(revolve("LEVER", "plastic", [(0, .030), (.007, .030), (.007, .070), (.014, .078), (.016, .090), (0, .102)], n, "z"), u, .018))
        stop = -.16 * w
    else:
        rb = min(.034, w * .078)
        u0, u1 = -w * .33, w * .33
        grip = [(0, .030), (.010, .030), (.010, .052), (.0155, .062), (.0155, .065), (.0155, .115), (.0155, .118), (.0175, .132), (.0165, .150), (0, .154)]
        m.add(put(boot(rb), u0, .012), put(revolve("LEVER", "plastic", grip, 32 if m.close else n, "z"), u0, .012), put(boot(rb * .9), u1, .012), put(revolve("LEVER", "plastic", [(0, .030), (.008, .030), (.008, .052), (.017, .062), (.019, .076), (.014, .090), (0, .094)], n, "z"), u1, .012))
        m.add(*few([put(rbox("LEVER SWITCH", "signal", (.010, .020, .005), (0, 0, 0), .002, 1), u0, .012, .1560)]))           # the rocker on the tall one steers
        if m.close:                                                          # the ways each one moves, printed round its boot
            for u, turns in ((u0, (0, 180)), (u1, (90, -90))):
                for t in turns:
                    a = np.radians(t + np.linspace(-38, 38, 9))
                    P = np.stack([np.cos(a), np.sin(a)], 1)
                    m.add(put(slab("CONTROL MARK", "white", [*(P * (rb + .010)), *(P[::-1] * (rb + .0075))], FLAT, 0, .0006, 0), u, .012))
        stop = 0.0
    m.add(put(revolve("STOP COLLAR", "signal", [(0, 0), (.029, 0), (.028, .004), (0, .004)], n + 4, "z"), stop, .020), put(revolve("STOP BUTTON", "gasred", [(0, 0), (.011, 0), (.011, .012), (.019, .014), (.020, .021), (.014, .026), (0, .027)], n, "z"), stop, .020))
    if m.close:
        for k in range(5):
            m.add(put(rbox("SWITCH", "plastic" if k % 2 else "zinc", (.012, .020, .009), (0, 0, .0045), .002, 1), (-.16 + .08 * k) * w, -.055))
        for u in (-.055, .055):
            m.add(put(revolve("LAMP LENS", "lens_amber" if u < 0 else "lens_red", [(0, 0), (.0065, 0), (.0055, .004), (0, .005)], 14, "z"), u, long / 2 - .030))
        m.add(rbox("CONTROL LIP", "plastic", (.036, .17, .005), (d / 2 - .064, 0, h + .010), .002, 1), rbox("CONTROL LIP", "plastic", (.005, .17, .014), (d / 2 - .046, 0, h + .004), .001, 0))
    if guard:
        g = [q(-w / 2 + .022, .062, -.02), q(-w / 2 + .022, .074, .165), q(w / 2 - .022, .074, .165), q(w / 2 - .022, .062, -.02)]
        m.add(tube("LEVER GUARD", "body", bent(g, .045, 5), .008, 10 if m.close else 6))
    m.parts[n0:] = [p.moved(R, at) for p in m.parts[n0:]]
