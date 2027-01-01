"""The small mixer every site has (task 0891g): a drum in a yoke that tips to both sides by a hand wheel, its ring gear, the motor in a box, a frame on two wheels.

x = 0 is the wheels' axle, under the motor's end; the drum's middle is ``mid`` behind it. The drum is drawn upright, its mouth on top, round the axis it tips about.
"""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, solid
from ..machines import bent
from . import power_kit as P
from .site_shell import letters
from ._kit import Bench, Body, Extra, Field, Move, Node, Option, Put, Rig, Run, Shape

ASKS = ("rear", "nose", "deck", "width", "tyre_r", "tyre_w", "n")
MOVES = (Move("drum_tip", "Drum tipped over", -115.0, 115.0, "°", 5.0, 22.0), Move("drum_spin", "Drum turned round", -360.0, 360.0, "°", 5.0))
SHELL = ((-1.10, 0.0), (-1.10, .52), (-.82, .985), (.06, 1.0), (1.60, .60))          # (z, r), as shares of its radius


class At:
    def __init__(self, v):
        n = dict(v.n)
        self.R = n["drum"]
        self.half = n["half"]                                         # from the middle to each end's bearing
        self.mid = -self.half
        self.z = v.deck                                               # the axis it tips about
        self.arm = self.half - .065                                   # the yoke's arms


def rows(v) -> list:
    return [(0.0, round(v.width / 2 - v.tyre_w / 2 - .006, 4), True, False, False, False)]


@drawn
def wheel(v):
    """A solid tyre on a pressed disc."""
    R, w, n = v.tyre_r, v.tyre_w / 2, pick(44, 18, 8)
    q = R * .70
    if not X.near():
        return Model([X.turned("TYRE", "rubber", [(0, -w), (R, -w), (R, w), (0, w)], n, 45)])
    out = [X.turned("TYRE", "rubber", [(q, -w * .9), (R - .012, -w), (R - .002, -w * .6), (R, 0), (R - .002, w * .6), (R - .012, w), (q, w * .9)], n, 30)]
    out.append(X.turned("RIM", "wheelpaint", [(.012, -.004), (q * .35, -.004), (q * .55, .012), (q * .85, -.006), (q + .003, -w * .6), (q + .003, w * .6), (q * .90, .006), (q * .55, .018), (q * .35, .002), (.012, .002)], n, 30))
    out += [X.turned("HUB", "zinc", [(0, -.020), (.020, -.020), (.020, .024), (0, .024)], pick(20, 8, 5))]
    return Model(out)


@drawn
def axle(v):
    t = v.track
    return Model([tube("AXLE TUBE", "zinc", [(0, -t - v.wide, 0), (0, t + v.wide, 0)], .010, pick(14, 7, 4))])


