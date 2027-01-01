"""The bodies of the two smaller dumpers on tracks (task 0891f, round 2): the one that is walked behind, the one whose whole top turns.

Read off the drawings of a 1.2-tonner and a 2.5-tonner (tasks/0891/REF-dumpers.md): metres from the track's front wheel, over the ground; ``k`` = this one's size against them.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, cross, m3, prism, rbox
from . import dumper_forms as D
from ._kit import Bench, Body, Field, Mount, Option, Place, Shape
from .bodies import SIZES
from .earth_cabs import driver


def at(k, pts):
    return np.asarray(pts, float) * k


def soft(P, r, n=6):
    return rounded(P, r, pick(n, 2, 1)) if X.near() else np.asarray(P, float)


# ------------------------------------------------------------------------------------------------- walked behind
HOOD = ((-1.030, .880), (-1.480, .872), (-1.505, .765), (-1.505, .300), (-1.135, .300), (-.985, .580))
POST = ((-.925, .470), (-.945, .600), (-1.092, 1.180), (-1.125, 1.215), (-1.185, 1.215), (-1.190, 1.170), (-1.035, .590), (-1.150, .310), (-1.120, .262), (-1.085, .262))


@drawn
def small_body(v):
    b, near = Bench(v), X.near()
    k = dict(v.n)["k"]
    W = v.width / 2
    yi, yh = W - v.tyre_w - .025, W - .045
    S = lambda n, m, P, y0, y1, r=.004, seg=1: X.slab(n, m, K._ccw(np.asarray(P)), SIDE, *sorted((y0, y1)), pick(r, 0, 0), seg=seg)      # noqa: E731
    # ---- the frame: two plates between the tracks, joined; what joins them to the tracks' frames
    P = soft(at(k, [(.080, .325), (.080, .480), (-.940, .485), (-1.090, .285), (-1.505, .285), (-1.505, .195), (-1.080, .195), (-.900, .285), (-.700, .300)]), .02 * k, 3)
    for s in BOTH:
        b.add(S("FRAME", "greypaint", P, s * (yi - .012), s * yi))
    b.add(X.slab("FRAME", "greypaint", at(k, [(-.95, -yi / k), (.078, -yi / k), (.078, yi / k), (-.95, yi / k)]), TOP, .468 * k, .480 * k, 0, holes=[at(k, [(-.86, -.075), (-.18, -.075), (-.18, .075), (-.86, .075)])] if near else ()), rbox("FRAME", "greypaint", (.012, 2 * yi, .13 * k), (.072 * k, 0, .410 * k), 0, 0))
    for s in BOTH if near else ():
        b.add(rbox("OIL TANK", "blackpaint", (.30 * k, yi - .090 * k, .14 * k), (-.45 * k, s * (yi + .070 * k) / 2, .400 * k), pick(.02, 0, 0), pick(4, 1, 1)))
    for x in (-.24, -.66):
        b.add(tube("CROSS TUBE", "greypaint", [(x * k, -(W - .5 * v.tyre_w), .285 * k), (x * k, W - .5 * v.tyre_w, .285 * k)], .034 * k, pick(18, 7, 4)))
    if near:                                                          # what the tipping cylinder stands on
        b.add(tube("CYLINDER BEAM", "greypaint", [(-.780 * k, -yi, .318 * k), (-.780 * k, yi, .318 * k)], .022 * k, pick(16, 7, 4)))
    # ---- behind the tracks the floor it all stands on, as wide as the hood
    o = at(1, [(-1.505 * k, -yh), (-1.120 * k, -yh), (-1.120 * k, yh), (-1.505 * k, yh)])
    b.add(X.slab("CHASSIS", "greypaint", soft(o, .04 * k, 5), TOP, .205 * k, .298 * k, pick(.006, 0, 0), seg=1))
    # ---- the hood: a soft block, its front leaning along the post; a window of holes in its sides, three slots behind
    r = np.array([.05, .115, .05, .03, .03, .06]) * k
    skin = D.curved(at(k, HOOD), r, SIDE, -yh, yh, .055 * k)
    if near:
        dark = D.curved(at(k, [(a + (.012 if a < -1.3 else -.012), z + (.012 if z < .5 else -.012)) for a, z in HOOD]), np.maximum(r - .012 * k, .01), SIDE, -yh + .012, yh - .012, .045 * k)
        win = D.window(at(k, [(-1.115, .770), (-1.380, .770), (-1.400, .740), (-1.400, .505), (-1.370, .470), (-1.240, .470), (-1.105, .635)]), np.array([.03, .05, .03, .04, .05, .06, .06]) * k)
        C = None
        for s in BOTH:
            c = D.cut(win, SIDE, s * (yh - .06), s * 2)
            C = c if C is None else C + c
            if K.close():                                             # the holes of its sheet, row by row
                lo, hi = win.min(0), win.max(0)
                q = .0205 * k
                sheet = cross(win)
                rows_ = []
                for i, z in enumerate(np.arange(lo[1] + q * .7, hi[1], q * .87)):
                    for x in np.arange(lo[0] + q * (.5 + .5 * (i % 2)), hi[0], q):
                        rows_.append(K.circle(x, z, .37 * q, 7))
                holes = m3.CrossSection([np.asarray(h) for h in rows_])
                b.add(D.piece("HOOD MESH", "blackpaint", prism(sheet - holes, SIDE, *sorted((s * (yh - .004), s * (yh - .008)))), 20))
        for z in (.700, .585, .470):
            c = D.cut(D.window(at(k, [(-.215, z - .040), (.215, z - .040), (.215, z + .040), (-.215, z + .040)]), .016 * k), FRONT, -1.6 * k, -1.44 * k)
            C = C + c
            b.add(*few(*(rbox("LOUVRE", "blackpaint", (.006, .42 * k, .012 * k), (-1.488 * k, 0, (z + d) * k), 0, 0) for d in (-.022, 0, .022))))
        b.add(D.piece("HOOD", "body", skin - C, 32, 2, tol=.00002), D.piece("HOOD INSIDE", "dark", dark ^ C))
    else:
        b.add(D.piece("HOOD", "body", skin))
    # ---- the post on each side: from the frame up along the hood to the levers
    for s in BOTH if near else (1, -1):
        b.add(S("POST", "greypaint", soft(at(k, POST), np.array([.02, .08, .03, .03, .03, .04, .06, .05, .02, .02]) * k, 5) if near else at(k, POST), s * (yh - .005), s * (yh + .016)))
        if near:
            b.add(X.revolve("LIFTING HOLE", "blackpaint", [(0, -.0125), (.020 * k, -.0125), (.020 * k, .0125), (0, .0125)], pick(18, 8, 4), "y", 40).moved(t=(-1.128 * k, s * (yh + .0055), 1.165 * k)))
    b.add(tube("POST PIPE", "greypaint", [(-.965 * k, -yh, .56 * k), (-.965 * k, yh, .56 * k)], .020 * k, pick(14, 6, 4)))
    b.add(X.slab("HOOD GUARD", "blackpaint", [(-yh + .02, .48 * k), (yh - .02, .48 * k), (yh - .02, .60 * k), (-yh + .02, .60 * k)], FRONT, -.952 * k, -.944 * k, 0))
    # ---- the box with the levers on top of the hood, the badge
    b.add(X.pressed("LEVER BOX", "greypaint", at(k, [(-1.090, .86), (-1.102, 1.070), (-1.262, 1.070), (-1.235, .86)]), .02 * k, SIDE, -.235 * k, .235 * k, .016 * k, pick(5, 2, 1), pick(3, 1, 1)))
    if near:
        b.add(X.pressed("LEVER BOX", "body", at(k, [(-1.080, 1.066), (-1.090, 1.094), (-1.330, 1.112), (-1.345, 1.082), (-1.260, 1.060)]), np.array([.012, .012, .015, .012, .02]) * k, SIDE, -.285 * k, .285 * k, .010 * k, pick(4, 1, 1), pick(3, 1, 1)))
        b.add(*few(rbox("DIALS", "gloss", (.004, .11 * k, .07 * k), (-1.248 * k, .09 * k, .98 * k), 0, 0), *(X.revolve("SWITCH", "gasred" if i == 1 else "ink", [(0, 0), (.011, 0), (.011, .010), (0, .014)], 14, "x", 50).moved(np.diag([-1.0, 1, -1]), (-1.250 * k, (-.06 - .05 * i) * k, .985 * k)) for i in range(3))))
        b.add(X.revolve("TANK CAP", "blackpaint", [(0, 0), (.032, 0), (.032, .020), (.026, .028), (0, .028)], pick(22, 9, 4), "z", 40).moved(t=(-1.36 * k, -.21 * k, .872 * k)), X.pipe([(-1.33 * k, .23 * k, .84 * k), (-1.33 * k, .23 * k, .985 * k), (-1.385 * k, .23 * k, 1.01 * k)], .017, .04, "steel", "EXHAUST", False, 5)[0])
    if K.close():
        for s in BOTH:
            b.add(*X.badge(f"FR {v.lifts:g}", -1.40 * k, -1.08 * k, .795 * k, .840 * k, s * (yh - .0005), s, .045 * k))
    b.boxes = [((.52 * k, 2 * yh, .58 * k), (-1.24 * k, 0, .59 * k)), ((1.0 * k, 2 * yi, .14 * k), (-.44 * k, 0, .41 * k))]
    return b.done()


def grip(v) -> float:
    """How high one's hands are."""
    return max(1.262 * dict(v.n)["k"], 1.08)