@drawn
def frame(v):
    """Two ends of bent tube with the bearings on top, joined below; feet behind, the axle in front; the disc with notches the wheel is locked in."""
    b, a, w = Bench(v), At(v), v.width / 2
    r = .0165
    x1, x0, zt = 0.0, 2 * a.mid, a.z
    n = pick(14, 7, 4)
    wy = w - v.tyre_w - .036
    for x, y, z in ((x1, wy, v.tyre_r * .985), (x0, w - .03, .012)):
        pts = [(x, y, z), (x, .070, zt - .085), (x, -.070, zt - .085), (x, -y, z)]
        b.add(tube("FRAME TUBE", "body", bent(pts, .07, pick(9, 5, 1)) if X.near() else pts, r, n))
        zc = .34
        q = y + (.070 - y) * (zc - z) / (zt - .085 - z)
        b.add(tube("FRAME TUBE", "body", [(x, -q, zc), (x, q, zc)], r * .85, n))
        for s in BOTH if x == x1 else ():                             # one tube along on each side
            q0 = (w - .03) + (.070 - (w - .03)) * (zc - .012) / (zt - .097)
            b.add(tube("FRAME TUBE", "body", [(x1, s * q, zc), (x0, s * q0, zc)], r * .85, n))
        # the bearing on top
        s = 1 if x == x1 else -1
        b.add(X.slab("BEARING POST", "body", rounded([(-.085, zt - .10), (.085, zt - .10), (.050, zt + .045), (-.050, zt + .045)], [.01, .01, .04, .04], pick(5, 2, 1)), FRONT, x - .005, x + .005, 0) if X.near() else P.box("BEARING POST", "body", x - .005, x + .005, -.06, .06, zt - .10, zt + .04, 0))
        if X.near():
            b.add(P.spun("BEARING POST", "castiron", [(.0225, -.022), (.042, -.022), (.042, .022), (.0225, .022)], (x, 0, zt), (1, 0, 0), pick(26, 10, 6)))
            b.add(*few(*[X.screw((x + s * .005, q_ * .055, zt - .075), (s, 0, 0), .010) for q_ in BOTH]))
    for s in BOTH:
        if X.near():
            b.add(P.drum("RUBBER FOOT", "rubber", .026, 0, .030, (x0, s * (w - .03), 0), (0, 0, 1), .004, pick(20, 8, 5)))
            b.add(P.box("AXLE LUG", "body", -.020, .020, *sorted((s * (wy - .014), s * (wy + .020))), v.tyre_r * .985 - .022, v.tyre_r * .985 + .022, pick(.006, 0, 0)))
    if X.near():                                                      # the locked disc behind, before the hand wheel
        m = 24
        R = .115
        o = []
        for i in range(m):
            for q, rr in ((-.32, R), (.10, R), (.16, R - .016), (.52, R - .016)):
                an = 2 * math.pi * (i + q) / m
                o.append((rr * math.cos(an), zt + rr * math.sin(an)))
        b.add(X.slab("LOCKING DISC", "castiron", o if K.close() else K.circle(0, zt, R, 14), FRONT, x0 - .013, x0 - .006, 0, holes=[K.circle(0, zt, .024, pick(18, 8, 5))]))
        b.add(*few(tube("LOCKING PEDAL", "zinc", bent([(x0 - .010, 0, zt - .118), (x0 - .018, 0, zt - .30), (x0 - .026, 0, .30), (x0 - .10, 0, .24)], .03, 4), .007, 10), P.box("LOCKING PEDAL", "blackpaint", x0 - .13, x0 - .07, -.045, .045, .236, .246, .003)), P.box("PEDAL LUG", "body", x0 - .030, x0 + .016, -.020, .020, .325, .355, 0))
        b.add(*few(*P.sign("warn", .05, (x1 + .0055, 0, zt - .062), (1, 0, 0))))
    b.boxes = [((2 * a.half + .1, v.width, a.z), (a.mid, 0, a.z / 2)), ((2 * a.R, 2 * a.R, 2.6 * a.R), (a.mid, 0, a.z))]
    return b.done()


@drawn
def yoke(v):
    """What tips: a yoke of square tube under the drum, its two stub shafts, the pinion's shaft, the spindle the drum turns on."""
    a = At(v)
    h, R, zb = a.arm, a.R, -1.10 * a.R - .062
    t = .018
    out = []
    o = [(-h - t, .045), (-h - t, zb + .13), (-h + .15, zb - t), (h - .15, zb - t), (h + t, zb + .13), (h + t, .045), (h - t, .045), (h - t, zb + .14), (h - .16, zb + t), (-h + .16, zb + t), (-h + t, zb + .14), (-h + t, .045)]
    out.append(X.slab("DRUM YOKE", "body", rounded(o, [.004, .10, .10, .10, .10, .004, .004, .08, .08, .08, .08, .004], pick(6, 2, 1)), SIDE, -.024, .024, pick(.003, 0, 0), seg=1))
    n = pick(22, 9, 5)
    for s in BOTH:
        out.append(tube("STUB SHAFT", "zinc", [(s * (h - t + .002), 0, 0), (s * (a.half + (.146 if s < 0 else .058)), 0, 0)], .0215, n))
        out.append(P.spun("DRUM YOKE", "body", [(.02, 0), (.045, 0), (.034, .022), (.02, .022)], (s * (h + t), 0, 0), (s, 0, 0), n)) if X.near() else None
    if not X.near():
        return Model(out)
    # ---- the shaft beside the arm to the pinion under the ring gear
    rg = a.R + .020
    zp = -.02 * a.R - .030
    out += [P.spun("PINION", "castiron", [(.008, -.004), (.030, -.004), (.040, .018), (.012, .026), (.008, .026)], (rg - .012, 0, zp - .012), (0, 0, 1), pick(22, 8, 5)), tube("PINION SHAFT", "zinc", [(rg - .012, 0, zp - .05), (rg - .012, 0, zp + .012)], .008, pick(10, 5, 4)), P.box("PINION BRACKET", "castiron", rg - .030, h - t + .004, -.020, .020, zp - .060, zp - .030, pick(.004, 0, 0))] if rg + .02 < h - t else []
    # ---- the spindle the drum turns on
    out += [P.spun("DRUM SPINDLE", "castiron", [(0, zb + t - .004), (.050, zb + t - .004), (.050, zb + t + .008), (.030, zb + t + .014), (.030, -1.10 * R + .001), (0, -1.10 * R + .001)], (0, 0, 0), (0, 0, 1), pick(26, 9, 5))]
    return Model([p for p in X.flat(out) if p is not None])