@drawn
def walk_bars(v):
    """What one steers it with walking behind: a hoop round the levers, two of them for the tracks; a plate to stand on."""
    b, near = Bench(v), X.near()
    k, yh, z = dict(v.n)["k"], v.width / 2 - .045, grip(v)
    y = yh + .006
    zp = 1.17 * k
    hoop = [(-1.150 * k, y, zp), (-1.158 * k, y, z), (-1.375 * k, y - .03, z + .012), (-1.375 * k, -y + .03, z + .012), (-1.158 * k, -y, z), (-1.150 * k, -y, zp)]
    b.add(X.pipe(hoop, .015, .07, "blackpaint", "HANDLE BAR", False, 7)[0] if near else tube("HANDLE BAR", "blackpaint", hoop[1:-1], .015, 4))
    if near:
        b.add(tube("GRIP", "rubber", [(-1.375 * k, -y + .11, z + .012), (-1.375 * k, y - .11, z + .012)], .019, pick(16, 7, 4)))
        zb = 1.100 * k
        for yy, h, m in ((-.17, .13, "plastic"), (-.07, .13, "plastic"), (.06, .10, "gasred"), (.16, .10, "plastic")):
            c = np.array([-1.215 * k, yy * k, zb])
            b.add(X.revolve("LEVER BOOT", "rubber", [(0, -.006), (.032, -.006), (.030, .010), (.022, .016), (.024, .026), (.014, .034), (.016, .042), (0, .050)], pick(16, 8, 4), "z", 50).moved(t=c), tube("LEVER", "blackpaint", [c + [0, 0, .03], c + [-.02, 0, h - .02]], .006, pick(8, 4, 3)), tube("LEVER KNOB", m, [c + [-.017, 0, h - .045], c + [-.021, 0, h - .015], c + [-.024, 0, h + .012]], pick([.011, .017, .010], .015, .015), pick(12, 6, 4)))
    if v.step == "step":
        x0, z0 = -1.525 * k, .262 * k
        long, half = .375, .245
        b.add(X.slab("STEP", "greypaint", soft([(x0 - long, -half + .06), (x0 - long + .06, -half), (x0, -half), (x0, half), (x0 - long + .06, half), (x0 - long, half - .06)], .03, 4), TOP, z0 - .012, z0, pick(.003, 0, 0), seg=1))
        for s in BOTH:
            b.add(X.slab("STEP ARM", "greypaint", K._ccw(np.array([(x0 - .22, z0 - .010), (x0 + .02, z0 - .010), (x0 + .05, .215 * k), (x0 + .02, .205 * k), (x0 - .22, z0 - .028)])), SIDE, *sorted((s * .18, s * .195)), 0))
        if near:
            b.add(X.slab("STEP TREAD", "rubber", soft([(x0 - long + .025, -half + .075), (x0 - long + .07, -half + .025), (x0 - .03, -half + .025), (x0 - .03, half - .025), (x0 - long + .07, half - .025), (x0 - long + .025, half - .075)], .02, 3), TOP, z0 - .002, z0 + .005, 0), tube("STEP HINGE", "zinc", [(x0 + .008, -.22, z0 - .006), (x0 + .008, .22, z0 - .006)], .010, pick(10, 5, 3)))
    b.boxes = [((.25 * k, 2 * y, .08), (-1.26 * k, 0, z))]
    return b.done()


# ------------------------------------------------------------------------------------------------- the one whose top turns
RING = -.94                                                           # its middle


@drawn
def under(v):
    """Between the tracks: a box with four arms to the tracks' frames, the ring its top turns on."""
    b, near = Bench(v), X.near()
    k = dict(v.n)["k"]
    x, _y, z = v.ring
    y0, w = (v.width - v.tyre_w) / 2, v.tyre_w
    R, zr = .36 * k, z - .060 * k
    b.add(X.revolve("TURNING RING", "castiron", [(.7 * R, 0), (R, 0), (R, .022), (R * .97, .026), (R * .97, z - zr - .004), (.7 * R, z - zr - .004), (.7 * R, 0)], pick(56, 22, 7), "z", 40).moved(t=(x, 0, zr)))
    b.add(*few([X.screw((x + R * .985 * math.cos(a), R * .985 * math.sin(a), zr + .024), (0, 0, 1), .011) for a in np.arange(18) * math.pi / 9]))
    b.add(X.slab("UNDERCARRIAGE", "greypaint", K.circle(x, 0, R * 1.06, pick(48, 20, 8)), TOP, zr - .10 * k, zr, pick(.006, 0, 0), seg=1))
    b.add(X.slab("UNDERCARRIAGE", "greypaint", soft(K._ccw(np.array([(x - .62 * k, -.24 * k), (x + .62 * k, -.24 * k), (x + .62 * k, .24 * k), (x - .62 * k, .24 * k)])), .06 * k, 4), TOP, .395 * k, zr - .08 * k, pick(.010, 0, 0), seg=1))
    for q in BOTH:
        xe = x + q * .40 * k
        b.add(rbox("UNDERCARRIAGE", "greypaint", (.17 * k, 2 * (y0 - .12 * w), .125 * k), (xe, 0, .455 * k), pick(.010, 0, 0), 1))
    if near:                                                          # the oil's way up through the middle
        b.add(*(tube("HOSE", "rubber", [(x + s * .30 * k, s * .20 * k, .50 * k), (x + s * .52 * k, s * .30 * k, .55 * k), (x + s * .60 * k, s * (y0 - .30 * w), .50 * k)], .012, pick(8, 4, 3), spline=pick(8, 3, 1)) for s in BOTH))
    return b.done()