@drawn
def motor(v):
    """The box on the yoke's shaft: motor and gear, its vents, switch, lead."""
    a = At(v)
    xb0, xb1 = a.half + .042, a.half + .042 + dict(v.n)["box"]
    if not X.near():
        return Model([P.box("MOTOR BOX", "body", xb0, xb1, -.15, .15, -.17, .17, 0)])
    out = []
    e = [(-.15, -.17), (.15, -.17), (.15, .10), (.08, .17), (-.08, .17), (-.15, .10)]
    out += [X.pressed("MOTOR BOX", "body", e, [.03, .03, .05, .06, .06, .05], FRONT, xb0, xb1, .014, pick(7, 2, 1), pick(4, 1, 1)), X.slab("MOTOR BOX SEAM", "seal", K.grown(np.asarray(rounded(e, [.03, .03, .05, .06, .06, .05], pick(7, 2, 1))), .0012), FRONT, xb0 + .045, xb0 + .048, 0)]
    if K.close():
        out += [X.slab("MOTOR VENT", "dark", P.rect(-.085, .085, z - .004, z + .004, .003, 2), FRONT, xb1 - .001, xb1 + .0008, 0) for z in np.linspace(-.12, -.02, 6)]
        out += [p for q in BOTH for z in (-.145, .075) for p in X.screw((xb1, q * .12, z), (1, 0, 0), .009, washer=False)]
        out += [p for s in BOTH for p in letters(f"FR {int(dict(v.n)['litres'])}", .026, ((xb0 + .048 + xb1) / 2 - .004, s * .1508, -.05), (0, s, 0), mat="white")]
        out += [P.box("SWITCH", "blackpaint", xb1 - .001, xb1 + .016, -.055, .055, .030, .105, .005), P.drum("SWITCH", "mark_green", .013, 0, .007, (xb1 + .015, -.024, .067), (1, 0, 0), .002, 18), P.drum("SWITCH", "gasred", .013, 0, .010, (xb1 + .015, .024, .067), (1, 0, 0), .002, 18)]
        out += [P.drum("LEAD GLAND", "plastic", .013, 0, .022, ((xb0 + xb1) / 2, -.06, -.169), (0, 0, -1), .002, 14), *K.hose([((xb0 + xb1) / 2, -.06, -.185), ((xb0 + xb1) / 2 + .01, -.05, -.25), ((xb0 + xb1) / 2 + .01, .02, -.27), ((xb0 + xb1) / 2, .05, -.23)], .006, ends=False), P.drum("PLUG", "plastic", .024, 0, .060, ((xb0 + xb1) / 2, .045, -.24), (0, .3, 1), .004, 20)]
    return Model(X.flat(out))


@drawn
def hand_wheel(v):
    """The wheel the drum is tipped by: a rim of tube, four spokes, its hub on the shaft."""
    a = At(v)
    if not X.near():
        return Model([P.drum("HAND WHEEL", "blackpaint", dict(v.n)["hand"], 0, .02, (-a.half - .12, 0, 0), (-1, 0, 0), 0, 8)])
    out = []
    xw, rw = -a.half - .115, dict(v.n)["hand"]
    out.append(X.turned("HAND WHEEL", "blackpaint", [(rw + .013 * math.cos(i), .013 * math.sin(i)) for i in np.arange(pick(12, 6, 4)) * 2 * math.pi / pick(12, 6, 4)], pick(48, 18, 8), 40).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (xw, 0, 0)))
    out.append(P.drum("HAND WHEEL", "blackpaint", .036, -.026, .020, (xw, 0, 0), (-1, 0, 0), .004, pick(24, 9, 5)))
    for i in range(4):
        an = math.pi / 4 + i * math.pi / 2
        c, s = math.cos(an), math.sin(an)
        out.append(tube("HAND WHEEL", "blackpaint", [(xw, .030 * c, .030 * s), (xw, (rw - .006) * c, (rw - .006) * s)], .009, pick(10, 5, 4)))
    return Model(X.flat(out))


def profile(a) -> list:
    """The drum's outside, [(z, r)], its corners rolled."""
    pts = [(z * a.R, r * a.R) for z, r in SHELL]
    R = a.R
    q = np.asarray(rounded([*pts, (pts[-1][0], 0)], [0, .16 * R, .45 * R, .60 * R, 0, 0], pick(6, 2, 1)))
    q = np.roll(q, -int(np.argmin(np.hypot(q[:, 0] - pts[0][0], q[:, 1]))), axis=0)
    if q[1, 1] < 1e-6:
        q = np.concatenate([q[:1], q[:0:-1]])
    q = [p for p in q if p[1] > 1e-6 or p[0] < 0]
    return q


@drawn
def paddles(v):
    """The three paddles inside: flat bars that follow its wall from the floor up."""
    a = At(v)
    if not X.near():
        return Model([])
    R, q, out = a.R, profile(a), []
    for i in range(3):                                                # the paddles: bent flat bars from its floor up the wall
        an = i * 2 * math.pi / 3
        Rm = np.array([[math.cos(an), -math.sin(an), 0], [math.sin(an), math.cos(an), 0], [0, 0, 1.0]])
        wall = np.asarray(q[1:])
        zz = np.linspace(-1.02, 1.0, pick(12, 5, 3)) * R              # along the wall, just inside it
        o = np.argsort(wall[:, 0])
        g = [*[(float(np.interp(z, wall[o, 0], wall[o, 1])) - .0045, z) for z in zz], (R * .62, .92 * R), (R * .66, .20 * R), (R * .66, -.52 * R), (R * .50, -1.02 * R)]
        out.append(X.slab("DRUM PADDLE", "worn", g, SIDE, -.003, .003, 0).moved(Rm))
    return Model(X.flat(out))


@drawn
def drum(v):
    """The drum round its axis, open on top: two pressed halves bolted at the flange, the ring gear."""
    a = At(v)
    R, n = a.R, pick(64, 32, 9)
    pts = [(z * R, r * R) for z, r in SHELL]
    if not X.near():
        return Model([P.spun("DRUM", "body", [(r, z) for z, r in pts] + [(0, pts[-1][0])], (0, 0, 0), (0, 0, 1), n)])
    q = profile(a)
    t = .004
    inn = [(z + (t if i == 0 else 0), max(r - t, 0)) for i, (z, r) in enumerate(q) if i % 2 == 0 or i > len(q) - 2]
    out = [P.spun("DRUM", "body", [(r, z) for z, r in q] + [(r, z) for z, r in inn[::-1]], (0, 0, 0), (0, 0, 1), n)]
    m, z1 = pts[-1][1], pts[-1][0]
    w = np.arange(pick(10, 5, 4)) * 2 * math.pi / pick(10, 5, 4)
    out.append(P.spun("DRUM RIM", "body", [(m + .008 * math.cos(i), z1 + .008 * math.sin(i)) for i in w], (0, 0, 0), (0, 0, 1), n, 60))
    # the flange of its two halves and the ring gear on it
    zf = .02 * R
    rg = R + .034
    out.append(P.spun("DRUM FLANGE", "body", [(R * .985, zf - .004), (R + .016, zf - .004), (R + .016, zf + .006), (R * .985, zf + .006)], (0, 0, 0), (0, 0, 1), n))
    if K.close():
        k = 84
        o = []
        for i in range(k):
            for f, r in ((-.25, rg - .012), (-.12, rg), (.12, rg), (.25, rg - .012)):
                an = 2 * math.pi * (i + f) / k
                o.append((r * math.cos(an), r * math.sin(an)))
        out.append(K.slab("RING GEAR", "castiron", o, TOP, zf - .018, zf - .003, 0, holes=[K.circle(0, 0, R + .002, 60)]))
        out += [p for i in range(8) for p in X.screw(((R + .009) * math.cos(i * math.pi / 4 + .2), (R + .009) * math.sin(i * math.pi / 4 + .2), zf + .006), (0, 0, 1), .008, washer=False)]
    else:
        out.append(P.spun("RING GEAR", "castiron", [(R - .002, zf - .018), (rg - .004, zf - .018), (rg - .004, zf - .003), (R - .002, zf - .003)], (0, 0, 0), (0, 0, 1), n))
    return Model(X.flat(out))