def spots(v) -> dict:
    """What its parts share: the driver's place from ``xa`` to ``xb``, its two sides, the hood's top."""
    k = dict(v.n)["k"]
    return {"k": k, "W": v.width / 2 - .02, "xr": v.rear, "xa": v.seat[0] - v.room[0] / 2, "xb": v.seat[0] + v.room[0] / 2, "yr": v.seat[1] - v.room[1] / 2, "yl": v.seat[1] + v.room[1] / 2, "z0": v.ring[2] + .006}


@drawn
def upper(v):
    """What turns: the deck with the tub's posts in front, a long box beside the driver, the engine's hood across the back over a cast tail."""
    b, near = Bench(v), X.near()
    q = spots(v)
    k, W, xr, xa, xb, yr, yl, z0 = (q[n] for n in ("k", "W", "xr", "xa", "xb", "yr", "yl", "z0"))
    zt, zs = v.deck, z0 + .095 * k                                     # the hood's top, the skirt's
    S = lambda n, m, P, y0, y1, r=.004, seg=1: X.slab(n, m, K._ccw(np.asarray(P)), SIDE, *sorted((y0, y1)), pick(r, 0, 0), seg=seg)      # noqa: E731
    yf = .30 * k
    # ---- the deck, and in front under the tub its two beams
    b.add(X.slab("UPPER FRAME", "greypaint", soft([(xr + .30 * k, -W + .05), (xb, -W + .05), (.02 * k, -yf - .03), (.255 * k, -yf - .03), (.255 * k, yf + .03), (.02 * k, yf + .03), (xb, W - .05), (xr + .30 * k, W - .05)], .03, 3), TOP, z0, z0 + .030 * k, pick(.004, 0, 0), seg=1))
    for s in BOTH:
        b.add(S("UPPER FRAME", "greypaint", soft([(xb + .01, z0 + .02), (.25 * k, z0 + .02), (.25 * k, v.arm[2]), (-.40 * k, v.arm[2]), (xb + .01, v.floor - .02)], .02, 3), s * (yf - .014), s * (yf + .010)))
    b.add(X.slab("UPPER FRAME", "greypaint", [(-1.05 * k, -yf), (.25 * k, -yf), (.25 * k, yf), (-1.05 * k, yf)], TOP, v.arm[2] - .012, v.arm[2], 0), rbox("UPPER FRAME", "greypaint", (.014, 2 * yf, v.arm[2] - z0 - .02), (.24 * k, 0, (v.arm[2] + z0) / 2 + .01), 0, 0))
    # ---- the cast tail: round at its corners, its foot drawn in; the lamps in it
    half = [(-(xa + .10), W, 0), (-xr - .17 * k, W, .08 * k), (-xr, W - .17 * k, .12 * k), (-xr + .02 * k, .4 * W, 1.6)]
    low = z0 - .10 * k
    to = lambda V: np.stack([-(V[:, 0] - .30 * k * np.maximum(1 - (V[:, 2] - low) / (.16 * k), 0) * D.step(V[:, 0], -xa, -xr)), -V[:, 1], V[:, 2]], 1)      # noqa: E731
    b.add(D.piece("COUNTERWEIGHT", "greypaint", D.blown(half, .012 * k, low, zs + .01 * k, to, .14, 1, pick(5, 2, 1), .02 * k)))
    # ---- the hood across the back, its corners two dark pillars with the lamps, its door between them with slots
    hood = [(-(xa + .02), W - .015, 0), (-xr - .16 * k, W - .015, .06 * k), (-xr - .005, W - .165 * k, .11 * k), (-xr + .012 * k, .4 * W, 1.6)]
    fall = lambda V: np.stack([-(V[:, 0] - .045 * k * np.clip((V[:, 2] - zs) / (zt - zs), 0, 1) * D.step(V[:, 0], -xa, -xr)), -V[:, 1], V[:, 2]], 1)      # noqa: E731
    M = D.blown(hood, .035 * k, zs, zt, fall, .12, pick(6, 2, 1), pick(3, 1, 1), 0, seg=pick(4, 2, 1))
    yd = W - .30 * k
    if near:
        corner = None
        for s in BOTH:
            c = D.cut(D.window([(s * yd, zs - .1), (s * 3, zs - .1), (s * 3, zt - .055 * k), (s * yd, zt - .055 * k)], .02 * k), FRONT, xr - 1, xr + .225 * k)
            corner = c if corner is None else corner + c
        C = None
        for i in range(3):
            z = zs + (.13 + .27 * i) * (zt - zs)
            c = D.cut(D.window([(-yd + .10 * k, z), (yd - .10 * k, z), (yd - .10 * k, z + .20 * (zt - zs)), (-yd + .10 * k, z + .20 * (zt - zs))], .012), FRONT, xr - 1, xr + .16 * k)
            C = c if C is None else C + c
        inner = D.blown([(a - (.012 if i > 1 else 0), w - .012, max(e - .012, 0)) for i, (a, w, e) in enumerate(hood)], .025 * k, zs + .002, zt - .012, fall, .16, pick(3, 1, 1), 1, 0, seg=pick(3, 1, 1))
        b.add(D.piece("HOOD", "body", M - corner - C), D.piece("HOOD CORNER", "greypaint", M ^ corner), D.piece("HOOD INSIDE", "dark", inner ^ C))
        b.add(*few(*(rbox("LOUVRE", "blackpaint", (.008, 2 * yd - .19 * k, .014 * k), (xr + (.030 + .045 * (.13 + .27 * i + e)) * k, 0, zs + (.13 + .27 * i + e) * (zt - zs)), 0, 0) for i in range(3) for e in (.05, .10, .15))))
        for s in BOTH:                                                # its lamps
            c_, y = "L" if s > 0 else "R", s * (W - .20 * k)
            D.round_lamp(b, "WORK LAMP", f"work_rear.{c_}", "work", (xr + .035 * k, y, zs + .66 * (zt - zs)), (-1, 0, 0), .050 * k)
            for i, (nm, fn, mm) in enumerate((("tail", "tail", "lens_red"), ("stop", "stop", "lens_red"), ("indicator_rear", "indicator", "lens_amber"))):
                b.lamp("REAR LAMP", f"{nm}.{c_}", fn, (.014, .050 * k, .050 * k), (xr + .012 * k, s * (.42 * W + .056 * i * k), zs - .045 * k), (-1, 0, 0), .005, mm, **({"function": "left" if s > 0 else "right"} if fn == "indicator" else {}))
        b.add(*X.pipe([(xr + .16 * k, .10 * k, zt - .02), (xr + .16 * k, .10 * k, zt + .09 * k), (xr + .16 * k, .42 * k, zt + .09 * k), (xr + .16 * k, .42 * k, zt - .02)], .012, .04, "greypaint", "HAND RAIL", False, 5))
    else:
        b.add(D.piece("HOOD", "body", M))
    # ---- the long box on the right of the driver: its lid in the machine's colour, a dark skirt under it that runs round to the left
    yb = -W + .015
    P = [(xa + .015, zs), (xb, zs), (xb, zt), (xa + .015, zt)]
    if yr - .02 > yb + .10:
        b.add(X.pressed("SIDE BOX", "body", P, [0, .03 * k, .05 * k, 0], SIDE, yb, yr - .015, .028 * k, pick(6, 2, 1), pick(4, 1, 1)))
        if near:
            x_ = xa + .30 * k
            b.add(X.slab("LATCH", "blackpaint", soft([(x_ - .06, zs + .38 * (zt - zs)), (x_ + .06, zs + .38 * (zt - zs)), (x_ + .06, zs + .54 * (zt - zs)), (x_ - .06, zs + .54 * (zt - zs))], .012, 3), SIDE, yb - .004, yb + .004, 0), rbox("BOX LINE", "blackpaint", (.006, .004, zt - zs - .10 * k), (xb - .10 * k, yb, (zt + zs) / 2), 0, 0))
            if K.close():
                b.add(*X.badge(f"FR {v.lifts:g}", xb - .75 * k, xb - .20 * k, zs + .50 * (zt - zs), zt - .06 * k, yb, -1, .16 * k))
    for s in BOTH:
        b.add(S("SKIRT", "greypaint", soft([(xa + .08, z0 + .015), (xb, z0 + .015), (xb, zs + (.004 if s < 0 else .0)), (xa + .08, zs + (.004 if s < 0 else .0))], .02, 3), s * (W - .002), s * (W - .022)))
    # ---- the driver's floor with a step up to it on the left; the wall between him and the tub
    b.add(X.slab("PLATFORM", "greypaint", [(xa, yr), (xb, yr), (xb, W - .02), (xa, W - .02)], TOP, v.floor - .030, v.floor - .006, 0), rbox("PLATFORM", "greypaint", (xb - xa - .1, .03, v.floor - z0 - .03), ((xa + xb) / 2, yr + .10, (v.floor + z0) / 2), 0, 0))
    if v.floor - .03 > zs + .004:
        b.add(S("SKIRT", "body", [(xa + .02, zs), (xb, zs), (xb, v.floor - .008), (xa + .02, v.floor - .008)], W - .024, W - .012, .003))
    if near:
        b.add(X.slab("STEP TREAD", "blackpaint", [(xa + .03, yr + .03), (xb - .06, yr + .03), (xb - .06, W - .05), (xa + .03, W - .05)], TOP, v.floor - .008, v.floor - .001, 0))
        b.add(X.slab("STEP HOLE", "dark", soft([(xb - .55, z0 + .035), (xb - .15, z0 + .035), (xb - .15, zs - .02), (xb - .55, zs - .02)], .02, 3), SIDE, W - .003, W - .0005, 0))
    if v.place not in ("site_cab", "track_cab"):
        b.add(X.pressed("SHIELD", "body", [(-W + .05, v.floor - .01), (W - .05, v.floor - .01), (W - .07, zt), (-W + .07, zt)], .03 * k, FRONT, xb, xb + .045, .014, pick(5, 1, 1), pick(3, 1, 1)))
    # ---- in front, low beside the tub's beams: the head lamps in brackets on the deck's edge
    for s in BOTH if near else ():
        y, c_ = s * (W - .15 * k), "L" if s > 0 else "R"
        x = xb + .075
        b.add(rbox("LAMP BOX", "greypaint", (.09, .23 * k, .13 * k), (xb + .040, y, zs + .02 * k), .012 if K.close() else 0, 1))
        D.round_lamp(b, "HEAD LAMP", f"dipped.{c_}", "dipped", (x + .012, y - s * .045 * k, zs + .02 * k), (1, 0, 0), .043 * k)
        b.lamp("TURN LAMP", f"indicator_front.{c_}", "indicator", (.012, .050 * k, .080 * k), (x + .012, y + s * .065 * k, zs + .02 * k), (1, 0, 0), .004, "lens_amber", function="left" if s > 0 else "right")
    b.boxes = [((xa - xr, 2 * W, zt - zs), ((xa + xr) / 2, 0, (zt + zs) / 2)), ((xb - xa, max(yr - yb, .1), zt - zs), ((xa + xb) / 2, (yr + yb) / 2, (zt + zs) / 2)), ((.25 * k - xr, 2 * yf, .2), ((.25 * k + xr) / 2, 0, z0 + .1))]
    return b.done()


# ------------------------------------------------------------------------------------------------- the driver under a roof on two posts
@drawn
def roofed(v):
    """The seat with its levers; before it two strong posts, bent back, that carry a roof."""
    b, near = Bench(v), X.near()
    x1, x0, y = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2, v.seat[1]
    zf, zt = v.floor, dict(v.n)["bar"]
    m = Model([])
    xs = x0 + .40
    reach = x1 - xs - .07
    foot = min(max((reach - .455) / .345, .30), 1.0)
    driver(m, xs, y, zf, v.room[1] > 1.0, 0 if v.room[1] < 1.0 else -1, .92, foot=foot, near_=max(.455 + .345 * foot - reach, 0.0))
    b.out += m.parts
    b.lamps += m.lamps
    b.add(X.pressed("SEAT BASE", "blackpaint", [(x0 + .04, zf), (xs + .24, zf), (xs + .20, zf + .22), (x0 + .04, zf + .22)], .03, SIDE, y - .24, y + .24, .02, pick(5, 2, 1), pick(3, 1, 1)))
    half, w, d = min(.40, v.room[1] / 2 - .08), .036, .055                # the posts: boxes ``w`` and ``d`` to each side
    xp, zj = x1 - .005, zf + .62 * (zt - zf) * .82
    lean = .20 * (zt - zj) / .55
    for s in BOTH:
        yy = y + s * half
        b.add(X.slab("ROOF POST", "greypaint", [(xp - d, zf - .01), (xp + d - .055, zf - .01), (xp + d - .055, zj), (xp - d, zj)], SIDE, yy - w, yy + w, pick(.006, 0, 0), seg=1),
              X.slab("ROOF POST", "greypaint", K._ccw(np.array([(xp - d, zj - .02), (xp + d - .060, zj - .02), (xp - lean + d - .055, zt - .055), (xp - lean - d + .01, zt - .055)])), SIDE, yy - w + .004, yy + w - .004, pick(.006, 0, 0), seg=1))
        if near:
            for q in BOTH:
                b.add(X.slab("POST JOINT", "greypaint", soft([(xp - d - .015, zj - .10), (xp + d - .045, zj - .10), (xp + d - .050, zj + .08), (xp - d - .030, zj + .09)], .04, 5), SIDE, yy + q * (w + .001), yy + q * (w + .010), 0) if q > 0 else X.slab("POST JOINT", "greypaint", soft([(xp - d - .015, zj - .10), (xp + d - .045, zj - .10), (xp + d - .050, zj + .08), (xp - d - .030, zj + .09)], .04, 5), SIDE, yy - w - .010, yy - w - .001, 0))
            b.add(tube("POST PIN", "zinc", [(xp - .015, yy - w - .022, zj + .02), (xp - .015, yy + w + .022, zj + .02)], .014, pick(14, 6, 4)))
    if near:                                                          # a grip on the left post
        yy = y + half
        f = lambda t: xp - d - lean * t                               # noqa: E731
        b.add(*X.pipe([(f(.25) + .02, yy, zj + .25 * (zt - zj)), (f(.25) - .065, yy, zj + .27 * (zt - zj)), (f(.70) - .065, yy, zj + .70 * (zt - zj)), (f(.70) + .02, yy, zj + .72 * (zt - zj))], .012, .035, "blackpaint", "HAND RAIL", False, 6), rbox("POST BAR", "greypaint", (.05, 2 * half, .05), (xp - .02, y, zj - .16), .006 if K.close() else 0, 1))
    # the roof: a frame of a pressed sheet, round behind
    xa, xb, hw = max(x0 + .02, xp - lean - .92), xp - lean + .055, half + .075
    o = soft([(xb, y - hw), (xb, y + hw), (xa, y + hw), (xa, y - hw)], [.04, .04, .22, .22], 9)
    b.add(X.slab("ROOF", "greypaint", K._ccw(np.asarray(o)), TOP, zt - .062, zt, pick(.018, .010, 0), seg=pick(3, 1, 1)))
    if near:
        b.add(X.slab("ROOF RIB", "greypaint", K._ccw(np.asarray(soft([(xb - .07, y - hw + .07), (xb - .07, y + hw - .07), (xa + .09, y + hw - .07), (xa + .09, y - hw + .07)], [.03, .03, .16, .16], 7))), TOP, zt - .004, zt + .012, pick(.006, 0, 0), seg=1))
    b.boxes = [((.5, .5, .8), (xs, y, zf + .45)), ((xb - xa, 2 * hw, .06), ((xa + xb) / 2, y, zt - .03))]
    return b.done()