@drawn
def fill(v):
    """What is in it, level when the drum leans by ``bend`` degrees."""
    if not X.near():
        return Model([])
    a = At(v)
    c, s = math.cos(math.radians(v.bend)), math.sin(math.radians(v.bend))
    q = [(r * a.R - (.007 if r else 0), z * a.R + (.006 if i < 2 else 0)) for i, (z, r) in enumerate(SHELL)]
    M = P.turned_solid([*q, (0, q[-1][1])], pick(48, 22, 8))
    lev = .16 * a.R
    big = X.m3.Manifold.cube((3, 3, .04), True).rotate((-v.bend, 0, 0))
    return Model([solid("CONCRETE", "concrete", M ^ big.translate((0, s * lev, c * lev)), 40)])


def rig(v, base) -> Rig:
    a = At(v)
    at = (a.mid, 0.0, a.z)
    f = {k: getattr(v, k) for k in ASKS}
    lean = MOVES[0].rest
    nodes = [Node("yoke", "Drum's yoke with hand wheel", base, at, "x", lambda p, q: p["drum_tip"]), Node("drum", "Drum", "yoke", at, "z", lambda p, q: p["drum_spin"])]
    puts = [Put("site_yoke", f, "yoke", at), Put("site_motor", f, "yoke", at), Put("site_hand", f, "yoke", at), Put("site_drum", f, "drum", at, "weight"), Put("site_paddles", f, "drum", at)]
    if v.fill == "full":
        puts.append(Put("site_fill", {"deck": v.deck, "width": v.width, "n": v.n, "bend": lean}, "yoke", at, "thing"))
    top = 1.60 * a.R + .008
    return Rig(MOVES, nodes, puts, marks=[("yoke", (a.mid, s * (.60 * a.R + .008), a.z + top)) for s in BOTH] + [("yoke", (a.mid, s * r * a.R, a.z + z * a.R)) for z, r in SHELL[1:4] for s in BOTH] + [("yoke", (-2 * a.half - .13, 0.0, a.z)), ("yoke", (.042 + dict(v.n)["box"], 0.0, a.z))])


FILL = (Field("fill", "Concrete in the drum", (Option("none", "Empty", 2), Option("full", "Filled", 1))),)
MODULES = (
    Run("site_wheels", "Two small wheels", None, asks=("wheelbase", "width", "tyre_r", "tyre_w", "steer"), wheels=rows, steers=("skid",), shapes={"wheel": "mixer_small_wheel", "axle": "site_axle"}),
    Body("site_frame", "Frame of tube", frame, asks=ASKS), Extra("site_drum", "Drum in its yoke", None, asks=ASKS, rig=rig, moves=MOVES, fields=FILL),
    Shape("mixer_small_wheel", "Small wheel", wheel, asks=("tyre_r", "tyre_w", "tyre", "driven")), Shape("site_axle", "Axle", axle, asks=("track", "r", "driven", "steered", "wide")),
    Shape("site_yoke", "Yoke", yoke, asks=ASKS), Shape("site_motor", "Motor in its box", motor, asks=ASKS), Shape("site_hand", "Hand wheel", hand_wheel, asks=ASKS), Shape("site_drum", "Drum with its ring gear", drum, asks=ASKS), Shape("site_paddles", "Paddles in the drum", paddles, asks=ASKS), Shape("site_fill", "Concrete", fill, asks=("deck", "width", "n", "bend")))