def roof_mounts(v):
    x1, x0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
    return {"roof_front": Mount((max(x0 + .5, x1 - .45), v.seat[1], dict(v.n)["bar"] + .012), (0, 0, 1), .22)}


MODULES = (
    Body("track_small", "Engine behind the tub", small_body, weight=5, asks=(*SIZES, "n", "lifts")),
    Body("track_upper", "Hood behind the driver", upper, weight=5, asks=(*SIZES, "n", "lifts", "ring", "top", "place"), base="track_under"),
    Shape("track_under", "Between the tracks", under, asks=(*SIZES, "n", "ring")),
    Place("track_roof", "Seat under a roof on two posts", roofed, weight=6, asks=("floor", "seat", "room", "n", "deck", "rear"), mounts=roof_mounts, roof=False, high=lambda v: dict(v.n)["bar"] + .012),
    Place("walk_bars", "Handle bars to walk behind", walk_bars, weight=4, asks=("rear", "width", "deck", "n", "arm", "tyre_r", "tyre_w", "under"), roof=False, high=lambda v: max(grip(v) + .04, 1.24 * dict(v.n)["k"]), gives=("walk",),
          marks=lambda v: [(-1.525 * dict(v.n)["k"] - .375, 0.0, .262 * dict(v.n)["k"])] if v.step == "step" else (),
          fields=(Field("step", "Step to stand on", (Option("none", "None", 3), Option("step", "Folded out", 1))),)))
